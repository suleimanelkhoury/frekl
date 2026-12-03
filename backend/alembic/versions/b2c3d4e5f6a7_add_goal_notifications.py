"""add goal notifications

A 'goal reached' record for the header bell. Rows are written by the
goals read endpoints the first time a goal's computed progress reaches
100% (per year for yearly goals); name and target are snapshotted so
the notification survives renames and deletions.

Revision ID: b2c3d4e5f6a7
Revises: a9b8c7d6e5f4
Create Date: 2026-12-03 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, None] = 'a9b8c7d6e5f4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'goal_notifications',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column(
            'user_id',
            sa.Integer(),
            sa.ForeignKey('users.id', ondelete='CASCADE'),
            nullable=False,
        ),
        sa.Column('goal_kind', sa.String(length=10), nullable=False),
        sa.Column('goal_id', sa.Integer(), nullable=False),
        sa.Column('year', sa.Integer(), nullable=True),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('target_amount', sa.Numeric(12, 2), nullable=False),
        sa.Column(
            'created_at',
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column('read_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        'ix_goal_notifications_id', 'goal_notifications', ['id']
    )
    op.create_index(
        'ix_goal_notifications_user_id', 'goal_notifications', ['user_id']
    )
    op.create_index(
        'ix_goal_notifications_goal_id', 'goal_notifications', ['goal_id']
    )


def downgrade() -> None:
    op.drop_table('goal_notifications')
