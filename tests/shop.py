"""An invented shop whose figures are easy to work out by hand."""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SHOP_KEY = "commerceflow_demo"
FIRST_DAY = date(2026, 1, 1)
DAYS = 180  # January to 29 June, so the last month is incomplete
CUSTOMERS = 60


def _order(number: int, day: date, **changes: object) -> dict[str, object]:
    """Describe one order line: two units at 50 taka, 10 off, so 90 in all."""
    return {
        "source": "website",
        "external_order_id": f"W-{number}",
        "ordered_at": f"{day}T12:00:00+06:00",
        "customer_external_id": f"C-{number % CUSTOMERS}",
        "currency": "BDT",
        "status": "delivered",
        "sku": "TEA",
        "product_name": "Tea",
        "quantity": 2,
        "unit_price": 50.0,
        "discount_amount": 10.0,
    } | changes


def shop_lines() -> pd.DataFrame:
    """One order a day, a second one on Fridays, one draft and one anonymous order."""
    days = [FIRST_DAY + timedelta(days=offset) for offset in range(DAYS)]
    lines = [_order(number, day) for number, day in enumerate(days)]
    fridays = [day for day in days if day.isoweekday() == 5]
    lines += [_order(1000 + number, day) for number, day in enumerate(fridays)]
    lines += [_order(0, FIRST_DAY, sku="CUP", product_name="Cup", unit_price=100.0)]
    lines += [_order(2000, FIRST_DAY, status="draft")]
    lines += [_order(2001, FIRST_DAY, customer_external_id=None)]
    return pd.DataFrame(lines)


def write_shop_export(directory: Path) -> None:
    """Save the lines as a CommerceFlow export."""
    shop_lines().to_csv(directory / "commerceflow_order_lines.csv", index=False)
