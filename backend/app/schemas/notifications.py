"""Pydantic schemas for goal notifications."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class NotificationRead(BaseModel):
    """A 'goal reached' record shown in the header bell.

    `name` and `target_amount` are snapshots taken when the goal
    reached its target — the goal may have been renamed or deleted
    since. `year` is set for yearly goals (one record per reached
    year) and null for savings goals.
    """

    model_config = ConfigDict(from_attributes=True)

    id: int
    goal_kind: str
    goal_id: int
    year: int | None
    name: str
    target_amount: Decimal
    created_at: datetime
    read_at: datetime | None


class UnreadCountRead(BaseModel):
    """The number of unread notifications (drives the bell badge)."""

    unread: int
