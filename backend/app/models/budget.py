"""Budget model — a monthly budget belonging to a user."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.income import Income
    from app.models.user import User


class Budget(Base):
    """A monthly budget, e.g. the December 2026 budget.

    A budget is identified by its ``(month, year)`` — the display name
    is derived from those two fields everywhere (localized: "Dezember
    2026" / "December 2026"). There is deliberately no stored title:
    it would only duplicate what the month and year already say.

    One user can have at most one budget per month: the unique
    constraint backs up the checks in the create/clone/update/import
    paths (see services.budget_content.assert_month_available).
    """

    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("user_id", "year", "month", name="uq_budgets_user_year_month"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    month: Mapped[int] = mapped_column(Integer, nullable=False)  # 1-12
    year: Mapped[int] = mapped_column(Integer, nullable=False)  # e.g. 2026
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    # "Last edited" stamp — bumped directly on budget edits (onupdate) and
    # from the mutating child endpoints via services.touch.touch_budget
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # ── Relationships ──────────────────────────
    # Both collections use `lazy="selectin"`: nearly every consumer
    # (detail view, summaries, comparisons, recurring/analysis/search,
    # clone, backup) walks them right after loading the budget. Selectin
    # batches those walks into ONE query per level instead of one query
    # per budget/category — a 24-budget compare drops from ~290 queries
    # to 3. (Ordered as before via order_by.)
    user: Mapped["User"] = relationship("User", back_populates="budgets")
    incomes: Mapped[list["Income"]] = relationship(
        "Income",
        back_populates="budget",
        cascade="all, delete-orphan",
        order_by="Income.id",
        lazy="selectin",
    )
    categories: Mapped[list["Category"]] = relationship(
        "Category",
        back_populates="budget",
        cascade="all, delete-orphan",
        order_by="Category.sort_order.asc(), Category.id.asc()",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Budget id={self.id} month={self.month}/{self.year}>"
