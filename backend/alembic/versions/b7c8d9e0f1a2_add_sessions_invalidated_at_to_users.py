"""add sessions_invalidated_at to users

Credential-change stamp for JWTs: the change-password endpoint stores
the current time here, and get_current_user rejects any token whose iat
claim predates it — logging out every other session the moment the
password changes. The requesting session receives a fresh token in the
change-password response.

Revision ID: b7c8d9e0f1a2
Revises: a3b4c5d6e7f8
Create Date: 2026-12-01 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7c8d9e0f1a2'
down_revision: Union[str, None] = 'a3b4c5d6e7f8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Nullable with no server default: NULL means "no credential change
    # yet — all tokens valid", which is exactly the state of every
    # existing user before this migration.
    op.add_column(
        'users',
        sa.Column('sessions_invalidated_at', sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column('users', 'sessions_invalidated_at')
