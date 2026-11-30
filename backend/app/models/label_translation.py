"""LabelTranslation model — a user's display translation for a row label."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.user import User


class LabelTranslation(Base):
    """A hand-entered row label and its optional display translation.

    Row labels ("Miete", "CsFloat") are user data and are stored as
    typed. This table holds the English display name shown when the UI
    or the export runs in English. One row covers every occurrence of
    the label across all budgets; labels without an entry are displayed
    exactly as stored (built-in dictionary words translate without a
    row here — a user row wins over the built-in default).

    The unique constraint is on (user_id, label-as-entered); matching at
    display time normalizes case/whitespace via ``normalize_label``.
    """

    __tablename__ = "label_translations"
    __table_args__ = (
        UniqueConstraint("user_id", "label", name="uq_label_translations_user_label"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    # Stored as entered (trimmed) — e.g. "Miete". Display matching
    # normalizes case and whitespace.
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    # The display name shown in the English UI / English export —
    # e.g. "Rent".
    translation: Mapped[str] = mapped_column(String(100), nullable=False)

    def __repr__(self) -> str:
        return f"<LabelTranslation id={self.id} label={self.label!r}>"
