"""Adapter for the UCI Online Retail II workbook."""

import io
import zipfile
from pathlib import Path

import pandas as pd

from intel_lab.ingestion.contract import CANONICAL_COLUMNS, first_reason, require_columns

SHEETS = ["Year 2009-2010", "Year 2010-2011"]
SOURCE_COLUMNS = {
    "Invoice": "order_ref",
    "InvoiceDate": "ordered_at",
    "Customer ID": "customer_ref",
    "StockCode": "sku",
    "Description": "description",
    "Country": "country",
    "Quantity": "quantity",
    "Price": "unit_price",
}
TEXT_COLUMNS = {"Invoice": str, "StockCode": str, "Description": str, "Country": str}
CANCELLATION_PREFIX = "C"

# Codes for postage, fees, vouchers, samples and corrections instead of goods.
NOT_PRODUCTS = r"POST|DOT|M|C2|C3|D|S|B|BANK CHARGES|ADJUST2?|AMAZONFEE|CRUK|TEST\d+|GIFT_\d+_\d+"


def _open_workbook(path: Path) -> io.BytesIO:
    """Return the workbook stored inside the downloaded archive."""
    with zipfile.ZipFile(path) as archive:
        return io.BytesIO(archive.read(archive.namelist()[0]))


def read(path: Path) -> pd.DataFrame:
    """Read both yearly sheets and give the columns their common names."""
    sheets = pd.read_excel(
        _open_workbook(path), sheet_name=SHEETS, engine="calamine", dtype=TEXT_COLUMNS
    )
    table = pd.concat([data.assign(sheet=name) for name, data in sheets.items()], ignore_index=True)
    require_columns(table, set(SOURCE_COLUMNS))
    return standardise(table.rename(columns=SOURCE_COLUMNS))


def _exclusions(table: pd.DataFrame) -> pd.Series:
    """Decide which lines do not count, and why. Earlier rules win."""
    facts = table.drop(columns="sheet")
    earlier = table["sheet"] == SHEETS[0]
    covered_until = table.loc[earlier, "ordered_at"].max()
    return first_reason(
        table,
        [
            # The second sheet repeats the first nine days of December 2010.
            ("repeated_between_sheets", ~earlier & (table["ordered_at"] <= covered_until)),
            ("duplicate_line", facts.duplicated()),
            ("not_a_product", table["sku"].str.fullmatch(NOT_PRODUCTS)),
            ("stock_correction", (table["quantity"] < 0) & ~table["is_return"]),
            ("no_price", table["unit_price"] <= 0),
            ("invalid_return", (table["quantity"] > 0) & table["is_return"]),
        ],
    )


def standardise(table: pd.DataFrame) -> pd.DataFrame:
    """Clean the values and mark returns and lines that do not count."""
    table["sku"] = table["sku"].str.strip().str.upper()
    table["description"] = table["description"].str.strip()
    # Ids arrive as decimals (17850.0) because some are missing.
    table["customer_ref"] = table["customer_ref"].astype("Int64").astype("string")
    table["discount"] = 0.0
    table["is_return"] = table["order_ref"].str.startswith(CANCELLATION_PREFIX)
    table["excluded_because"] = _exclusions(table)
    return table[list(CANONICAL_COLUMNS)]
