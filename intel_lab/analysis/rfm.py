"""Describes each customer by recency, frequency and money (RFM)."""

from datetime import date, timedelta

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import query

# Money counts returns, so that a cancelled purchase does not make a good customer.
CUSTOMERS = """
SELECT customer_key,
       MAX(order_date) FILTER (WHERE NOT is_return) AS last_order,
       COUNT(DISTINCT order_ref) FILTER (WHERE NOT is_return) AS orders,
       SUM(net_amount)::float AS spend
FROM reporting.order_lines
WHERE dataset_key = :dataset_key AND customer_key IS NOT NULL AND first_order_date IS NOT NULL
GROUP BY customer_key
ORDER BY customer_key
"""

SCORE_LEVELS = 5

# The first rule that fits names the segment. Scores run from 1 (weak) to 5 (strong).
SEGMENTS = [
    ("Best customers", "recency >= 4 and frequency >= 4"),
    ("Steady buyers", "recency >= 3 and frequency >= 3"),
    ("Recent, few orders", "recency >= 4"),
    ("Slipping away", "frequency >= 4"),
    ("Long gone", "recency <= 2 and frequency <= 2"),
]
OTHER_SEGMENT = "Cooling off"


def customer_table(session: Session, dataset: Dataset) -> pd.DataFrame:
    """Return one row per known customer who placed at least one order."""
    table = query(session, CUSTOMERS, dataset)
    return add_recency(table, dataset.last_order_date + timedelta(days=1))


def add_recency(table: pd.DataFrame, cutoff: date) -> pd.DataFrame:
    """Count the days between each customer's last order and the cutoff."""
    days = pd.to_datetime(cutoff) - pd.to_datetime(table["last_order"])
    return table.assign(recency_days=days.dt.days)


def score(values: pd.Series) -> pd.Series:
    """Rank values from 1 to 5. Equal values always get the same score."""
    return (values.rank(pct=True) * SCORE_LEVELS).apply(np.ceil).astype(int)


def assign_segments(customers: pd.DataFrame) -> pd.Series:
    """Name the segment of each customer."""
    frequency = score(customers["orders"])
    scores = pd.DataFrame(
        {
            "recency": score(-customers["recency_days"]),
            # One order is never frequent, even where most customers order only once.
            "frequency": frequency.where(customers["orders"] > 1, 1),
        }
    )
    names = pd.Series(OTHER_SEGMENT, index=customers.index)
    for name, rule in reversed(SEGMENTS):
        fits = np.asarray(scores.eval(rule), dtype=bool)
        names = names.mask(fits, name)
    return names
