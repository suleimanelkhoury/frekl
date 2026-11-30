"""drop the redundant budgets.title column

Revision ID: a3b4c5d6e7f8
Revises: f1a2b3c4d5e6
Create Date: 2026-11-30 14:05:00.000000

A budget's name was a second source of truth for what its ``month`` and
``year`` columns already encode (every stored title matched
``<MONTH> <YEAR> BUDGET``). The display name is now derived from
month/year everywhere — localized by the UI ("Dezember 2026" /
"December 2026") — so the column goes away.

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a3b4c5d6e7f8'
down_revision: Union[str, None] = 'f1a2b3c4d5e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table('budgets', schema=None) as batch_op:
        batch_op.drop_column('title')


def downgrade() -> None:
    # The derived names cannot be reconstructed bit-for-bit (they were
    # free text), so the downgrade restores the column with a neutral
    # placeholder — month/year remain the real identity either way.
    with op.batch_alter_table('budgets', schema=None) as batch_op:
        batch_op.add_column(
            sa.Column('title', sa.String(length=100), nullable=False,
                      server_default='Budget')
        )
