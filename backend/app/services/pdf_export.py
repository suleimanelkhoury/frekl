"""PDF export service — render a budget's Excel export as a PDF.

The PDF is supposed to look like the Excel counterpart, so instead of
rebuilding the layout with a PDF library (a second implementation that
would inevitably drift from the Excel one) we generate the *same*
styled workbook via :func:`build_budget_excel` and let LibreOffice
convert it. LibreOffice honors the A4 print setup baked into the sheet
(paper size, portrait, fit-to-width) and the fonts referenced by name,
so the PDF is exactly what printing the Excel export produces.

Two deviations from the Excel export:

- The cosmetic DIAGRAMME sheet is skipped, so the PDF contains only the
  BUDGET sheet.

Formula results are covered too: openpyxl always writes
``<calcPr fullCalcOnLoad="1"/>`` (it stores formulas without cached
results), so LibreOffice computes the sums when loading the workbook
before converting it.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

from sqlalchemy.orm import Session

from app.core.exceptions import PdfExportError
from app.core.logging import get_logger
from app.models.budget import Budget
from app.services.excel_export import build_budget_excel

logger = get_logger(__name__)

# LibreOffice's first run creates a user profile; conversions normally
# finish in 1–3 s, but cold starts on slow disks can take longer.
CONVERSION_TIMEOUT_S = 120


def build_budget_pdf(budget: Budget, db: Session, *, lang: str = "de") -> bytes:
    """Render a budget's Excel export as a PDF and return its bytes.

    ``lang`` selects the fixed labels' language (see
    :func:`build_budget_excel`) — the PDF mirrors the Excel export of
    the same language.
    """
    xlsx_bytes = build_budget_excel(
        budget, db, include_chart_sheet=False, lang=lang
    )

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
