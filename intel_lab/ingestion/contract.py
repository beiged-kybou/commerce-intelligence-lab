"""The common shape that every source is turned into."""

import pandas as pd

from intel_lab.core.errors import DomainError

# One row per order line. ``excluded_because`` is empty for rows that count.
CANONICAL_COLUMNS = (
    "order_ref",
    "ordered_at",
    "customer_ref",
    "sku",
    "description",
    "country",
    "quantity",
    "unit_price",
    "discount",
    "is_return",
    "excluded_because",
)


def require_columns(table: pd.DataFrame, expected: set[str]) -> None:
    """Stop with a clear message when the source lacks a column."""
    if missing := sorted(expected - set(table.columns)):
        raise DomainError("columns_missing", f"The file has no column: {', '.join(missing)}.")


def first_reason(table: pd.DataFrame, rules: list[tuple[str, pd.Series]]) -> pd.Series:
    """Give each row the first rule that rejects it, or nothing if all accept it."""
    reasons = pd.Series(None, index=table.index, dtype="object")
    for reason, rejects in reversed(rules):
        reasons[rejects] = reason
    return reasons
