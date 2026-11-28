"""Chronological ordering of a user's budgets.

Every cross-budget view iterates budgets oldest → newest (or the
reverse). The sort key must include the ``id`` tie-break: two budgets
can share a (year, month) — without the id the order is
nondeterministic and "first-seen"/"most recent" display spellings
would flicker between requests.
"""

from app.models.budget import Budget
from app.models.category import Category


def chronological_budgets(
    budgets: list[Budget], *, reverse: bool = False
) -> list[Budget]:
    """Return `budgets` sorted by (year, month, id), oldest first.

    With ``reverse=True`` the newest budget comes first.
    """
    return sorted(budgets, key=lambda b: (b.year, b.month, b.id), reverse=reverse)


def display_ordered_categories(budget: Budget) -> list[Category]:
    """Return a budget's categories in deterministic display order.

    Sorted by ``sort_order`` (then id) — the order the UI and every
    export/backup present. ``None``/unloaded collections are tolerated
    (treated as empty) so callers can pass freshly built budgets.
    """
    return sorted(budget.categories or [], key=lambda c: (c.sort_order, c.id))
