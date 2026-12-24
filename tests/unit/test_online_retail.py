"""The rules that decide which lines of the real dataset count."""

import pandas as pd

from intel_lab.ingestion.online_retail import SHEETS, standardise


def _lines(**changes: list[object]) -> pd.DataFrame:
    """Build raw lines, all valid unless changed."""
    count = len(next(iter(changes.values())))
    columns: dict[str, list[object]] = {
        "order_ref": [f"5000{number}" for number in range(count)],
        "ordered_at": [pd.Timestamp("2010-05-01 10:00")] * count,
        "customer_ref": [17850.0] * count,
        "sku": ["85123A"] * count,
        "description": ["HEART HOLDER"] * count,
        "country": ["United Kingdom"] * count,
        "quantity": [6] * count,
        "unit_price": [2.55] * count,
        "sheet": [SHEETS[0]] * count,
    }
    return pd.DataFrame(columns | changes)


def _reasons(**changes: list[object]) -> list[object]:
    """Return why each line is left out, None when it counts."""
    reasons = standardise(_lines(**changes))["excluded_because"]
    return [None if pd.isna(reason) else reason for reason in reasons]


def test_period_present_in_both_sheets_counts_once() -> None:
    moments = [pd.Timestamp("2010-12-05"), pd.Timestamp("2010-12-05"), pd.Timestamp("2010-12-20")]
    reasons = _reasons(ordered_at=moments, sheet=[SHEETS[0], SHEETS[1], SHEETS[1]])
    assert reasons == [None, "repeated_between_sheets", None]


def test_exact_copy_of_a_line_counts_once() -> None:
    assert _reasons(order_ref=["1", "1"]) == [None, "duplicate_line"]


def test_postage_and_fees_are_not_products() -> None:
    reasons = _reasons(sku=["POST", "BANK CHARGES", "m", "gift_0001_20", "DCGS0058", "15056BL"])
    assert reasons == ["not_a_product"] * 4 + [None] * 2


def test_cancellations_stay_and_corrections_do_not() -> None:
    lines = standardise(_lines(order_ref=["C1", "2"], quantity=[-6, -6]))
    assert lines["is_return"].tolist() == [True, False]
    assert lines["excluded_because"].tolist()[1] == "stock_correction"
    assert pd.isna(lines["excluded_because"].iloc[0])


def test_missing_customer_stays_missing() -> None:
    lines = standardise(_lines(customer_ref=[17850.0, None]))
    assert lines["customer_ref"].iloc[0] == "17850"
    assert pd.isna(lines["customer_ref"].iloc[1])
