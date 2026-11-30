"""Service helper — bump a budget's "last edited" (updated_at) timestamp.

A budget is edited through its children (categories, expense items, income
rows) at least as often as through the budget row itself, so every mutating
endpoint calls one of these helpers before committing. The budget row's
`onupdate` covers direct budget edits (rename, month, year) automatically.
"""

from collections.abc import Iterable

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from app.models.budget import Budget


def touch_budget(budget: Budget) -> None:
    """Mark the given budget as edited now.

    Assigning the SQL `now()` expression (instead of a Python datetime)
    keeps the stamp on the database clock — consistent with the
    server_default values used for created_at/updated_at.
    """
    budget.updated_at = func.now()


def touch_budget_by_id(db: Session, budget_id: int) -> None:
    """Mark the budget with the given ID as edited now.

    One UPDATE by primary key — no SELECT. Loading the Budget row here
    would be anything but cheap: its relationships are `lazy="selectin"`,
    so fetching the budget just to stamp it eager-loaded its whole
    subtree (incomes, categories, items) into memory on every child
    mutation. A single UPDATE ... WHERE id = ? does the same job (same
    database-clock stamp, same transaction as the mutation itself) and
    silently does nothing when the budget is already gone (a concurrent
    delete), so it can never mask the actual mutation's result.
    """
    db.execute(
        update(Budget)
        .where(Budget.id == budget_id)
        .values(updated_at=func.now())
        .execution_options(synchronize_session=False)
    )


def touch_budgets_by_ids(db: Session, budget_ids: Iterable[int]) -> None:
    """Mark several budgets as edited now — one UPDATE ... WHERE id IN (...).

    Used by bulk mutations that touch many budgets at once (the label
    rename stamps every budget containing a renamed row). An empty id
    set is a no-op, matching the per-id helper's "budget gone" behavior.
    """
    ids = list(budget_ids)
    if not ids:
        return
    db.execute(
        update(Budget)
        .where(Budget.id.in_(ids))
        .values(updated_at=func.now())
        .execution_options(synchronize_session=False)
    )
