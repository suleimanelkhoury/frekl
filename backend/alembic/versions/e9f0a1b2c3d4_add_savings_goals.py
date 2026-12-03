"""add savings goals

Per-user savings goals: a named pot with a positive target, a
start–end window (month granularity — budgets are months), and the
category whose booked actual amounts fill it. Progress is never
stored: it is the sum of actual amounts in categories of the goal's
name (case-insensitive, across all the user's budgets) inside the
window, recomputed on read.

Revision ID: e9f0a1b2c3d4
Revises: b7c8d9e0f1a2
Create Date: 2026-12-03 11:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e9f0a1b2c3d4'
down_revision: Union[str, None] = 'b7c8d9e0f1a2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'savings_goals',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'user_id',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('target_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('start_date', sa.Date(), nullable=False),
        sa.Column('end_date', sa.Date(), nullable=False),
        sa.Column('category_name', sa.String(length=100), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index('ix_savings_goals_id', 'savings_goals', ['id'])
    op.create_index('ix_savings_goals_user_id', 'savings_goals', ['user_id'])


def downgrade() -> None:
    op.drop_table('savings_goals')
