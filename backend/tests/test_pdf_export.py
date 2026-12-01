"""Tests for the PDF export endpoint — GET /api/budgets/{id}/export/pdf.

The PDF is rendered from the same styled workbook as the Excel export
(built by app/services/pdf_export.py, converted with LibreOffice), so
these tests only check the HTTP contract; the visual parity with the
Excel export is verified against rendered page images.

The two tests that actually convert a workbook need the soffice binary —
see ``requires_soffice``. They run in CI inside the backend image, which
is where LibreOffice is installed.
"""

import shutil

from tests.conftest import requires_soffice
from tests.test_excel_export import _create_budget_with_data


class TestPdfExport:
    """Tests for GET /api/budgets/{id}/export/pdf."""

    @requires_soffice
    def test_export_returns_pdf(self, client, auth_headers):
        """Export returns a real PDF with the right content type."""
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(f"/api/budgets/{bid}/export/pdf", headers=auth_headers)

        assert response.status_code == 200
        assert response.headers["content-type"] == "application/pdf"
        disposition = response.headers.get("content-disposition", "")
        assert "attachment" in disposition.lower()
        assert 'filename="budget-July 2026.pdf"' in disposition
        # A real PDF (header magic) with actual content — not a stub.
        assert response.content[:5] == b"%PDF-"
        assert len(response.content) > 2000

    @requires_soffice
    def test_export_pdf_language_header(self, client, auth_headers):
        """Accept-Language picks the workbook language the PDF renders.

        The conversion pipeline is language-independent (same workbook,
        LibreOffice), so the contract test only asserts the endpoint
        accepts the header and still yields a real PDF; the rendered
        labels are verified against fixture renders.
        """
        bid = _create_budget_with_data(client, auth_headers)

        response = client.get(
            f"/api/budgets/{bid}/export/pdf",
            headers={**auth_headers, "Accept-Language": "en"},
        )

        assert response.status_code == 200
        assert response.content[:5] == b"%PDF-"
        assert len(response.content) > 2000

    def test_export_unauthorized(self, client):
        """Exporting without auth returns 401."""
        response = client.get("/api/budgets/1/export/pdf")
        assert response.status_code == 401

    def test_export_nonexistent(self, client, auth_headers):
        """Exporting a budget that doesn't exist returns 404."""
        response = client.get("/api/budgets/99999/export/pdf", headers=auth_headers)
        assert response.status_code == 404

    def test_export_other_users_budget(self, client, auth_headers, second_auth_headers):
        """A user cannot export another user's budget as PDF."""
        bid = _create_budget_with_data(client, auth_headers)
        response = client.get(
            f"/api/budgets/{bid}/export/pdf", headers=second_auth_headers
        )
        assert response.status_code == 403

    def test_export_without_libreoffice_fails_gracefully(
        self, client, auth_headers, monkeypatch
    ):
        """Without soffice the endpoint answers with the app error.

        The branch every host that never installed LibreOffice takes: a
        bilingual 500 in the standard error envelope instead of a crash —
        it needs no soffice, so it runs everywhere.
        """
        bid = _create_budget_with_data(client, auth_headers)
        monkeypatch.setattr(shutil, "which", lambda name: None)

        response = client.get(f"/api/budgets/{bid}/export/pdf", headers=auth_headers)

        assert response.status_code == 500
        body = response.json()
        assert body["error"]["status_code"] == 500
        assert body["error"]["path"] == f"/api/budgets/{bid}/export/pdf"
        assert "PDF export is not available" in body["error"]["message"]

        german = client.get(
            f"/api/budgets/{bid}/export/pdf",
            headers={**auth_headers, "Accept-Language": "de"},
        )
        assert "nicht verfügbar" in german.json()["error"]["message"]
