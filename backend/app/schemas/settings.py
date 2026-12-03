"""Pydantic schemas for user settings (currently: the round-up target)."""

from pydantic import BaseModel

from app.schemas.fields import RowLabel


class RoundUpSettingRead(BaseModel):
    """The round-up target; both fields null = the built-in default
    (the "MSCI World" row in the investments category)."""

    category_name: str | None
    row_label: str | None


class RoundUpSettingUpdate(BaseModel):
    """Request body for setting the round-up target.

    Both fields are required — a target is a category/row pair. Sending
    nulls is not supported; use DELETE to reset to the built-in default.
    """

    category_name: RowLabel
    row_label: RowLabel
