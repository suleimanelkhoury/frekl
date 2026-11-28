"""Pydantic schemas for ExpenseItem — create, update, response."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import MoneyAmount, RowLabel


class ExpenseItemBase(BaseModel):
    """Shared fields for expense items.

    Costs may be negative (e.g. refunds, rebates, adjustments), so no lower
    bound is enforced.
    """

    label: RowLabel
    projected_cost: MoneyAmount = Decimal("0")
    actual_cost: MoneyAmount = Decimal("0")


class ExpenseItemCreate(ExpenseItemBase):
    """Request body for creating an expense item."""

    pass


class ExpenseItemUpdate(BaseModel):
    """Request body for updating an expense item — all fields optional."""

    label: RowLabel | None = None
    projected_cost: MoneyAmount | None = None
    actual_cost: MoneyAmount | None = None


class ExpenseItemResponse(ExpenseItemBase):
    """Expense item returned to the client, including the calculated difference."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    category_id: int
    difference: Decimal
