"""Pydantic schemas for LabelTranslation — create, update, response."""

from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.schemas.fields import RowLabel


class LabelTranslationCreate(BaseModel):
    """Request body for creating (or upserting) a label translation."""

    label: RowLabel
    translation: RowLabel


class LabelTranslationUpdate(BaseModel):
    """Request body for updating a translation's display name."""

    translation: RowLabel


class LabelRename(BaseModel):
    """Request body for renaming a stored label everywhere it appears."""

    label: RowLabel
    new_label: RowLabel


class RenameResultResponse(BaseModel):
    """How many stored rows the rename touched."""

    items: int
    incomes: int


class LabelTranslationResponse(BaseModel):
    """One label translation entry."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    label: str
    translation: str


class UsedLabelResponse(BaseModel):
    """One distinct row label the user has entered, with its current
    German display name (``None`` when untranslated)."""

    label: str
    occurrences: int
    kinds: list[str]  # "item" and/or "income"
    translation: str | None
    source: Literal["user", "builtin"] | None
