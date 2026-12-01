"""Tests for the converter service itself.

They drive a real soffice, so they belong to the converter image rather
than the backend suite — CI runs them inside that image (Docker Build
job). ``app`` here is converter/app.py, the module next to this file.
"""

import shutil
from io import BytesIO

import openpyxl
from fastapi.testclient import TestClient

import app as converter_app

client = TestClient(converter_app.app)


def _workbook(rows: int = 30) -> bytes:
    """A workbook shaped like an export: labels, amounts, a formula."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "BUDGET"
    for row in range(1, rows + 1):
        ws.cell(row=row, column=1, value=f"Row {row}")
        ws.cell(row=row, column=3, value=row * 1.5)
        ws.cell(row=row, column=4, value=f"=C{row}*2")
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _post(workbook: bytes):
    return client.post(
        "/convert",
        content=workbook,
        headers={"Content-Type": "application/octet-stream"},
    )


def test_healthz_reports_soffice_ready():
    body = client.get("/healthz").json()

    assert body["status"] == "ok"
    assert body["soffice"] is True
    assert body["free_conversion_slots"] == body["max_concurrent_conversions"]


def test_convert_returns_pdf():
    response = _post(_workbook())

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content[:5] == b"%PDF-"
    assert len(response.content) > 2000


def test_convert_rejects_empty_body():
    """No workbook to convert — FastAPI's required-body check answers 422."""
    assert _post(b"").status_code == 422


def test_convert_rejects_oversized_body(monkeypatch):
    """The cap is checked from the header, before the body is buffered."""
    monkeypatch.setattr(converter_app, "MAX_INPUT_BYTES", 64)

    assert _post(b"x" * 128).status_code == 413


def test_convert_says_busy_when_all_slots_are_taken(monkeypatch):
    """Saturation is a retry (503 + Retry-After), never a crash."""
    monkeypatch.setattr(converter_app._slots, "try_acquire", lambda: False)

    response = _post(_workbook())

    assert response.status_code == 503
    assert response.headers["retry-after"] == "2"
    assert response.json()["error"]["status_code"] == 503


def test_convert_reports_failure_without_soffice(monkeypatch):
    """A broken install yields the error envelope, not a traceback."""
    monkeypatch.setattr(shutil, "which", lambda name: None)

    response = _post(_workbook())

    assert response.status_code == 500
    assert response.json()["error"]["message"] == "Conversion failed."
