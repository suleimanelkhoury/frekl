"""PDF export service — render a budget's Excel export as a PDF.

The PDF is supposed to look like the Excel export, so instead of
rebuilding the layout with a PDF library (a second implementation that
would inevitably drift from the Excel one) we generate the *same*
styled workbook via :func:`build_budget_excel` and let LibreOffice
convert it. LibreOffice honors the A4 print setup baked into the sheet
(paper size, portrait, fit-to-width) and the fonts referenced by name,
so the PDF is exactly what printing the Excel export produces.

Where LibreOffice runs is a configuration decision, not a code one:

- ``PDF_CONVERTER_URL`` set (production): the workbook bytes go to the
  converter sidecar (``converter/``) over HTTP. That keeps the ~500 MB
  LibreOffice install and the memory spike of every conversion out of the
  API image, and lets the converter scale on its own.
- unset (dev machines, single-container setups): shell out to a
  ``soffice`` on PATH, if there is one.

One deviation from the Excel export in both cases: the cosmetic DIAGRAMME
sheet is skipped, so the PDF contains only the BUDGET sheet.

Formula results are covered too: openpyxl always writes
``<calcPr fullCalcOnLoad="1"/>`` (it stores formulas without cached
results), so LibreOffice computes the sums when loading the workbook
before converting it.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import httpx
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import PdfExportError
from app.core.logging import get_logger
from app.models.budget import Budget
from app.services.excel_export import build_budget_excel

logger = get_logger(__name__)

# LibreOffice's first run creates a user profile; conversions normally
# finish in 1–3 s, but cold starts on slow disks can take longer.
CONVERSION_TIMEOUT_S = 120

# What a real PDF starts with — also the sanity check on the converter's
# reply, so a proxy page or an error page never reaches the browser.
PDF_MAGIC = b"%PDF-"


def build_budget_pdf(budget: Budget, db: Session, *, lang: str = "de") -> bytes:
    """Render a budget's Excel export as a PDF and return its bytes.

    ``lang`` selects the fixed labels' language (see
    :func:`build_budget_excel`) — the PDF mirrors the Excel export of the
    same language.
    """
    xlsx_bytes = build_budget_excel(budget, db, include_chart_sheet=False, lang=lang)

    if settings.PDF_CONVERTER_URL:
        return _convert_via_service(xlsx_bytes)
    return _convert_locally(xlsx_bytes)


def _client(timeout_s: float) -> httpx.Client:
    """HTTP client for the converter — an indirection so tests can stub it."""
    return httpx.Client(timeout=timeout_s)


def _convert_via_service(xlsx_bytes: bytes) -> bytes:
    """Ask the converter sidecar to turn the workbook into a PDF."""
    url = settings.PDF_CONVERTER_URL
    try:
        with _client(settings.PDF_CONVERTER_TIMEOUT_SECONDS) as client:
            response = client.post(
                url,
                content=xlsx_bytes,
                headers={"Content-Type": "application/octet-stream"},
            )
    except httpx.TimeoutException as exc:
        logger.error("pdf_conversion_failed", reason="converter_timeout", url=url)
        raise PdfExportError(
            detail_en="The PDF export took too long. Please try again.",
            detail_de="Der PDF-Export hat zu lange gedauert. Bitte versuche es erneut.",
        ) from exc
    except httpx.HTTPError as exc:
        # The converter is an internal service, so an unreachable one means
        # it is not up yet — the user gets a retry message, not the URL.
        logger.error("pdf_conversion_failed", reason="converter_unreachable", url=url)
        raise PdfExportError(
            detail_en="The PDF export service is not available. Please try again.",
            detail_de="Der PDF-Export-Dienst ist nicht verfügbar. Bitte versuche es erneut.",
        ) from exc

    if response.status_code == 200 and response.content[: len(PDF_MAGIC)] == PDF_MAGIC:
        return response.content

    if response.status_code == 503:
        # All conversion slots are taken — worth a retry, not a bug report.
        logger.info("pdf_conversion_busy", url=url)
        raise PdfExportError(
            detail_en="Too many PDF exports are running right now. Please try again.",
            detail_de="Zu viele PDF-Exports laufen gerade. Bitte versuche es erneut.",
        )

    logger.error(
        "pdf_conversion_failed",
        reason="converter_response",
        status_code=response.status_code,
        content_type=response.headers.get("content-type"),
    )
    raise PdfExportError(
        detail_en="The PDF export failed. Please try again.",
        detail_de="Der PDF-Export ist fehlgeschlagen. Bitte versuche es erneut.",
    )


def _convert_locally(xlsx_bytes: bytes) -> bytes:
    """Convert with a local soffice — the fallback without a converter."""
    soffice = shutil.which("soffice")
    if soffice is None:
        raise PdfExportError(
            detail_en="PDF export is not available on this server.",
            detail_de="Der PDF-Export ist auf diesem Server nicht verfügbar.",
        )

    with tempfile.TemporaryDirectory(prefix="frekl-pdf-") as tmp:
        tmp_path = Path(tmp)
        source = tmp_path / "budget.xlsx"
        source.write_bytes(xlsx_bytes)

        # One profile per conversion: parallel requests must not fight
        # over LibreOffice's single-instance profile lock.
        profile = tmp_path / "lo-profile"
        command = [
            soffice,
            "--headless",
            "--norestore",
            "--nologo",
            f"-env:UserInstallation=file://{profile}",
            "--convert-to",
            "pdf:calc_pdf_Export",
            "--outdir",
            str(tmp_path),
            str(source),
        ]
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                timeout=CONVERSION_TIMEOUT_S,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            logger.error(
                "pdf_conversion_failed",
                reason="timeout",
                timeout_s=CONVERSION_TIMEOUT_S,
            )
            raise PdfExportError(
                detail_en="The PDF export took too long. Please try again.",
                detail_de="Der PDF-Export hat zu lange gedauert. Bitte versuche es erneut.",
            ) from exc

        pdf = tmp_path / "budget.pdf"
        if result.returncode != 0 or not pdf.is_file():
            logger.error(
                "pdf_conversion_failed",
                reason="conversion",
                returncode=result.returncode,
                output_created=pdf.is_file(),
            )
            raise PdfExportError(
                detail_en="The PDF export failed. Please try again.",
                detail_de="Der PDF-Export ist fehlgeschlagen. Bitte versuche es erneut.",
            )

        return pdf.read_bytes()
