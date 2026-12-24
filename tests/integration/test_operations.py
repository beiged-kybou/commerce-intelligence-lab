"""Delivery and marketing reports against figures worked out by hand."""

from datetime import date

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from intel_lab.analysis import delivery, marketing
from intel_lab.models import Dataset, FactDelivery, FactLead
from intel_lab.warehouse.load import _copy

ZONE = "Asia/Dhaka"


def _moment(text: str | None) -> pd.Timestamp:
    """Read a local time, or nothing."""
    return pd.Timestamp(text, tz=ZONE) if text else pd.NaT  # type: ignore[return-value]


@pytest.fixture
def parcels(session: Session, shop: Dataset, monkeypatch: pytest.MonkeyPatch) -> Dataset:
    """Add three parcels: one early, one late at night on its last day, one three days late."""
    monkeypatch.setattr(delivery, "MINIMUM_ORDERS", 1)
    arrivals = [("2026-02-03 12:00", 5), ("2026-02-10 23:30", 4), ("2026-02-13 01:00", 1)]
    rows = pd.DataFrame(
        [
            {
                "order_ref": f"D-{number}",
                "region": "Dhaka",
                "ordered_at": _moment("2026-02-01 12:00"),
                "shipped_at": _moment("2026-02-02 12:00"),
                "delivered_at": _moment(arrived),
                "promised_on": date(2026, 2, 10),
                "goods_amount": 100.0,
                "freight_amount": 10.0,
                "review_score": score,
                "dataset_key": shop.key,
            }
            for number, (arrived, score) in enumerate(arrivals)
        ]
    )
    _copy(session, FactDelivery, rows)
    return shop


def test_late_means_after_the_promised_day_on_the_local_clock(
    session: Session, parcels: Dataset
) -> None:
    report = delivery.analyse_delivery(session, parcels)
    assert report.totals.late_share == pytest.approx(1 / 3)
    assert report.totals.median_handover_days == 1
    assert report.totals.median_promised_days == 9
    assert [month.month for month in report.months] == [date(2026, 2, 1)]
    assert [(row.arrival, row.unhappy_share) for row in report.reviews] == [
        ("On time", 0),
        ("1 to 3 days late", 1),
    ]


def test_funnel_counts_each_stage(
    session: Session, shop: Dataset, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(marketing, "MINIMUM_LEADS", 2)
    leads = [
        ("social", "2026-01-11 12:00", "2026-01-20 12:00", 50.0),
        ("social", None, None, 0.0),
        ("email", "2026-01-21 12:00", None, 0.0),
    ]
    rows = pd.DataFrame(
        [
            {
                "lead_ref": f"L-{number}",
                "source": source,
                "contacted_on": date(2026, 1, 1),
                "won_at": _moment(won),
                "first_sale_at": _moment(sold),
                "sales_amount": sales,
                "dataset_key": shop.key,
            }
            for number, (source, won, sold, sales) in enumerate(leads)
        ]
    )
    _copy(session, FactLead, rows)
    report = marketing.analyse_marketing(session, shop)
    totals = report.totals
    assert (totals.leads, totals.won, totals.active, totals.median_days_to_win) == (3, 2, 1, 15)
    (social,) = report.sources
    assert (social.win_rate, social.sales) == (0.5, 50.0)
    assert social.low < 0.5 < social.high
