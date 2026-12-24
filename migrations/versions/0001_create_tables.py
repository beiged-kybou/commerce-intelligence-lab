"""Create tables.

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Apply this change."""
    op.create_table(
        "datasets",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("source_uri", sa.String(), nullable=False),
        sa.Column("license", sa.String(), nullable=False),
        sa.Column("currency", sa.String(), nullable=False),
        sa.Column("timezone", sa.String(), nullable=False),
        sa.Column("file_name", sa.String(), nullable=False),
        sa.Column("file_sha256", sa.String(), nullable=False),
        sa.Column("first_order_date", sa.Date(), nullable=False),
        sa.Column("last_order_date", sa.Date(), nullable=False),
        sa.Column("quality", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("imported_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_datasets")),
    )
    op.create_table(
        "dim_date",
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("week_start", sa.Date(), nullable=False),
        sa.Column("month_start", sa.Date(), nullable=False),
        sa.Column("quarter", sa.Integer(), nullable=False),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("weekday", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("day", name=op.f("pk_dim_date")),
    )
    op.create_table(
        "fact_order_lines",
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("order_ref", sa.String(), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("customer_key", sa.BigInteger(), nullable=True),
        sa.Column("product_key", sa.BigInteger(), nullable=False),
        sa.Column("country", sa.String(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("net_amount", sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column("is_return", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("dataset_key", "line_number", name=op.f("pk_fact_order_lines")),
    )
    op.create_index(
        op.f("ix_fact_order_lines_dataset_key_order_date"),
        "fact_order_lines",
        ["dataset_key", "order_date"],
        unique=False,
    )
    op.create_table(
        "runs",
        sa.Column("id", sa.String(length=40), nullable=False),
        sa.Column("kind", sa.String(), nullable=False),
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("params", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("data_sha256", sa.String(), nullable=True),
        sa.Column("result", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("error", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_runs")),
    )
    op.create_index(op.f("ix_runs_dataset_key"), "runs", ["dataset_key"], unique=False)
    op.create_index(op.f("ix_runs_status"), "runs", ["status"], unique=False)
    op.create_table(
        "staging_order_lines",
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("line_number", sa.Integer(), nullable=False),
        sa.Column("order_ref", sa.String(), nullable=False),
        sa.Column("ordered_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("customer_ref", sa.String(), nullable=True),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=True),
        sa.Column("country", sa.String(), nullable=True),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("unit_price", sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column("discount", sa.Numeric(precision=16, scale=4), nullable=False),
        sa.Column("is_return", sa.Boolean(), nullable=False),
        sa.Column("excluded_because", sa.String(), nullable=True),
        sa.PrimaryKeyConstraint("dataset_key", "line_number", name=op.f("pk_staging_order_lines")),
    )
    op.create_table(
        "dim_customer",
        sa.Column("customer_key", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("customer_ref", sa.String(), nullable=False),
        sa.Column("country", sa.String(), nullable=True),
        sa.Column("first_order_date", sa.Date(), nullable=True),
        sa.ForeignKeyConstraint(
            ["dataset_key"], ["datasets.key"], name=op.f("fk_dim_customer_dataset_key")
        ),
        sa.PrimaryKeyConstraint("customer_key", name=op.f("pk_dim_customer")),
        sa.UniqueConstraint(
            "dataset_key", "customer_ref", name=op.f("uq_dim_customer_dataset_key_customer_ref")
        ),
    )
    op.create_table(
        "dim_product",
        sa.Column("product_key", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("dataset_key", sa.String(), nullable=False),
        sa.Column("sku", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.ForeignKeyConstraint(
            ["dataset_key"], ["datasets.key"], name=op.f("fk_dim_product_dataset_key")
        ),
        sa.PrimaryKeyConstraint("product_key", name=op.f("pk_dim_product")),
        sa.UniqueConstraint("dataset_key", "sku", name=op.f("uq_dim_product_dataset_key_sku")),
    )


def downgrade() -> None:
    """Undo this change."""
    op.drop_table("dim_product")
    op.drop_table("dim_customer")
    op.drop_table("staging_order_lines")
    op.drop_index(op.f("ix_runs_status"), table_name="runs")
    op.drop_index(op.f("ix_runs_dataset_key"), table_name="runs")
    op.drop_table("runs")
    op.drop_index(op.f("ix_fact_order_lines_dataset_key_order_date"), table_name="fact_order_lines")
    op.drop_table("fact_order_lines")
    op.drop_table("dim_date")
    op.drop_table("datasets")
