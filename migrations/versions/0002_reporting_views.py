"""Add the views that Power BI, Excel and the analyses read.

Revision ID: 0002
Revises: 0001
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

# One row per dataset and calendar day, including days without sales.
DAILY_SALES = """
CREATE VIEW reporting.daily_sales AS
SELECT d.key AS dataset_key,
       c.day,
       c.week_start,
       c.month_start,
       c.weekday,
       COUNT(DISTINCT f.order_ref) FILTER (WHERE NOT f.is_return) AS orders,
       COALESCE(SUM(f.quantity) FILTER (WHERE NOT f.is_return), 0) AS units,
       COALESCE(SUM(f.net_amount) FILTER (WHERE NOT f.is_return), 0) AS gross_sales,
       COALESCE(-SUM(f.net_amount) FILTER (WHERE f.is_return), 0) AS returns,
       COALESCE(SUM(f.net_amount), 0) AS net_sales
FROM datasets d
JOIN dim_date c ON c.day BETWEEN d.first_order_date AND d.last_order_date
LEFT JOIN fact_order_lines f ON f.dataset_key = d.key AND f.order_date = c.day
GROUP BY d.key, c.day
"""

# One row per accepted order line, with names instead of keys. Customers stay anonymous.
ORDER_LINES = """
CREATE VIEW reporting.order_lines AS
SELECT f.dataset_key, f.order_ref, f.order_date, c.month_start, f.customer_key, f.country,
       p.sku, p.description AS product, f.quantity, f.net_amount, f.is_return,
       u.first_order_date
FROM fact_order_lines f
JOIN dim_date c ON c.day = f.order_date
JOIN dim_product p ON p.product_key = f.product_key
LEFT JOIN dim_customer u ON u.customer_key = f.customer_key
"""


def upgrade() -> None:
    """Apply this change."""
    op.execute("CREATE SCHEMA reporting")
    op.execute(DAILY_SALES)
    op.execute(ORDER_LINES)


def downgrade() -> None:
    """Undo this change."""
    op.execute("DROP SCHEMA reporting CASCADE")
