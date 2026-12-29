"""unique budget per user and month

A budget is identified by its (month, year) — one per user. The API
checks this on create/clone/update/import; this constraint is the
database-level backstop against concurrent requests slipping past the
check.

Existing databases may hold duplicate (user_id, year, month) rows from
before this rule. They are never deleted automatically (the copies can
hold different data): the upgrade stops with a message listing every
duplicate group so the operator can merge or delete them, then re-run.

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-29 12:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    duplicates = bind.execute(
        sa.text(
            "SELECT user_id, year, month, COUNT(*) AS n "
            "FROM budgets "
            "GROUP BY user_id, year, month "
            "HAVING COUNT(*) > 1"
        )
    ).fetchall()
    if duplicates:
        details = ", ".join(
            f"user {row.user_id}: {row.month:02d}/{row.year} ({row.n} budgets)"
            for row in duplicates
        )
        raise RuntimeError(
            "Cannot add the unique budget-per-month constraint: duplicate "
            f"budgets exist ({details}). Delete or merge the duplicates, "
            "then run the migration again."
        )

    with op.batch_alter_table("budgets", schema=None) as batch_op:
        batch_op.create_unique_constraint(
            "uq_budgets_user_year_month", ["user_id", "year", "month"]
        )


def downgrade() -> None:
    with op.batch_alter_table("budgets", schema=None) as batch_op:
        batch_op.drop_constraint("uq_budgets_user_year_month", type_="unique")
