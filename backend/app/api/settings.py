"""Settings router — user preferences (currently: the round-up target).

The round-up target is a category/row name pair, matched
case-insensitively against the active budget when the calculator
commits (names are per-month; the pair is the stable identity across
months). Storing it as names — not IDs — keeps it valid as budgets
clone forward. NULL columns mean the built-in default: the "MSCI
World" row in the investments category.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.exceptions import BadRequestError
from app.models.budget import Budget
from app.models.category import Category
from app.models.expense_item import ExpenseItem
from app.models.user import User
from app.schemas.settings import RoundUpSettingRead, RoundUpSettingUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _read(user: User) -> RoundUpSettingRead:
    return RoundUpSettingRead(
        category_name=user.round_up_category,
        row_label=user.round_up_row_label,
    )


@router.get(
    "/round-up",
    response_model=RoundUpSettingRead,
    summary="Read the round-up target (nulls = built-in default)",
)
def read_round_up_setting(
    current_user: User = Depends(get_current_user),
) -> RoundUpSettingRead:
    return _read(current_user)


@router.get(
    "/round-up/rows",
    response_model=list[str],
    summary="Distinct row labels within a category (round-up picker)",
)
def list_round_up_rows(
    category_name: str = Query(min_length=1, max_length=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[str]:
    """The row labels a round-up target can point at, for the given
    category, across all of the user's budgets."""
    labels = (
        db.execute(
            select(ExpenseItem.label)
            .join(Category, ExpenseItem.category_id == Category.id)
            .join(Budget, Category.budget_id == Budget.id)
            .where(Budget.user_id == current_user.id)
            .where(Category.name.ilike(category_name.strip()))
            .distinct()
            .order_by(ExpenseItem.label)
        )
        .scalars()
        .all()
    )
    return list(labels)


@router.put(
    "/round-up",
    response_model=RoundUpSettingRead,
    summary="Set the round-up target (category + row)",
)
def update_round_up_setting(
    setting_in: RoundUpSettingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoundUpSettingRead:
    """Store the round-up target. The category and row must exist in at
    least one of the user's budgets (case-insensitive)."""
    category_name = setting_in.category_name.strip()
    row_label = setting_in.row_label.strip()
    exists = (
        db.execute(
            select(ExpenseItem.id)
            .join(Category, ExpenseItem.category_id == Category.id)
            .join(Budget, Category.budget_id == Budget.id)
            .where(Budget.user_id == current_user.id)
            .where(Category.name.ilike(category_name))
            .where(ExpenseItem.label.ilike(row_label))
            .limit(1)
        )
        .scalars()
        .first()
    )
    if exists is None:
        raise BadRequestError(
            "That category and row combination doesn't exist in your "
            "budgets yet — book the row first, then choose it here.",
            "Diese Kategorie-Zeilen-Kombination existiert noch nicht in "
            "deinen Budgets — buche die Zeile zuerst, wähle sie dann hier.",
        )
    current_user.round_up_category = category_name
    current_user.round_up_row_label = row_label
    db.commit()
    db.refresh(current_user)
    return _read(current_user)


@router.delete(
    "/round-up",
    response_model=RoundUpSettingRead,
    summary="Reset the round-up target to the built-in default",
)
def reset_round_up_setting(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RoundUpSettingRead:
    current_user.round_up_category = None
    current_user.round_up_row_label = None
    db.commit()
    return _read(current_user)
