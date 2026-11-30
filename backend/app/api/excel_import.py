"""Excel import router — upload .xlsx and create a budget from it."""

from fastapi import APIRouter, Depends, File, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import BadRequestError, ConflictError
from app.models.user import User
from app.schemas.excel import ExcelImportResponse
from app.services.excel_import import parse_excel_and_create_budget

router = APIRouter(prefix="/api/budgets", tags=["excel-import"])


def _raise_too_large() -> None:
    """Reject an oversized upload with the bilingual limit message."""
    raise BadRequestError(
        detail_en=(
            "File is too large "
            f"(maximum {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB)."
        ),
        detail_de=(
            "Die Datei ist zu groß "
            f"(maximal {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB)."
        ),
    )


@router.post(
    "/import",
    response_model=ExcelImportResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Import a budget from an Excel file",
)
async def import_budget(
    file: UploadFile = File(..., description="A .xlsx file to import"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ExcelImportResponse:
    """Upload an .xlsx file and create a budget from it.

    The Excel file should contain:
    - Income rows (Einkommen, Extra) with SOLL/IST columns
    - Category headers (Wohnen, Transport, Essen, etc.)
    - Expense items under each category with SOLL/IST columns
    """
    # Validate file type — only .xlsx is supported (openpyxl cannot
    # parse the legacy .xls binary format anyway).
    if not file.filename:
        raise BadRequestError(
            detail_en="No filename provided.",
            detail_de="Kein Dateiname angegeben.",
        )
    if not file.filename.lower().endswith(".xlsx"):
        raise BadRequestError(
            detail_en="File must be an Excel file (.xlsx).",
            detail_de="Die Datei muss eine Excel-Datei (.xlsx) sein.",
        )

    # Reject oversized uploads before reading them into memory.
    # starlette populates UploadFile.size while parsing the multipart
    # body; the capped read below also covers a missing/unknown size.
    if file.size is not None and file.size > settings.MAX_UPLOAD_BYTES:
        _raise_too_large()

    # Read at most MAX_UPLOAD_BYTES + 1 bytes so the request can never
    # pull more than the limit into memory.
    file_bytes = await file.read(settings.MAX_UPLOAD_BYTES + 1)
    if len(file_bytes) > settings.MAX_UPLOAD_BYTES:
        _raise_too_large()
    if not file_bytes:
        raise BadRequestError(
            detail_en="Uploaded file is empty.",
            detail_de="Die hochgeladene Datei ist leer.",
        )

    # Parse and create the budget
    try:
        budget, cat_count, income_count, items_count = parse_excel_and_create_budget(
            file_bytes, current_user, db
        )
    except ConflictError:
        # A budget with identical content already exists — propagate as 409.
        raise
    except ValueError as exc:
        raise BadRequestError(
            detail_en=str(exc),
            detail_de=f"Excel-Import fehlgeschlagen: {exc}",
        ) from exc

    return ExcelImportResponse(
        budget_id=budget.id,
        month=budget.month,
        year=budget.year,
        categories_imported=cat_count,
        income_imported=income_count,
        items_imported=items_count,
    )
