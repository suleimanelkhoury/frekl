"""Goal-reached notification detection.

Progress is computed on read — there is no write moment to hook, so
the goals endpoints (and every notifications read) run this detector:
any goal whose computed progress has reached 100% and that has no
recorded notification yet gets one. Records are idempotent per
(goal_kind, goal_id, year); name and target are snapshotted at
detection time so the notification survives renames and deletions.

The bell polls the unread count every minute, so the detector is
written to be free when there is nothing to do: recorded goals and
years are skipped before any aggregation runs — only the sums behind
missing records are ever computed.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session

from app.models.notification import GoalNotification
from app.models.savings_goal import SavingsGoal
from app.models.yearly_goal import YearlyGoal
from app.services.goals import progress_ratio, tracked_sum, year_span

# progress_ratio rounds the way the API reports progress, so "shown
# at 100%" and "counted as reached" are the same threshold.
REACHED = 1.0


def _existing_records(db: Session, user_id: int) -> set[tuple[str, int, int | None]]:
    """The (goal_kind, goal_id, year) triples already recorded — the
    detector's skip list. Projects only the three key columns: the
    poll reads this on every bell refresh and never needs the rest."""
    return set(
        db.execute(
            select(
                GoalNotification.goal_kind,
                GoalNotification.goal_id,
                GoalNotification.year,
            ).where(GoalNotification.user_id == user_id)
        ).all()
    )


def _user_has_goals(db: Session, user_id: int) -> bool:
    """One indexed EXISTS over both goal kinds. The bell polls the
    unread count forever, and most users have no goals for most of
    that time — computing anything requires the goal rows anyway, so
    this keeps goal-less polls from ever touching the notifications
    table."""
    has_savings = (
        db.execute(
            select(SavingsGoal.id).where(SavingsGoal.user_id == user_id).limit(1)
        ).first()
        is not None
    )
    if has_savings:
        return True
    return (
        db.execute(
            select(YearlyGoal.id).where(YearlyGoal.user_id == user_id).limit(1)
        ).first()
        is not None
    )


def _savings_candidates(
    db: Session, user_id: int, recorded: set[tuple[str, int, int | None]]
) -> list[GoalNotification]:
    """Notifications for savings goals newly at 100%. A recorded goal
    is skipped without touching the budget data."""
    candidates: list[GoalNotification] = []
    for goal in (
        db.execute(select(SavingsGoal).where(SavingsGoal.user_id == user_id))
        .scalars()
        .all()
    ):
        if ("savings", goal.id, None) in recorded:
            continue
        current = tracked_sum(
            db, user_id, goal.category_name, goal.start_date, goal.end_date
        )
        if progress_ratio(current, goal.target_amount) < REACHED:
            continue
        candidates.append(
            GoalNotification(
                user_id=user_id,
                goal_kind="savings",
                goal_id=goal.id,
                year=None,
                name=goal.name,
                target_amount=goal.target_amount,
            )
        )
        recorded.add(("savings", goal.id, None))
    return candidates


def _yearly_candidates(
    db: Session, user_id: int, recorded: set[tuple[str, int, int | None]]
) -> list[GoalNotification]:
    """Notifications for yearly goals with a newly reached year. The
    year span is computed once for the user; only years without a
    record get a window aggregation."""
    goals = (
        db.execute(select(YearlyGoal).where(YearlyGoal.user_id == user_id))
        .scalars()
        .all()
    )
    if not goals:
        return []
    first, last = year_span(db, user_id)
    candidates: list[GoalNotification] = []
    for goal in goals:
        for year in range(first, last + 1):
            if ("yearly", goal.id, year) in recorded:
                continue
            current = tracked_sum(
                db,
                user_id,
                goal.category_name,
                date(year, 1, 1),
                date(year, 12, 31),
            )
            if progress_ratio(current, goal.target_amount) < REACHED:
                continue
            candidates.append(
                GoalNotification(
                    user_id=user_id,
                    goal_kind="yearly",
                    goal_id=goal.id,
                    year=year,
                    name=goal.name,
                    target_amount=goal.target_amount,
                )
            )
            recorded.add(("yearly", goal.id, year))
    return candidates


def _insert_new_records(
    db: Session, candidates: list[GoalNotification]
) -> list[GoalNotification]:
    """Insert the candidate records, silently skipping ones already recorded.

    Detection is triggered by reads — the bell poll and the goals page
    can run concurrently, both compute the same missing record, and both
    try to insert it. The partial unique indexes on goal_notifications
    (models.notification) pick a winner; INSERT ... ON CONFLICT DO
    NOTHING turns the loser's insert into a no-op instead of an
    IntegrityError, and RETURNING reports only the rows this call
    actually created.
    """
    if not candidates:
        return []
    values = [
        {
            "user_id": row.user_id,
            "goal_kind": row.goal_kind,
            "goal_id": row.goal_id,
            "year": row.year,
            "name": row.name,
            "target_amount": row.target_amount,
        }
        for row in candidates
    ]
    # The app supports SQLite (dev/tests) and PostgreSQL (production) —
    # both spell this statement the same way via their dialect inserts.
    if db.get_bind().dialect.name == "postgresql":
        insert = pg_insert(GoalNotification)
    else:
        insert = sqlite_insert(GoalNotification)
    stmt = insert.values(values).on_conflict_do_nothing().returning(GoalNotification)
    created = list(db.execute(stmt).scalars().all())
    db.commit()
    return created


def detect_goal_notifications(db: Session, user_id: int) -> list[GoalNotification]:
    """Record 'goal reached' notifications for anything newly at 100%.

    Called from the goals endpoints and before every notifications
    read, so the bell catches up wherever the user is. Returns the
    rows created by this call (usually empty). Nothing is written
    when every reached goal already has its record — and without any
    goals, the notifications table is never read at all. A concurrent
    request that already wrote a candidate's record wins silently.
    """
    if not _user_has_goals(db, user_id):
        return []
    recorded = _existing_records(db, user_id)
    created = _savings_candidates(db, user_id, recorded)
    created += _yearly_candidates(db, user_id, recorded)
    if not created:
        return []
    return _insert_new_records(db, created)
