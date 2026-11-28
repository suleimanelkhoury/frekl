"""Pydantic schemas for Income — create, update, response."""

from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import MoneyAmount, RowLabel


class IncomeBase(BaseModel):
    """Shared fields for income entries.

    Amounts may be negative (e.g. refunds, adjustments, overpayments), so no
    lower bound is enforced.
    """

    label: RowLabel
    projected_amount: MoneyAmount = Decimal("0")
    actual_amount: MoneyAmount = Decimal("0")


class IncomeCreate(IncomeBase):
    """Request body for creating an income entry."""

    pass


class IncomeUpdate(BaseModel):
    """Request body for updating an income entry — all fields optional."""

    label: RowLabel | None = None
    projected_amount: MoneyAmount | None = None
    actual_amount: MoneyAmount | None = None


class IncomeResponse(IncomeBase):
    """Income entry returned to the client, including the calculated difference."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    budget_id: int
    difference: Decimal
