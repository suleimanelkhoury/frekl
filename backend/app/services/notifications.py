"""Goal-reached notification detection.

Progress is computed on read — there is no write moment to hook, so
the goals endpoints (and every notifications read) run this detector:
any goal whose computed progress has reached 100% and that has no
recorded notification yet gets one. Records are idempotent per
(goal_kind, goal_id, year); name and target are snapshotted at
detection time so the notification survives renames and deletions.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.notification import GoalNotification
from app.models.savings_goal import SavingsGoal
from app.models.yearly_goal import YearlyGoal
from app.services.goals import build_goal_read, build_yearly_goal_read

REACHED = 1.0


def detect_goal_notifications(db: Session, user_id: int) -> list[GoalNotification]:
    """Record 'goal reached' notifications for anything newly at 100%.

    Called from the goals endpoints and before every notifications
    read, so the bell catches up wherever the user is. Returns the
    rows created by this call (usually empty).
    """
    existing = {
        (n.goal_kind, n.goal_id, n.year)
        for n in db.execute(
            select(GoalNotification).where(GoalNotification.user_id == user_id)
        )
        .scalars()
        .all()
    }
    created: list[GoalNotification] = []

    # ── Savings goals: one record per goal ──
    for goal in (
        db.execute(select(SavingsGoal).where(SavingsGoal.user_id == user_id))
        .scalars()
        .all()
    ):
        read = build_goal_read(db, goal)
        if read.progress < REACHED:
            continue
        key = ("savings", goal.id, None)
        if key in existing:
            continue
        created.append(
            GoalNotification(
                user_id=user_id,
                goal_kind="savings",
                goal_id=goal.id,
                year=None,
                name=goal.name,
                target_amount=goal.target_amount,
            )
        )
        existing.add(key)

    # ── Yearly goals: one record per reached year ──
    for goal in (
        db.execute(select(YearlyGoal).where(YearlyGoal.user_id == user_id))
        .scalars()
        .all()
    ):
        read = build_yearly_goal_read(db, goal)
        for progress in read.years:
            if progress.progress < REACHED:
                continue
            key = ("yearly", goal.id, progress.year)
            if key in existing:
                continue
            created.append(
                GoalNotification(
                    user_id=user_id,
                    goal_kind="yearly",
                    goal_id=goal.id,
                    year=progress.year,
                    name=goal.name,
                    target_amount=goal.target_amount,
                )
            )
            existing.add(key)

    if created:
        db.add_all(created)
        db.commit()
        for row in created:
            db.refresh(row)
    return created
