"""Goals router — savings goals tracked from budget categories.

A goal points at a category name and a start–end window; its progress
is the sum of actual amounts booked in that category (case-insensitive,
across the user's budgets) within the window, recomputed on every
read. Filling a goal means booking budget entries — there is no second
ledger.

Every endpoint also runs the goal-reached detector
(services.notifications): progress is computed on read, so reads are
exactly where a goal can be seen crossing 100%.
"""

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.budget import Budget
from app.models.category import Category
from app.models.savings_goal import SavingsGoal
from app.models.user import User
from app.models.yearly_goal import YearlyGoal
from app.schemas.goals import (
    GoalCreate,
    GoalRead,
    GoalUpdate,
    YearlyGoalCreate,
    YearlyGoalRead,
    YearlyGoalUpdate,
)
from app.services.goals import build_goal_read, build_yearly_goal_read
from app.services.notifications import detect_goal_notifications
from app.services.ownership import (
    get_user_goal,
    get_user_yearly_goal,
)

router = APIRouter(prefix="/api", tags=["goals"])


@router.get(
    "/goals",
    response_model=list[GoalRead],
    summary="List the user's savings goals (oldest first)",
)
def list_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[GoalRead]:
    """Return every savings goal of the logged-in user with live progress."""
    # Detection before the reads: a goal this request will show at 100%
    # gets its notification in the same pass.
    detect_goal_notifications(db, current_user.id)
    goals = (
        db.execute(
            select(SavingsGoal)
            .where(SavingsGoal.user_id == current_user.id)
            .order_by(SavingsGoal.created_at, SavingsGoal.id)
        )
        .scalars()
        .all()
    )
    return [build_goal_read(db, goal) for goal in goals]


@router.get(
    "/goals/category-names",
    response_model=list[str],
    summary="Distinct category names across the user's budgets (for goal tracking)",
)
def list_category_names(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[str]:
    """The names a goal can track — one entry per distinct category
    name, regardless of how many monthly budgets repeat it."""
    names = (
        db.execute(
            select(Category.name)
            .join(Budget, Category.budget_id == Budget.id)
            .where(Budget.user_id == current_user.id)
            .distinct()
            .order_by(Category.name)
        )
        .scalars()
        .all()
    )
    return list(names)


@router.post(
    "/goals",
    response_model=GoalRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a savings goal",
)
def create_goal(
    goal_in: GoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GoalRead:
    """Create a goal; progress starts at whatever the window already holds."""
    goal = SavingsGoal(
        user_id=current_user.id,
        name=goal_in.name,
        target_amount=goal_in.target_amount,
        start_date=goal_in.start_date,
        end_date=goal_in.end_date,
        category_name=goal_in.category_name,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    # The window can already hold enough bookings for the new goal to
    # sit at 100% — record that immediately.
    detect_goal_notifications(db, current_user.id)
    return build_goal_read(db, goal)


@router.put(
    "/goals/{goal_id}",
    response_model=GoalRead,
    summary="Update a goal's name, target, window, or tracked category",
)
def update_goal(
    goal_id: int,
    goal_in: GoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> GoalRead:
    """Update a goal. Omitted fields keep their value; a goal always
    keeps a window and a tracked category (explicit nulls are ignored)."""
    goal = get_user_goal(db, goal_id, current_user)
    # apply_update's generic contract applies explicit nulls (other
    # routers use it to clear nullable fields); a goal's window and
    # category are NOT NULL by design, so nulls are filtered here
    # instead of applied.
    update_data = goal_in.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in update_data.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    # A changed target, window, or category can push the goal over 100%.
    detect_goal_notifications(db, current_user.id)
    return build_goal_read(db, goal)


@router.delete(
    "/goals/{goal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a savings goal",
)
def delete_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a goal. Budget data is untouched — the goal only reads it."""
    goal = get_user_goal(db, goal_id, current_user)
    db.delete(goal)
    db.commit()


# ── Yearly goals — same tracking, window = one calendar year ──


@router.get(
    "/yearly-goals",
    response_model=list[YearlyGoalRead],
    summary="List the user's yearly goals (by year, oldest first)",
)
def list_yearly_goals(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[YearlyGoalRead]:
    """Return every yearly goal of the logged-in user with live progress."""
    # Detection before the reads: a year this request will show at 100%
    # gets its notification in the same pass.
    detect_goal_notifications(db, current_user.id)
    goals = (
        db.execute(
            select(YearlyGoal)
            .where(YearlyGoal.user_id == current_user.id)
            .order_by(YearlyGoal.created_at, YearlyGoal.id)
        )
        .scalars()
        .all()
    )
    return [build_yearly_goal_read(db, goal) for goal in goals]


@router.post(
    "/yearly-goals",
    response_model=YearlyGoalRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a yearly goal",
)
def create_yearly_goal(
    goal_in: YearlyGoalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> YearlyGoalRead:
    """Create a yearly goal; shown for every year, starting from what
    each year already holds."""
    goal = YearlyGoal(
        user_id=current_user.id,
        name=goal_in.name,
        target_amount=goal_in.target_amount,
        category_name=goal_in.category_name,
    )
    db.add(goal)
    db.commit()
    db.refresh(goal)
    # Any year the new goal's category already covers at 100% counts.
    detect_goal_notifications(db, current_user.id)
    return build_yearly_goal_read(db, goal)


@router.put(
    "/yearly-goals/{goal_id}",
    response_model=YearlyGoalRead,
    summary="Update a yearly goal's name, target, or tracked category",
)
def update_yearly_goal(
    goal_id: int,
    goal_in: YearlyGoalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> YearlyGoalRead:
    """Update a yearly goal. Omitted fields keep their value; explicit
    nulls are ignored (a goal always has a tracked category)."""
    goal = get_user_yearly_goal(db, goal_id, current_user)
    update_data = goal_in.model_dump(exclude_unset=True, exclude_none=True)
    for field, value in update_data.items():
        setattr(goal, field, value)
    db.commit()
    db.refresh(goal)
    # A changed target or category can push a year over 100%.
    detect_goal_notifications(db, current_user.id)
    return build_yearly_goal_read(db, goal)


@router.delete(
    "/yearly-goals/{goal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a yearly goal",
)
def delete_yearly_goal(
    goal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> None:
    """Delete a yearly goal. Budget data is untouched."""
    goal = get_user_yearly_goal(db, goal_id, current_user)
    db.delete(goal)
    db.commit()
