"""Pydantic schema for Excel import response."""

from pydantic import BaseModel

from app.schemas.budget import BudgetMonth, BudgetYear


class ExcelImportResponse(BaseModel):
    """Response returned after a successful Excel import.

    The imported budget is identified by its ``month``/``year`` (parsed
    from the sheet's title cell); there is no stored budget title.
    """

    budget_id: int
    month: BudgetMonth
    year: BudgetYear
    categories_imported: int
    income_imported: int
    items_imported: int
    message: str = "Budget imported successfully"
