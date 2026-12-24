"""Headline figures and how they develop. Each figure is defined beside its query."""

from datetime import date

from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import complete_months, query

# Orders: distinct order numbers, not counting returns.
# Gross sales: value of sold lines after discounts. Returns: value sent back or cancelled.
# Net sales: gross sales minus returns.
# Repeat rate: share of known customers with at least two orders.
TOTALS = """
WITH customer_orders AS (
    SELECT customer_key, COUNT(DISTINCT order_ref) AS orders
    FROM reporting.order_lines
    WHERE dataset_key = :dataset_key AND NOT is_return AND customer_key IS NOT NULL
    GROUP BY customer_key
)
SELECT COUNT(DISTINCT order_ref) FILTER (WHERE NOT is_return) AS orders,
       COALESCE(SUM(quantity) FILTER (WHERE NOT is_return), 0) AS units,
       COALESCE(SUM(net_amount) FILTER (WHERE NOT is_return), 0)::float AS gross_sales,
       COALESCE(-SUM(net_amount) FILTER (WHERE is_return), 0)::float AS returns,
       COALESCE(SUM(net_amount), 0)::float AS net_sales,
       (SELECT COUNT(*) FROM customer_orders) AS customers,
       (SELECT COALESCE(AVG((orders >= 2)::int), 0) FROM customer_orders)::float AS repeat_rate
FROM reporting.order_lines
WHERE dataset_key = :dataset_key
"""

# A customer is new in the month of their first order and returning in every later month.
MONTHLY = """
SELECT month_start AS month,
       COUNT(DISTINCT order_ref) FILTER (WHERE NOT is_return) AS orders,
       SUM(net_amount)::float AS net_sales,
       COALESCE(SUM(net_amount) FILTER (
           WHERE date_trunc('month', first_order_date) = month_start), 0)::float
           AS new_customer_sales,
       COALESCE(SUM(net_amount) FILTER (
           WHERE date_trunc('month', first_order_date) < month_start), 0)::float
           AS returning_customer_sales
FROM reporting.order_lines
WHERE dataset_key = :dataset_key
GROUP BY month_start
ORDER BY month_start
"""

COUNTRIES = """
SELECT country AS name,
       COUNT(DISTINCT order_ref) FILTER (WHERE NOT is_return) AS orders,
       SUM(net_amount)::float AS net_sales
FROM reporting.order_lines
WHERE dataset_key = :dataset_key AND country IS NOT NULL
GROUP BY country
ORDER BY net_sales DESC
LIMIT :limit
"""
COUNTRY_LIMIT = 8


class Totals(BaseModel):
    """Figures for the whole dataset."""

    orders: int
    units: int
    gross_sales: float
    returns: float
    net_sales: float
    customers: int
    repeat_rate: float
    average_order_value: float
    return_rate: float


class Month(BaseModel):
    """One calendar month. Sales without a customer id are in neither customer group."""

    month: date
    orders: int
    net_sales: float
    new_customer_sales: float
    returning_customer_sales: float
    is_complete: bool


class Country(BaseModel):
    """Sales to one country."""

    name: str
    orders: int
    net_sales: float


class SalesReport(BaseModel):
    """What was sold, when and where."""

    totals: Totals
    months: list[Month]
    countries: list[Country]


def _ratio(part: float, whole: float) -> float:
    """Divide, treating an empty whole as zero."""
    return part / whole if whole else 0.0


def _totals(session: Session, dataset: Dataset) -> Totals:
    """Read the totals and derive the averages from them."""
    row = query(session, TOTALS, dataset).to_dict("records")[0]
    averages = {
        "average_order_value": _ratio(row["gross_sales"], row["orders"]),
        "return_rate": _ratio(row["returns"], row["gross_sales"]),
    }
    return Totals.model_validate(row | averages)


def analyse_sales(session: Session, dataset: Dataset) -> SalesReport:
    """Build the sales report."""
    months = query(session, MONTHLY, dataset)
    months["is_complete"] = months["month"].isin(complete_months(dataset))
    countries = query(session, COUNTRIES, dataset, limit=COUNTRY_LIMIT)
    return SalesReport(
        totals=_totals(session, dataset),
        months=[Month.model_validate(row) for row in months.to_dict("records")],
        countries=[Country.model_validate(row) for row in countries.to_dict("records")],
    )
