"""add label_translations table for row-label display translations

Revision ID: f1a2b3c4d5e6
Revises: e8f9a0b1c2d3
Create Date: 2026-11-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, None] = 'e8f9a0b1c2d3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('label_translations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('label', sa.String(length=100), nullable=False),
        sa.Column('translation', sa.String(length=100), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'label', name='uq_label_translations_user_label')
    )
    with op.batch_alter_table('label_translations', schema=None) as batch_op:
        batch_op.create_index(batch_op.f('ix_label_translations_user_id'), ['user_id'], unique=False)


def downgrade() -> None:
    with op.batch_alter_table('label_translations', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_label_translations_user_id'))

    op.drop_table('label_translations')
