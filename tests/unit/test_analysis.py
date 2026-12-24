"""Scenarios, unusual days and product pairs, on data small enough to check by hand."""

import numpy as np
import pandas as pd
import pytest

from intel_lab.analysis.anomalies import compare_with_usual
from intel_lab.analysis.products import find_pairs
from intel_lab.analysis.scenarios import Scenario, load_scenario, simulate


def _daily(days: int, sales: float = 100) -> pd.DataFrame:
    """Build days with equal sales."""
    day = pd.Series(pd.date_range("2026-01-01", periods=days))
    return pd.DataFrame({"day": day, "weekday": day.dt.isocalendar().day, "gross_sales": sales})


def test_scenario_applies_price_demand_and_stock() -> None:
    scenario = Scenario(
        title="Sale",
        rationale="Test",
        price_change=-0.2,
        demand_multiplier=1.5,
        available_share=0.5,
        duration_days=10,
    )
    report = simulate(_daily(70), scenario)
    assert report.base.expected == 1000
    assert report.simulated.expected == pytest.approx(600)
    assert report.break_even_demand == pytest.approx(2.5)
    assert report.output_label == "simulated_not_observed"


def test_same_seed_gives_same_simulation() -> None:
    daily = _daily(70)
    daily["gross_sales"] = np.arange(70.0)
    scenario = load_scenario("promotion_week")
    assert simulate(daily, scenario) == simulate(daily, scenario)


def test_unusual_day_is_compared_with_earlier_weeks_only() -> None:
    daily = _daily(140)
    daily["gross_sales"] = 100 + np.tile([1.0, -1, 2, -2, 3], 28)
    daily.loc[139, "gross_sales"] = 500
    compared = compare_with_usual(daily)
    assert compared["times_usual_gap"].idxmax() == 139
    assert compared.loc[139, "usual_sales"] == pytest.approx(100, abs=5)


def test_pairs_report_how_much_more_often_products_meet() -> None:
    baskets = pd.DataFrame(
        [("1", "A"), ("1", "B"), ("2", "A"), ("2", "B"), ("3", "C"), ("4", "C")],
        columns=["order_ref", "sku"],
    )
    pairs = find_pairs(baskets, {"A": "Cup", "B": "Saucer", "C": "Lamp"}, total_orders=4)
    assert [(pair.first, pair.second) for pair in pairs] == [("Cup", "Saucer")]
    assert (pairs[0].support, pairs[0].confidence, pairs[0].lift) == (0.5, 1, 2)
