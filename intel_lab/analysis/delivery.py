"""How fast parcels arrive, how often they are late and what buyers then say."""

from datetime import date
from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import complete_months, query

# A region needs this many orders before its share of late parcels says anything.
MINIMUM_ORDERS = 300
REGION_LIMIT = 10

TOTALS = """
SELECT COUNT(*) AS orders,
       AVG(is_late::int)::float AS late_share,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::float AS median_days,
       percentile_cont(0.9) WITHIN GROUP (ORDER BY delivery_days)::float AS slowest_tenth_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY promised_days)::float AS median_promised_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY handover_days)::float AS median_handover_days,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY transport_days)::float AS median_transport_days
FROM reporting.deliveries
WHERE dataset_key = :dataset_key
"""

MONTHS = """
SELECT month_start AS month, COUNT(*) AS orders, AVG(is_late::int)::float AS late_share,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::float AS median_days
FROM reporting.deliveries
WHERE dataset_key = :dataset_key
GROUP BY month_start
ORDER BY month_start
"""

REGIONS = """
SELECT region AS name, COUNT(*) AS orders, AVG(is_late::int)::float AS late_share,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY delivery_days)::float AS median_days
FROM reporting.deliveries
WHERE dataset_key = :dataset_key
GROUP BY region
HAVING COUNT(*) >= :minimum_orders
ORDER BY late_share DESC
LIMIT :limit
"""

REVIEWS = """
SELECT position, arrival, COUNT(*) AS orders, AVG(review_score)::float AS average_score,
       AVG((review_score <= 2)::int)::float AS unhappy_share
FROM (
    SELECT review_score,
           CASE WHEN days_late <= -8 THEN 1 WHEN days_late <= 0 THEN 2
                WHEN days_late <= 3 THEN 3 WHEN days_late <= 7 THEN 4 ELSE 5 END AS position,
           CASE WHEN days_late <= -8 THEN 'More than a week early'
                WHEN days_late <= 0 THEN 'On time'
                WHEN days_late <= 3 THEN '1 to 3 days late'
                WHEN days_late <= 7 THEN '4 to 7 days late'
                ELSE 'More than a week late' END AS arrival
    FROM reporting.deliveries
    WHERE dataset_key = :dataset_key AND review_score IS NOT NULL
) AS reviewed
GROUP BY position, arrival
ORDER BY position
"""


class DeliveryTotals(BaseModel):
    """All delivered orders. Handover is the time until the carrier has the parcel."""

    orders: int
    late_share: float
    median_days: float
    slowest_tenth_days: float
    median_promised_days: float
    median_handover_days: float
    median_transport_days: float


class DeliveryMonth(BaseModel):
    """Orders placed in one complete month."""

    month: date
    orders: int
    late_share: float
    median_days: float


class DeliveryRegion(BaseModel):
    """Orders sent to one region."""

    name: str
    orders: int
    late_share: float
    median_days: float


class ReviewByArrival(BaseModel):
    """Review scores from 1 to 5, by how the parcel kept its promise. Unhappy: 1 or 2."""

    arrival: str
    orders: int
    average_score: float
    unhappy_share: float


class DeliveryReport(BaseModel):
    """Speed, lateness and reviews. Reviews show a link with lateness, not its effect."""

    totals: DeliveryTotals
    months: list[DeliveryMonth]
    regions: list[DeliveryRegion]
    reviews: list[ReviewByArrival]


def analyse_delivery(session: Session, dataset: Dataset) -> DeliveryReport:
    """Build the delivery report."""

    def rows(sql: str, **values: Any) -> list[Any]:
        return query(session, sql, dataset, **values).to_dict("records")

    complete = complete_months(dataset)
    return DeliveryReport.model_validate(
        {
            "totals": rows(TOTALS)[0],
            "months": [row for row in rows(MONTHS) if row["month"] in complete],
            "regions": rows(REGIONS, minimum_orders=MINIMUM_ORDERS, limit=REGION_LIMIT),
            "reviews": rows(REVIEWS),
        }
    )
