"""Pydantic schemas for Category — create, update, response (with nested items)."""

from typing import TYPE_CHECKING, Annotated

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.fields import RowLabel

if TYPE_CHECKING:
    from app.schemas.expense_item import ExpenseItemResponse

# Sort order within a budget — non-negative.
CategorySortOrder = Annotated[int, Field(ge=0)]


class CategoryBase(BaseModel):
    """Shared fields for category entries."""

    name: RowLabel
    sort_order: CategorySortOrder = 0


class CategoryCreate(CategoryBase):
    """Request body for creating a category."""

    pass


class CategoryUpdate(BaseModel):
    """Request body for updating a category — all fields optional."""

    name: RowLabel | None = None
    sort_order: CategorySortOrder | None = None


class CategoryResponse(CategoryBase):
    """Category returned to the client, including nested expense items."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    budget_id: int
    items: list["ExpenseItemResponse"] = []
