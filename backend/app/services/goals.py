"""Savings goal calculations — turning a goal row into its API shape.

A goal's progress is the sum of the actual amounts booked in its
category (case-insensitive) across the user's budgets, bounded by the
goal's month window. Nothing is denormalized into the goal row, so the
numbers can never drift from the budget data they come from.
"""

from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category
from app.models.expense_item import ExpenseItem
from app.models.savings_goal import SavingsGoal
from app.schemas.goals import GoalRead

# Money is always reported with the same 2-decimal shape the DB columns
# carry.
_CENTS = Decimal("0.01")


def _month_key(year: int, month: int) -> int:
    """A comparable key for a budget month: 2026-12 → 24232."""
    return year * 12 + month


def tracked_amount(db: Session, goal: SavingsGoal) -> Decimal:
    """Sum the actual amounts booked in the goal's tracked category.

    Matches categories by name case-insensitively across ALL of the
    user's budgets (categories are per-month rows that share a name),
    limited to budget months inside the goal's window.
    """
    start_key = _month_key(goal.start_date.year, goal.start_date.month)
    end_key = _month_key(goal.end_date.year, goal.end_date.month)
    month = Budget.year * 12 + Budget.month
    stmt = (
        select(func.coalesce(func.sum(ExpenseItem.actual_cost), 0))
        .join(Category, ExpenseItem.category_id == Category.id)
        .join(Budget, Category.budget_id == Budget.id)
        .where(Budget.user_id == goal.user_id)
        .where(func.lower(Category.name) == func.lower(goal.category_name))
        .where(month >= start_key)
        .where(month <= end_key)
    )
    return Decimal(str(db.execute(stmt).scalar_one())).quantize(_CENTS)


def build_goal_read(db: Session, goal: SavingsGoal) -> GoalRead:
    """Compute the API representation of a goal from its tracked data."""
    current = tracked_amount(db, goal)
    remaining = (goal.target_amount - current).quantize(_CENTS)
    progress = float(current / goal.target_amount) if goal.target_amount else 0.0
    return GoalRead(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        start_date=goal.start_date,
        end_date=goal.end_date,
        category_name=goal.category_name,
        current_amount=current,
        remaining=remaining,
        progress=round(progress, 4),
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )
