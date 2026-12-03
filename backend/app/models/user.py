"""User model — application user with email + password authentication."""

from datetime import datetime

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class User(Base):
    """A registered user of the budget app."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    # Set by the change-password endpoint: JWTs whose iat claim predates
    # this stamp are rejected by get_current_user, which logs out every
    # other session the moment the password changes. NULL (the default)
    # means no credential change yet — all tokens stay valid. Checked on
    # the already-loaded user row, so it costs no extra query.
    sessions_invalidated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )
    # ── Calculator round-up target ──────────────
    # Where the calculator's round-up difference lands: a category name
    # + row label, matched case-insensitively against the active budget
    # (names are per-month; the pair is the stable identity). NULL =
    # the built-in default: the "MSCI World" row in the investments
    # category.
    round_up_category: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None
    )
    round_up_row_label: Mapped[str | None] = mapped_column(
        String(100), nullable=True, default=None
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # ── Relationships ──────────────────────────
    # Deliberately default-lazy (NOT selectin): `user` is loaded by the
    # auth dependency on EVERY request, and most endpoints never touch
    # the budgets. The services that need them call
    # `chronological_budgets(user.budgets)` once; with selectin here the
    # budget rows would be fetched eagerly on every authenticated
    # request regardless.
    budgets: Mapped[list["Budget"]] = relationship(  # noqa: F821
        "Budget",
        back_populates="user",
        cascade="all, delete-orphan",
        order_by="Budget.year.desc(), Budget.month.desc()",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"
