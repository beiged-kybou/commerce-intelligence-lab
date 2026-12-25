"""Add the views that Power BI needs beside the facts: datasets and days.

Revision ID: 0005
Revises: 0004
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply this change."""
    op.execute("CREATE VIEW reporting.datasets AS SELECT key, title, currency FROM datasets")
    op.execute("CREATE VIEW reporting.dates AS SELECT day, month_start FROM dim_date")


def downgrade() -> None:
    """Undo this change."""
    op.execute("DROP VIEW reporting.dates")
    op.execute("DROP VIEW reporting.datasets")
