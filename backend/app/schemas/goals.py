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
