"""Tests for the converter client of the PDF export (PDF_CONVERTER_URL).

The sidecar (converter/) owns LibreOffice: the API builds the workbook,
POSTs the bytes, and streams the PDF back. These tests stub the HTTP
client, so they run on any machine — no LibreOffice and no container —
and they pin how each converter outcome reaches the user. The live round
trip against a real converter container runs in CI.
"""

import shutil

import httpx

from app.core.config import settings
from app.services import pdf_export
from tests.test_excel_export import _create_budget_with_data

FAKE_URL = "http://converter:8100/convert"
FAKE_PDF = b"%PDF-1.7\n" + b"0" * 4000


class _FakeResponse:
    """Minimal stand-in for httpx.Response (only what the client reads)."""

    def __init__(self, status_code=200, content=FAKE_PDF, headers=None):
        self.status_code = status_code
        self.content = content
        self.headers = headers if headers is not None else {}


def _fake_converter(monkeypatch, *, response=None, error=None):
    """Send the service client to a fake; return the list of sent requests."""
    sent = []

    class _FakeClient:
        def __init__(self, timeout):
            self.timeout = timeout

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc, tb):
            return False

        def post(self, url, content=None, headers=None):
            sent.append(
                {
                    "url": url,
                    "content": content,
                    "headers": headers or {},
                    "timeout": self.timeout,
                }
            )
            if error is not None:
                raise error
            return response if response is not None else _FakeResponse()

    monkeypatch.setattr(pdf_export, "_client", _FakeClient)
    monkeypatch.setattr(settings, "PDF_CONVERTER_URL", FAKE_URL)
    return sent


def _export_error(client, auth_headers, bid, accept_language=None):
    """GET the export and return the decoded app error envelope."""
    headers = dict(auth_headers)
    if accept_language:
        headers["Accept-Language"] = accept_language
    response = client.get(f"/api/budgets/{bid}/export/pdf", headers=headers)
    assert response.status_code == 500
    return response.json()["error"]["message"]


class TestConverterClient:
    """The API ↔ converter contract."""

    def test_posts_workbook_and_returns_pdf(self, client, auth_headers, monkeypatch):
        """The workbook goes out as bytes, the PDF comes back untouched."""
        sent = _fake_converter(monkeypatch)
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(f"/api/budgets/{bid}/export/pdf", headers=auth_headers)

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        assert response.content == FAKE_PDF

        (request,) = sent
        assert request["url"] == FAKE_URL
        # It really is the generated workbook: an .xlsx is a zip archive.
        assert request["content"][:2] == b"PK"
        assert request["headers"]["Content-Type"] == "application/octet-stream"
        # The API-side timeout bounds the request, and it must be the one
        # that fires (it exceeds the converter's own conversion timeout).
        assert request["timeout"] == settings.PDF_CONVERTER_TIMEOUT_SECONDS

    def test_conversion_needs_no_local_soffice(self, client, auth_headers, monkeypatch):
        """With a converter configured, the API image needs no LibreOffice."""
        _fake_converter(monkeypatch)
        monkeypatch.setattr(shutil, "which", lambda name: None)
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(f"/api/budgets/{bid}/export/pdf", headers=auth_headers)

        assert response.status_code == 200
        assert response.content[:5] == b"%PDF-"

    def test_busy_converter_becomes_a_retry_message(
        self, client, auth_headers, monkeypatch
    ):
        """503 from a saturated converter is "try again", not a crash."""
        _fake_converter(
            monkeypatch, response=_FakeResponse(status_code=503, content=b"")
        )
        bid = _create_budget_with_data(client, auth_headers)

        message = _export_error(client, auth_headers, bid)
        assert "Too many PDF exports" in message
        german = _export_error(client, auth_headers, bid, accept_language="de")
        assert "Zu viele PDF-Exports" in german

    def test_unreachable_converter_is_reported_generically(
        self, client, auth_headers, monkeypatch
    ):
        """A converter that is down yields the service-unavailable message."""
        _fake_converter(monkeypatch, error=httpx.ConnectError("connection refused"))
        bid = _create_budget_with_data(client, auth_headers)

        message = _export_error(client, auth_headers, bid)
        assert "PDF export service is not available" in message

    def test_slow_converter_reports_a_timeout(self, client, auth_headers, monkeypatch):
        """A request that outlives the client timeout says so."""
        _fake_converter(monkeypatch, error=httpx.ReadTimeout("conversion too slow"))
        bid = _create_budget_with_data(client, auth_headers)

        message = _export_error(client, auth_headers, bid)
        assert "took too long" in message

    def test_non_pdf_body_is_rejected(self, client, auth_headers, monkeypatch):
        """A 200 that is not a PDF never reaches the browser as a download."""
        _fake_converter(
            monkeypatch,
            response=_FakeResponse(
                status_code=200, content=b"<html>proxy error</html>"
            ),
        )
        bid = _create_budget_with_data(client, auth_headers)

        message = _export_error(client, auth_headers, bid)
        assert "PDF export failed" in message

    def test_error_status_from_converter_is_reported(
        self, client, auth_headers, monkeypatch
    ):
        """The converter's own failure (500) surfaces as the generic error."""
        _fake_converter(
            monkeypatch, response=_FakeResponse(status_code=500, content=b"")
        )
        bid = _create_budget_with_data(client, auth_headers)

        message = _export_error(client, auth_headers, bid)
        assert "PDF export failed" in message
