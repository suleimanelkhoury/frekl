"""Pydantic schemas for savings goals."""

from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.fields import PositiveAmount, RowLabel


class GoalCreate(BaseModel):
    """Request body for creating a savings goal.

    Every goal is tracked: progress is computed from the actual amounts
    booked in `category_name` (case-insensitive) across the user's
    budgets, inside the start–end window.
    """

    name: RowLabel
    target_amount: PositiveAmount
    start_date: date
    end_date: date
    category_name: RowLabel


class GoalUpdate(BaseModel):
    """Request body for updating a goal — all fields optional.

    Omitted fields keep their value. There is no clearing: a goal
    always has a window and a tracked category, so explicitly-sent
    nulls are ignored rather than applied.
    """

    name: RowLabel | None = None
    target_amount: PositiveAmount | None = None
    start_date: date | None = None
    end_date: date | None = None
    category_name: RowLabel | None = None


class GoalRead(BaseModel):
    """A savings goal with its live progress.

    `current_amount` is the tracked sum; `remaining` is target −
    current (negative = overfilled); `progress` is current / target
    (can exceed 1.0).
    """

    id: int
    name: str
    target_amount: Decimal
    start_date: date
    end_date: date
    category_name: str
    current_amount: Decimal
    remaining: Decimal
    progress: float
    created_at: datetime
    updated_at: datetime


class YearlyGoalCreate(BaseModel):
    """Request body for creating a yearly goal (shown for every year)."""

    name: RowLabel
    target_amount: PositiveAmount
    category_name: RowLabel


class YearlyGoalUpdate(BaseModel):
    """Request body for updating a yearly goal — all fields optional.

    Omitted fields keep their value; explicitly-sent nulls are ignored
    (a goal always has a tracked category).
    """

    name: RowLabel | None = None
    target_amount: PositiveAmount | None = None
    category_name: RowLabel | None = None


class YearlyProgress(BaseModel):
    """One year's progress of a yearly goal."""

    year: int
    current_amount: Decimal
    remaining: Decimal
    progress: float


class YearlyGoalRead(BaseModel):
    """A yearly goal with its progress for every tracked year.

    `years` spans the user's budget years, always including the current
    one — one entry per year, newest not guaranteed (sorted ascending);
    the frontend decides the display order.
    """

    id: int
    name: str
    target_amount: Decimal
    category_name: str
    years: list[YearlyProgress]
    created_at: datetime
    updated_at: datetime
