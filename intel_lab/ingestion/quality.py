"""Summarises what an import kept, what it left out and what is missing."""

import pandas as pd
from pydantic import BaseModel


class Exclusion(BaseModel):
    """Lines left out for one reason, and the money on them."""

    reason: str
    lines: int
    amount: float


class QualityReport(BaseModel):
    """Counts that let anyone reconcile the warehouse with the source file."""

    source_lines: int
    accepted_lines: int
    return_lines: int
    exclusions: list[Exclusion]
    # Shares of accepted lines and of their net sales that name no customer.
    lines_without_customer: float
    sales_without_customer: float
    lines_without_description: float


def line_amounts(table: pd.DataFrame) -> pd.Series:
    """Return the money on each line, after discount."""
    return table["quantity"] * table["unit_price"] - table["discount"]


def assess(table: pd.DataFrame) -> QualityReport:
    """Build the quality report of a table in the common shape."""
    amounts = line_amounts(table)
    accepted = table["excluded_because"].isna()
    anonymous = table["customer_ref"].isna()
    excluded = amounts[~accepted].groupby(table["excluded_because"]).agg(["size", "sum"])
    return QualityReport(
        source_lines=len(table),
        accepted_lines=int(accepted.sum()),
        return_lines=int((accepted & table["is_return"]).sum()),
        exclusions=[
            Exclusion(reason=str(reason), lines=int(row["size"]), amount=round(row["sum"], 2))
            for reason, row in excluded.sort_values("size", ascending=False).iterrows()
        ],
        lines_without_customer=float(anonymous[accepted].mean()),
        sales_without_customer=float(amounts[accepted & anonymous].sum() / amounts[accepted].sum()),
        lines_without_description=float(table.loc[accepted, "description"].isna().mean()),
    )
