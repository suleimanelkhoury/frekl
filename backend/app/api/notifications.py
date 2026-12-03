"""Notifications router — 'goal reached' records for the header bell.

Records are written by the detector (services.notifications) whenever
a goal's computed progress reaches 100%; every read here runs the
detector first, so the bell is fresh on each poll without the user
having to visit the goals page. Detection is free once everything is
recorded — recorded goals are skipped before any aggregation.

There is deliberately no delete endpoint: the rows ARE the dedupe
ledger, marking read is the dismissal (deleting a row would re-arm
detection while the goal still sits at 100%).
"""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.notification import GoalNotification
from app.models.user import User
from app.schemas.notifications import NotificationRead, UnreadCountRead
from app.services.notifications import detect_goal_notifications
from app.services.ownership import get_user_notification

router = APIRouter(prefix="/api/notifications", tags=["notifications"])


def _now() -> datetime:
    return datetime.now(UTC)


@router.get(
    "",
    response_model=list[NotificationRead],
    summary="List the user's goal notifications (newest first)",
)
def list_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[NotificationRead]:
    """Run the reached-detector, then return every notification."""
    detect_goal_notifications(db, current_user.id)
    return (
        db.execute(
            select(GoalNotification)
            .where(GoalNotification.user_id == current_user.id)
            .order_by(GoalNotification.created_at.desc(), GoalNotification.id.desc())
        )
        .scalars()
        .all()
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountRead,
    summary="Count unread notifications (bell badge)",
)
def unread_count(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UnreadCountRead:
    """Run the reached-detector, then count what is unread."""
    detect_goal_notifications(db, current_user.id)
    unread = db.execute(
        select(func.count())
        .select_from(GoalNotification)
        .where(GoalNotification.user_id == current_user.id)
        .where(GoalNotification.read_at.is_(None))
    ).scalar_one()
    return UnreadCountRead(unread=int(unread))


@router.post(
    "/read-all",
    response_model=UnreadCountRead,
    summary="Mark every notification as read",
)
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UnreadCountRead:
    rows = (
        db.execute(
            select(GoalNotification).where(
                GoalNotification.user_id == current_user.id,
                GoalNotification.read_at.is_(None),
            )
        )
        .scalars()
        .all()
    )
    for row in rows:
        row.read_at = _now()
    db.commit()
    return UnreadCountRead(unread=0)


@router.post(
    "/{notification_id}/read",
    response_model=NotificationRead,
    summary="Mark one notification as read",
)
def mark_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> NotificationRead:
    row = get_user_notification(db, notification_id, current_user)
    if row.read_at is None:
        row.read_at = _now()
        db.commit()
        db.refresh(row)
    return row
