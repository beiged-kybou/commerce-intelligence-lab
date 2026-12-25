"""Add deliveries and leads, and call countries and states alike "region".

Revision ID: 0004
Revises: 0003
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

TABLES_WITH_REGION = ("staging_order_lines", "dim_customer", "fact_order_lines")
AMOUNT = sa.Numeric(precision=16, scale=4)
MOMENT = sa.DateTime(timezone=True)

# One row per delivered order. Days follow the shop's own clock.
# Late: arrived after the promised day. Days late is negative for early parcels.
DELIVERIES = """
CREATE VIEW reporting.deliveries AS
SELECT f.dataset_key, f.order_ref, f.region, f.promised_on,
       date_trunc('month', f.ordered_at AT TIME ZONE d.timezone)::date AS month_start,
       EXTRACT(epoch FROM f.shipped_at - f.ordered_at) / 86400 AS handover_days,
       EXTRACT(epoch FROM f.delivered_at - f.shipped_at) / 86400 AS transport_days,
       EXTRACT(epoch FROM f.delivered_at - f.ordered_at) / 86400 AS delivery_days,
       f.promised_on - (f.ordered_at AT TIME ZONE d.timezone)::date AS promised_days,
       (f.delivered_at AT TIME ZONE d.timezone)::date - f.promised_on AS days_late,
       (f.delivered_at AT TIME ZONE d.timezone)::date > f.promised_on AS is_late,
       f.goods_amount, f.freight_amount, f.review_score
FROM fact_deliveries f
JOIN datasets d ON d.key = f.dataset_key
WHERE f.delivered_at IS NOT NULL
"""

# One row per lead. Won: the business agreed to sell. Active: it sold something afterwards.
LEADS = """
CREATE VIEW reporting.leads AS
SELECT f.dataset_key, f.lead_ref, f.source, f.contacted_on,
       date_trunc('month', f.contacted_on)::date AS month_start,
       f.won_at IS NOT NULL AS is_won,
       f.first_sale_at IS NOT NULL AS is_active,
       (f.won_at AT TIME ZONE d.timezone)::date - f.contacted_on AS days_to_win,
       f.sales_amount
FROM fact_leads f
JOIN datasets d ON d.key = f.dataset_key
"""


# Earlier sales reports keep working under the new name.
RENAME_IN_REPORTS = """
UPDATE runs
SET result = (result - '{old}') || jsonb_build_object('{new}', result -> '{old}')
WHERE kind = 'sales' AND result ? '{old}'
"""


def upgrade() -> None:
    """Apply this change. The view of order lines is renamed along with its column."""
    for table in TABLES_WITH_REGION:
        op.alter_column(table, "country", new_column_name="region")
    op.execute("ALTER VIEW reporting.order_lines RENAME COLUMN country TO region")
    op.execute(RENAME_IN_REPORTS.format(old="countries", new="regions"))
    op.create_table(
        "fact_deliveries",
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("order_ref", sa.String(), nullable=False),
        sa.Column("region", sa.String(), nullable=True),
        sa.Column("ordered_at", MOMENT, nullable=False),
        sa.Column("shipped_at", MOMENT, nullable=True),
        sa.Column("delivered_at", MOMENT, nullable=True),
        sa.Column("promised_on", sa.Date(), nullable=False),
        sa.Column("goods_amount", AMOUNT, nullable=False),
        sa.Column("freight_amount", AMOUNT, nullable=False),
        sa.Column("review_score", sa.Integer(), nullable=True),
        sa.PrimaryKeyConstraint("dataset_key", "order_ref", name=op.f("pk_fact_deliveries")),
    )
    op.create_table(
        "fact_leads",
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("lead_ref", sa.String(), nullable=False),
        sa.Column("source", sa.String(), nullable=False),
        sa.Column("contacted_on", sa.Date(), nullable=False),
        sa.Column("won_at", MOMENT, nullable=True),
        sa.Column("first_sale_at", MOMENT, nullable=True),
        sa.Column("sales_amount", AMOUNT, nullable=False),
        sa.PrimaryKeyConstraint("dataset_key", "lead_ref", name=op.f("pk_fact_leads")),
    )
    op.execute(DELIVERIES)
    op.execute(LEADS)


def downgrade() -> None:
    """Undo this change."""
    op.execute("DROP VIEW reporting.leads")
    op.execute("DROP VIEW reporting.deliveries")
    op.drop_table("fact_leads")
    op.drop_table("fact_deliveries")
    op.execute("ALTER VIEW reporting.order_lines RENAME COLUMN region TO country")
    op.execute(RENAME_IN_REPORTS.format(old="regions", new="countries"))
    for table in TABLES_WITH_REGION:
        op.alter_column(table, "region", new_column_name="country")
