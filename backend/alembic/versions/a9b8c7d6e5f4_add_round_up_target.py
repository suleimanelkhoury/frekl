"""add round-up target setting to users

The calculator's round-up lands on the "MSCI World" row in the
investments category by default. These columns let the user point the
round-up at another category/row (name-based, matched case-insensitively
against the active budget like goal tracking). NULL = the built-in
default.

Revision ID: a9b8c7d6e5f4
Revises: f0a1b2c3d4e5
Create Date: 2026-12-03 13:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a9b8c7d6e5f4'
down_revision: Union[str, None] = 'f0a1b2c3d4e5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'users',
        sa.Column('round_up_category', sa.String(length=100), nullable=True),
    )
    op.add_column(
        'users',
        sa.Column('round_up_row_label', sa.String(length=100), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('users', 'round_up_row_label')
    op.drop_column('users', 'round_up_category')
