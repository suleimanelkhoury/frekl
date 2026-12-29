"""Budget cloning — copy a month's plan into a new month.

Powers the "recurring expense templates" feature: the source budget's
categories, items, and income are copied so the user doesn't have to
re-enter recurring expenses each month. Projected (SOLL) values always
travel; actual (IST) values are zeroed unless ``copy_actuals`` is set.

Persisted via the shared budget-content writer (see budget_content).
"""

from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.budget import Budget
from app.services.budget_content import (
    BudgetContent,
    CategoryDraft,
    IncomeDraft,
    ItemDraft,
    add_budget_content,
    assert_month_available,
    create_budget,
)


def _content_from_source(source: Budget, *, copy_actuals: bool) -> BudgetContent:
    """Draft the clone's content from the source budget's data.

    When ``copy_actuals`` is False the new budget's actual columns are
    zeroed so the user can fill them in for the new month.
    """
    return BudgetContent(
        incomes=[
            IncomeDraft(
                label=income.label,
                projected_amount=income.projected_amount,
                actual_amount=income.actual_amount if copy_actuals else Decimal("0"),
            )
            for income in source.incomes
        ],
        categories=[
            CategoryDraft(
                name=category.name,
                sort_order=category.sort_order,
                items=[
                    ItemDraft(
                        label=item.label,
                        projected_cost=item.projected_cost,
                        actual_cost=item.actual_cost if copy_actuals else Decimal("0"),
                    )
                    for item in category.items
                ],
            )
            for category in source.categories
        ],
    )


def clone_budget(
    source: Budget,
    *,
    month: int,
    year: int,
    copy_actuals: bool,
    db: Session,
) -> Budget:
    """Create a new budget that mirrors `source`'s categories, items, and income.

    The actual (IST) columns are zeroed unless ``copy_actuals`` — the
    default for recurring templates — so the new month starts unspent.
    The clone is identified by the given month/year (its display name
    derives from them, like every budget's). Cloning into a month that
    already has a budget raises ConflictError (409).
    """
    assert_month_available(db, user_id=source.user_id, month=month, year=year)
    budget = create_budget(db, user_id=source.user_id, month=month, year=year)
    add_budget_content(
        db, budget, _content_from_source(source, copy_actuals=copy_actuals)
    )
    db.commit()
    db.refresh(budget)
    return budget
