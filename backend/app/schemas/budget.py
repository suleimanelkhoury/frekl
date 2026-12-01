"""Pydantic schemas for Budget — create, update, response, and detail (nested).

A budget is identified by its ``(month, year)`` — there is no stored
title. The UI derives the display name from the month and year
(localized: "Dezember 2026" / "December 2026").
"""

from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING, Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator

if TYPE_CHECKING:
    # Forward refs below; resolved at runtime by
    # BudgetDetail.model_rebuild() in app/schemas/__init__.py (pydantic
    # resolves deferred types from the rebuilding module's namespace).
    from app.schemas.category import CategoryResponse
    from app.schemas.income import IncomeResponse

# Shared budget field constraints (create / update / clone).
BudgetMonth = Annotated[int, Field(ge=1, le=12)]
BudgetYear = Annotated[int, Field(ge=1900, le=2100)]


class PrefillStrategy(str, Enum):
    """How a new budget's projected (SOLL) rows are filled from history.

    Sent with POST /api/budgets; see app/services/prefill.py for the
    drafting rules. "last" copies the previous budget's plan (with the
    correct Extra carryover), "average" plans from the actual spending
    of the last up to three budgets.
    """

    NONE = "none"
    LAST = "last"
    AVERAGE = "average"


class BudgetBase(BaseModel):
    """Shared month/year fields for budget creation and cloning."""

    month: BudgetMonth
    year: BudgetYear


class BudgetCreate(BudgetBase):
    """Request body for creating a budget."""

    prefill: PrefillStrategy = Field(
        default=PrefillStrategy.NONE,
        description=(
            "How to draft the new budget's SOLL rows from history: "
            "none (blank), last (previous budget's plan), or average "
            "(recurring rows' actual spending over the last up to "
            "three budgets)."
        ),
    )


class BudgetUpdate(BaseModel):
    """Request body for updating a budget — all fields optional."""

    month: BudgetMonth | None = None
    year: BudgetYear | None = None


class BudgetClone(BudgetBase):
    """Request body for cloning a budget into a new month.

    Powers the recurring-expense-templates feature: the source budget's
    categories, items, and income are copied. Actual amounts are zeroed
    out unless `copy_actuals` is true.
    """

    copy_actuals: bool = Field(
        default=False,
        description="If true, copy actual amounts too; otherwise zero them out.",
    )


class BudgetResponse(BudgetBase):
    """Budget data returned in list views (no nested data)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("created_at", "updated_at", mode="after")
    @classmethod
    def naive_datetimes_are_utc(cls, v: datetime) -> datetime:
        """Attach UTC to tz-naive timestamps.

        SQLite's CURRENT_TIMESTAMP returns naive datetimes that are
        actually UTC — without an explicit offset, browsers parse them
        as local time and every displayed time is off by the UTC
        offset. PostgreSQL returns tz-aware values, which pass through
        untouched.
        """
        return v.replace(tzinfo=UTC) if v.tzinfo is None else v


class BudgetDetail(BudgetResponse):
    """Budget with nested categories, items, and income — for the detail view."""

    incomes: list["IncomeResponse"] = []
    categories: list["CategoryResponse"] = []
