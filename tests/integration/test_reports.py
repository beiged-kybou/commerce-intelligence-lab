"""The analyses against the invented shop."""

import pytest
from sqlalchemy.orm import Session

from intel_lab.analysis.cohorts import analyse_cohorts
from intel_lab.analysis.products import analyse_products
from intel_lab.analysis.sales import analyse_sales
from intel_lab.analysis.segments import analyse_segments
from intel_lab.models import Dataset
from tests.shop import CUSTOMERS


def test_sales_report(session: Session, shop: Dataset) -> None:
    report = analyse_sales(session, shop)
    # The cup shares an order with the first tea, so it adds money but no order.
    assert report.totals.orders == 207
    assert report.totals.customers == CUSTOMERS
    assert report.totals.average_order_value == pytest.approx(report.totals.net_sales / 207)
    assert [month.is_complete for month in report.months] == [True] * 5 + [False]
    january = report.months[0]
    assert january.new_customer_sales + january.returning_customer_sales == january.net_sales - 90


def test_cohorts_follow_customers(session: Session, shop: Dataset) -> None:
    cohorts = analyse_cohorts(session, shop).cohorts
    assert sum(cohort.customers for cohort in cohorts) == CUSTOMERS
    assert all(cohort.retention[0] == 1 for cohort in cohorts)
    assert len(cohorts[0].retention) == 5


def test_products_and_segments(session: Session, shop: Dataset) -> None:
    products = analyse_products(session, shop)
    assert [product.name for product in products.top] == ["Tea", "Cup"]
    assert products.growing == []
    segments = analyse_segments(session, shop)
    assert sum(segment.customers for segment in segments.segments) == CUSTOMERS
    assert sum(segment.sales_share for segment in segments.segments) == pytest.approx(1)
