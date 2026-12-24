"""The star schema keeps its promises: grain, links and totals."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from intel_lab.ingestion.pipeline import import_dataset
from intel_lab.models import Dataset
from tests.shop import DAYS, SHOP_KEY

FRIDAYS = 26
# One line a day, one more on Fridays, the cup and the anonymous order.
ACCEPTED_LINES = DAYS + FRIDAYS + 2


def _value(session: Session, sql: str) -> object:
    """Return the single value of a query."""
    return session.execute(text(sql)).scalar_one()


def test_totals_match_the_source(session: Session, shop: Dataset) -> None:
    assert _value(session, "SELECT COUNT(*) FROM fact_order_lines") == ACCEPTED_LINES
    expected = (ACCEPTED_LINES - 1) * 90 + 190
    assert _value(session, "SELECT SUM(net_amount) FROM fact_order_lines") == expected
    assert _value(session, "SELECT SUM(net_sales) FROM reporting.daily_sales") == expected
    assert _value(session, "SELECT SUM(net_amount) FROM reporting.order_lines") == expected


def test_every_line_finds_its_day_product_and_customer(session: Session, shop: Dataset) -> None:
    orphans = """
        SELECT COUNT(*) FROM fact_order_lines f
        LEFT JOIN dim_date d ON d.day = f.order_date
        LEFT JOIN dim_product p ON p.product_key = f.product_key
        LEFT JOIN dim_customer c ON c.customer_key = f.customer_key
        WHERE d.day IS NULL OR p.product_key IS NULL
           OR (f.customer_key IS NOT NULL AND c.customer_key IS NULL)
    """
    assert _value(session, orphans) == 0
    assert _value(session, "SELECT COUNT(*) FROM fact_order_lines WHERE customer_key IS NULL") == 1


def test_quality_report_accounts_for_every_line(shop: Dataset) -> None:
    quality = shop.quality
    excluded = sum(exclusion["lines"] for exclusion in quality["exclusions"])
    assert quality["source_lines"] == quality["accepted_lines"] + excluded
    assert [exclusion["reason"] for exclusion in quality["exclusions"]] == ["order_not_a_sale"]


def test_importing_again_replaces_instead_of_adding(session: Session, shop: Dataset) -> None:
    import_dataset(session, SHOP_KEY)
    assert _value(session, "SELECT COUNT(*) FROM fact_order_lines") == ACCEPTED_LINES
    assert _value(session, "SELECT COUNT(*) FROM dim_product") == 2
