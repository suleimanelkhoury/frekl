"""SavingsGoal model — a named pot filled from a tracked category."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SavingsGoal(Base):
    """A savings goal, e.g. 'Invest more' with a €2,000 target.

    A goal is always tracked: it points at a category name and a
    start–end window (month granularity — budgets are months). Its
    current amount is never stored; it is the sum of the actual amounts
    booked in categories of that name (case-insensitive, across all the
    user's budgets) inside the window, recomputed on read. The budget
    is the single source of truth — filling the goal means booking
    entries, not managing a second ledger.
    """

    __tablename__ = "savings_goals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # The goal's finish line — always positive (a zero/negative target
    # is meaningless).
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    # The tracking window. start bounds the earliest budget month that
    # counts, end the latest; the end doubles as the deadline for the
    # pace hint.
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date] = mapped_column(Date, nullable=False)
    # The tracked category (case-insensitive match at read time).
    category_name: Mapped[str] = mapped_column(String(100), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<SavingsGoal id={self.id} name={self.name!r}>"
