"""Backup service — export and restore a user's budgets as JSON.

The backup is a portable JSON document (see app/schemas/backup.py):
every budget with its incomes, categories, and expense items. It is
deliberately independent of the storage backend, so it can be kept as
a personal archive or moved between frekl instances.

Restore has two modes:
- "merge" (default): only budgets whose (year, month) does not exist
  yet are created; existing months are left untouched and counted as
  skipped.
- "replace": ALL of the user's budgets are deleted first, then
  everything from the backup is imported. The mode must be requested
  explicitly; the endpoint's docstring carries the warning.
"""

from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, noload

from app.core.exceptions import BadRequestError
from app.models.budget import Budget
from app.models.user import User
from app.schemas.backup import (
    BackupBudget,
    BackupData,
    RestoreRequest,
    RestoreResponse,
)
from app.services.budget_content import (
    BudgetContent,
    CategoryDraft,
    IncomeDraft,
    ItemDraft,
    add_budget_content,
    create_budget,
)
from app.services.chronology import chronological_budgets, display_ordered_categories

BACKUP_FORMAT = "frekl-backup"
# v2: budgets carry month/year only (the redundant stored title is gone).
# v1 documents additionally carry a per-budget "title" — still restorable
# (the field is ignored, it only ever duplicated the month and year).
BACKUP_VERSION = 2
RESTORABLE_VERSIONS = (1, 2)


def export_user_backup(user: User) -> BackupData:
    """Collect all of the user's budgets into a backup document."""
    budgets = chronological_budgets(user.budgets)
    return BackupData(
        format=BACKUP_FORMAT,
        version=BACKUP_VERSION,
        exported_at=datetime.now(UTC),
        email=user.email,
        budgets=[
            BackupBudget(
                month=budget.month,
                year=budget.year,
                incomes=[
                    {
                        "label": income.label,
                        "projected_amount": income.projected_amount,
                        "actual_amount": income.actual_amount,
                    }
                    for income in budget.incomes
                ],
                categories=[
                    {
                        "name": category.name,
                        "sort_order": category.sort_order,
                        "items": [
                            {
                                "label": item.label,
                                "projected_cost": item.projected_cost,
                                "actual_cost": item.actual_cost,
                            }
                            for item in category.items
                        ],
                    }
                    for category in display_ordered_categories(budget)
                ],
            )
            for budget in budgets
        ],
    )


def _budget_content_from_backup(backup_budget: BackupBudget) -> BudgetContent:
    """Translate one backup entry into a persistable content draft."""
    return BudgetContent(
        incomes=[
            IncomeDraft(
                label=income.label,
                projected_amount=income.projected_amount,
                actual_amount=income.actual_amount,
            )
            for income in backup_budget.incomes
        ],
        categories=[
            CategoryDraft(
                name=category.name,
                sort_order=category.sort_order,
                items=[
                    ItemDraft(
                        label=item.label,
                        projected_cost=item.projected_cost,
                        actual_cost=item.actual_cost,
                    )
                    for item in category.items
                ],
            )
            for category in backup_budget.categories
        ],
    )


def _create_budget_from_backup(
    user: User, backup_budget: BackupBudget, db: Session
) -> Budget:
    """Insert one budget with all nested data from a backup entry."""
    budget = create_budget(
        db,
        user_id=user.id,
        month=backup_budget.month,
        year=backup_budget.year,
    )
    add_budget_content(db, budget, _budget_content_from_backup(backup_budget))
    return budget


def restore_user_backup(
    user: User, request: RestoreRequest, db: Session
) -> RestoreResponse:
    """Restore budgets from a backup document into the user's account."""
    data = request.data
    if data.version not in RESTORABLE_VERSIONS:
        raise BadRequestError(
            detail_en=(
                f"Unsupported backup version {data.version} "
                f"(this instance supports versions "
                f"{', '.join(str(v) for v in RESTORABLE_VERSIONS)})."
            ),
            detail_de=(
                f"Nicht unterstützte Backup-Version {data.version} "
                f"(diese Instanz unterstützt die Versionen "
                f"{', '.join(str(v) for v in RESTORABLE_VERSIONS)})."
            ),
        )

    if request.mode == "replace":
        # Delete everything first (ORM cascade removes the nested
        # incomes, categories, and items).
        for budget in list(user.budgets):
            db.delete(budget)
        db.flush()

    # Months already present (after a possible replace) are skipped in
    # merge mode — the local copy wins, the backup fills the gaps.
    # Scalar columns only (noload) — this check just reads year/month;
    # the eager-load cascade would pull the user's whole history here.
    existing = {
        (b.year, b.month)
        for b in db.scalars(
            select(Budget)
            .where(Budget.user_id == user.id)
            .options(noload(Budget.incomes), noload(Budget.categories))
        )
    }

    created = 0
    skipped = 0
    for backup_budget in data.budgets:
        if (backup_budget.year, backup_budget.month) in existing:
            skipped += 1
            continue
        _create_budget_from_backup(user, backup_budget, db)
        existing.add((backup_budget.year, backup_budget.month))
        created += 1

    db.commit()
    return RestoreResponse(created=created, skipped=skipped)
