"""Budget content drafts — one writer for every "create a filled budget" path.

Four features build a budget together with its children: cloning,
smart prefill, backup restore, and Excel import. All four used to hand-roll
the same ``Budget → flush → Income loop → Category+flush loop → ExpenseItem
loop`` sequence (with subtly different flush/commit timings). They now all
produce a :class:`BudgetContent` draft and let :func:`add_budget_content`
persist it — one place that owns the flush ordering and the model wiring:

- the budget row is flushed first so children can reference ``budget.id``;
- each category is flushed so its items can reference ``category.id``;
- items are attached to their category's ``items`` collection as well, so
  code that reads the draft back from the ORM (e.g. the Excel import's
  duplicate fingerprint) sees them without a re-query.

Money amounts are Decimals (or decimal strings — the models coerce).
Actual amounts default to zero: a fresh month starts with empty IST
columns unless the source explicitly carries them (clone with
``copy_actuals``, backup restore, Excel import).
"""

from dataclasses import dataclass, field
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError
from app.models.budget import Budget
from app.models.category import Category
from app.models.expense_item import ExpenseItem
from app.models.income import Income
from app.services.budget_naming import display_name


@dataclass
class IncomeDraft:
    """One income row of the new budget."""

    label: str
    projected_amount: Decimal | str = Decimal("0")
    actual_amount: Decimal | str = Decimal("0")


@dataclass
class ItemDraft:
    """One expense row of the new budget."""

    label: str
    projected_cost: Decimal | str = Decimal("0")
    actual_cost: Decimal | str = Decimal("0")


@dataclass
class CategoryDraft:
    """One category with its expense rows (order as given)."""

    name: str
    sort_order: int
    items: list[ItemDraft] = field(default_factory=list)


@dataclass
class BudgetContent:
    """The full child content of a budget, ready to be persisted."""

    incomes: list[IncomeDraft] = field(default_factory=list)
    categories: list[CategoryDraft] = field(default_factory=list)


def assert_month_available(
    db: Session,
    *,
    user_id: int,
    month: int,
    year: int,
    exclude_budget_id: int | None = None,
) -> None:
    """Raise ConflictError (409) if the user already has a budget for (month, year).

    Budgets are identified by their ``(month, year)`` (one per user and
    month). Every creation path — blank create, prefill, clone, Excel
    import — calls this before inserting; the database's unique
    constraint on ``(user_id, year, month)`` is the final backstop.
    ``exclude_budget_id`` lets an update keep its own month/year.
    """
    stmt = select(Budget.id).where(
        Budget.user_id == user_id,
        Budget.year == year,
        Budget.month == month,
    )
    if exclude_budget_id is not None:
        stmt = stmt.where(Budget.id != exclude_budget_id)
    existing_id = db.execute(stmt.limit(1)).scalar_one_or_none()
    if existing_id is not None:
        raise ConflictError(
            detail_en=(
                f"A budget for {display_name(month, year, 'en')} already exists."
            ),
            detail_de=(
                f"Ein Budget für {display_name(month, year, 'de')} "
                "existiert bereits."
            ),
        )


def create_budget(db: Session, *, user_id: int, month: int, year: int) -> Budget:
    """Insert a budget row and flush so children can reference its id."""
    budget = Budget(user_id=user_id, month=month, year=year)
    db.add(budget)
    db.flush()  # populate budget.id
    return budget


def add_budget_content(db: Session, budget: Budget, content: BudgetContent) -> None:
    """Attach a budget's incomes, categories, and items (no commit).

    Children are linked through the relationships (``budget.incomes``,
    ``budget.categories``, ``category.items``) instead of by raw foreign
    keys, so SQLAlchemy's unit of work orders the INSERTs itself and can
    batch each table into one statement. No intermediate flushes: the
    caller commits when ready — restore batches many budgets into one
    commit, while clone/prefill/import commit a single budget right away.
    """
    for income in content.incomes:
        budget.incomes.append(
            Income(
                label=income.label,
                projected_amount=Decimal(income.projected_amount),
                actual_amount=Decimal(income.actual_amount),
            )
        )

    for category in content.categories:
        new_category = Category(
            name=category.name,
            sort_order=category.sort_order,
        )
        budget.categories.append(new_category)

        for item in category.items:
            new_category.items.append(
                ExpenseItem(
                    label=item.label,
                    projected_cost=Decimal(item.projected_cost),
                    actual_cost=Decimal(item.actual_cost),
                )
            )
