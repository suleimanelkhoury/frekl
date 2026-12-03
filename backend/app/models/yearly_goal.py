"""YearlyGoal model — a savings goal that repeats every calendar year."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class YearlyGoal(Base):
    """A yearly savings goal, e.g. '€2,000 into Investments every year'.

    Tracked exactly like SavingsGoal, but the window is implicit and
    repeating: the goal is shown for EVERY year in the user's budget
    range, each year's progress being the sum of the actual amounts
    booked in the tracked category (case-insensitive) across that
    year's budgets, recomputed on read. One definition — one row —
    covers all years.
    """

    __tablename__ = "yearly_goals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # The per-year target.
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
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
        return f"<YearlyGoal id={self.id} name={self.name!r}>"
