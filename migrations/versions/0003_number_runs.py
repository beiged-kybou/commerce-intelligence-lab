"""Number the runs, so that the queue has an exact order.

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply this change."""
    op.add_column("runs", sa.Column("position", sa.BigInteger(), sa.Identity(), nullable=False))


def downgrade() -> None:
    """Undo this change."""
    op.drop_column("runs", "position")
