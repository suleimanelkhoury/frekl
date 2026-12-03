"""Savings goal calculations — turning goal rows into their API shapes.

Both goal kinds share one aggregation: the sum of the actual amounts
booked in a category (case-insensitive) across the user's budgets,
bounded by a month window. SavingsGoal carries the window explicitly;
YearlyGoal derives one Jan 1 .. Dec 31 window per tracked year.
Nothing is denormalized into the goal rows, so the numbers can never
drift from the budget data they come from.
"""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.models.category import Category
from app.models.expense_item import ExpenseItem
from app.models.savings_goal import SavingsGoal
from app.models.yearly_goal import YearlyGoal
from app.schemas.goals import GoalRead, YearlyGoalRead, YearlyProgress

# Money is always reported with the same 2-decimal shape the DB columns
# carry.
_CENTS = Decimal("0.01")


def _month_key(year: int, month: int) -> int:
    """A comparable key for a budget month: 2026-12 → 24232."""
    return year * 12 + month


def tracked_sum(
    db: Session,
    user_id: int,
    category_name: str,
    start: date,
    end: date,
) -> Decimal:
    """Sum the actual amounts booked in a category within a window.

    Matches categories by name case-insensitively across ALL of the
    user's budgets (categories are per-month rows that share a name),
    limited to budget months inside the window.
    """
    start_key = _month_key(start.year, start.month)
    end_key = _month_key(end.year, end.month)
    month = Budget.year * 12 + Budget.month
    stmt = (
        select(func.coalesce(func.sum(ExpenseItem.actual_cost), 0))
        .join(Category, ExpenseItem.category_id == Category.id)
        .join(Budget, Category.budget_id == Budget.id)
        .where(Budget.user_id == user_id)
        .where(func.lower(Category.name) == func.lower(category_name))
        .where(month >= start_key)
        .where(month <= end_key)
    )
    return Decimal(str(db.execute(stmt).scalar_one())).quantize(_CENTS)


def progress_ratio(current: Decimal, target: Decimal) -> float:
    """current / target, rounded the way the API reports progress.

    An empty target reads as 0.0 (the division never runs); the value
    can exceed 1.0 for an overfilled goal. Both goal builders and the
    notification detector share this, so a goal shown at 100% is
    exactly a goal counted as reached.
    """
    if not target:
        return 0.0
    return round(float(current / target), 4)


def year_span(db: Session, user_id: int) -> tuple[int, int]:
    """The (first, last) year a yearly goal is tracked for.

    Spans the user's budget years and always includes the current one
    — a year without budgets still shows (at zero) so a yearly goal
    reads as a standing annual target. Computed once per request and
    shared by the read builder and the notification detector.
    """
    years = (
        db.execute(select(Budget.year).where(Budget.user_id == user_id).distinct())
        .scalars()
        .all()
    )
    current = date.today().year
    if not years:
        return current, current
    return min(min(years), current), max(max(years), current)


def build_goal_read(db: Session, goal: SavingsGoal) -> GoalRead:
    """Compute the API representation of a savings goal."""
    current = tracked_sum(
        db, goal.user_id, goal.category_name, goal.start_date, goal.end_date
    )
    return GoalRead(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        start_date=goal.start_date,
        end_date=goal.end_date,
        category_name=goal.category_name,
        current_amount=current,
        remaining=(goal.target_amount - current).quantize(_CENTS),
        progress=progress_ratio(current, goal.target_amount),
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )


def build_yearly_goal_read(db: Session, goal: YearlyGoal) -> YearlyGoalRead:
    """Compute a yearly goal's progress for every year it is shown for."""
    first, last = year_span(db, goal.user_id)
    years = []
    for year in range(first, last + 1):
        current = tracked_sum(
            db,
            goal.user_id,
            goal.category_name,
            date(year, 1, 1),
            date(year, 12, 31),
        )
        years.append(
            YearlyProgress(
                year=year,
                current_amount=current,
                remaining=(goal.target_amount - current).quantize(_CENTS),
                progress=progress_ratio(current, goal.target_amount),
            )
        )
    return YearlyGoalRead(
        id=goal.id,
        name=goal.name,
        target_amount=goal.target_amount,
        category_name=goal.category_name,
        years=years,
        created_at=goal.created_at,
        updated_at=goal.updated_at,
    )
