"""unique goal notification per goal and year

One 'goal reached' record per (user, goal) — and per reached year for
yearly goals. Detection is triggered by reads (the bell poll and the
goals page can run at the same time) and used to be check-then-insert,
so two concurrent requests could both record the same reaching.

`year` is NULL for savings goals, and NULLs are distinct in a plain
unique constraint, so two partial unique indexes cover the two kinds:
savings keyed on (user_id, goal_kind, goal_id) WHERE year IS NULL,
yearly keyed on (user_id, goal_kind, goal_id, year) WHERE year IS NOT
NULL. The detector now inserts with ON CONFLICT DO NOTHING, making a
losing concurrent insert a silent no-op.

Rows that are duplicates according to those keys can only be repeated
copies of the same 'goal reached' event (the detector is their only
writer), so the upgrade keeps the earliest row of each group (lowest
id) and deletes the redundant copies before creating the indexes.

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-12-29 13:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM goal_notifications "
            "WHERE id NOT IN ("
            "SELECT MIN(id) FROM goal_notifications "
            "GROUP BY user_id, goal_kind, goal_id, year)"
        )
    )
    op.create_index(
        "uq_goal_notifications_savings",
        "goal_notifications",
        ["user_id", "goal_kind", "goal_id"],
        unique=True,
        sqlite_where=sa.text("year IS NULL"),
        postgresql_where=sa.text("year IS NULL"),
    )
    op.create_index(
        "uq_goal_notifications_yearly",
        "goal_notifications",
        ["user_id", "goal_kind", "goal_id", "year"],
        unique=True,
        sqlite_where=sa.text("year IS NOT NULL"),
        postgresql_where=sa.text("year IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_goal_notifications_yearly", table_name="goal_notifications")
    op.drop_index("uq_goal_notifications_savings", table_name="goal_notifications")
