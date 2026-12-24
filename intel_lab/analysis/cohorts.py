"""Follows customers who first bought in the same month."""

from datetime import date

import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import complete_months, query

# One row per first month and later month. Customers without an id cannot be followed.
ACTIVITY = """
SELECT date_trunc('month', first_order_date)::date AS cohort,
       month_start AS month,
       COUNT(DISTINCT customer_key) AS customers,
       SUM(net_amount)::float AS sales
FROM reporting.order_lines
WHERE dataset_key = :dataset_key AND NOT is_return AND first_order_date IS NOT NULL
GROUP BY cohort, month
ORDER BY cohort, month
"""


class Cohort(BaseModel):
    """Customers by first month. Position 0 of each list is that month itself."""

    month: date
    customers: int
    # Share of the customers who ordered again in each later month.
    retention: list[float]
    # Sales in each later month, compared with the first month.
    sales_retention: list[float]


class CohortReport(BaseModel):
    """All cohorts, oldest first. Only complete months count."""

    cohorts: list[Cohort]


def build_cohort(month: date, activity: pd.DataFrame, months: list[date]) -> Cohort:
    """Turn the activity of one cohort into shares of its first month."""
    by_month = activity.set_index("month").reindex(months[months.index(month) :], fill_value=0)
    first = by_month.iloc[0]
    return Cohort(
        month=month,
        customers=int(first["customers"]),
        retention=(by_month["customers"] / first["customers"]).tolist(),
        sales_retention=(by_month["sales"] / first["sales"]).tolist(),
    )


def analyse_cohorts(session: Session, dataset: Dataset) -> CohortReport:
    """Build the cohort report."""
    months = complete_months(dataset)
    activity = query(session, ACTIVITY, dataset)
    activity = activity[activity["month"].isin(months) & activity["cohort"].isin(months)]
    return CohortReport(
        cohorts=[
            build_cohort(month, activity[activity["cohort"] == month], months)
            for month in months
            if (activity["cohort"] == month).any()
        ]
    )
