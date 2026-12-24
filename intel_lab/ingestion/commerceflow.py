"""Adapter for the order line export of CommerceFlow."""

from pathlib import Path

import pandas as pd

from intel_lab.ingestion.contract import CANONICAL_COLUMNS, first_reason, require_columns

SOURCE_COLUMNS = {
    "customer_external_id": "customer_ref",
    "product_name": "description",
    "discount_amount": "discount",
}
REQUIRED_COLUMNS = {"source", "external_order_id", "ordered_at", "status", "sku", "quantity"}

# CommerceFlow counts these statuses as sales. The lab follows it, so that totals agree.
SALE_STATUSES = ("confirmed", "processing", "shipped", "delivered")


def read(path: Path) -> pd.DataFrame:
    """Read the export and give the columns their common names."""
    table = pd.read_csv(path, dtype={"external_order_id": str, "customer_external_id": str})
    require_columns(table, REQUIRED_COLUMNS | set(SOURCE_COLUMNS))
    table = table.rename(columns=SOURCE_COLUMNS)
    table["ordered_at"] = pd.to_datetime(table["ordered_at"], utc=True, format="ISO8601")
    # Two channels may use the same order number.
    table["order_ref"] = table["source"] + ":" + table["external_order_id"]
    table["country"] = None
    table["is_return"] = False
    table["excluded_because"] = first_reason(
        table, [("order_not_a_sale", ~table["status"].isin(SALE_STATUSES))]
    )
    return table[list(CANONICAL_COLUMNS)]
