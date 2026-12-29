"""GoalNotification model — a 'goal reached' record for the bell."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class GoalNotification(Base):
    """A notification that a goal's progress reached (or passed) 100%.

    Created by the goals read endpoints: progress is computed on read,
    so the moment a list shows a goal at 100% that wasn't recorded
    before, a notification row is written. Name and target are
    snapshotted — the goal may later be renamed or deleted, and the
    notification still tells its story. For yearly goals one row per
    reached year (``year`` set); savings goals have ``year = NULL``.
    """

    __tablename__ = "goal_notifications"
    __table_args__ = (
        # One record per reached goal (per reached year for yearly
        # goals). year is NULL for savings goals, and NULLs are distinct
        # in a plain unique constraint — so two partial unique indexes
        # cover the two kinds: savings keyed without year, yearly keyed
        # with it. These are the concurrency backstop for the detector
        # (see services.notifications._insert_new_records).
        Index(
            "uq_goal_notifications_savings",
            "user_id",
            "goal_kind",
            "goal_id",
            unique=True,
            sqlite_where=text("year IS NULL"),
            postgresql_where=text("year IS NULL"),
        ),
        Index(
            "uq_goal_notifications_yearly",
            "user_id",
            "goal_kind",
            "goal_id",
            "year",
            unique=True,
            sqlite_where=text("year IS NOT NULL"),
            postgresql_where=text("year IS NOT NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # 'savings' | 'yearly'
    goal_kind: Mapped[str] = mapped_column(String(10), nullable=False)
    goal_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    # Which year of a yearly goal was reached; NULL for savings goals.
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Snapshot at detection time.
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    target_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    def __repr__(self) -> str:
        return f"<GoalNotification id={self.id} name={self.name!r}>"
