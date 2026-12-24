"""Follows leads from the first contact to their first sale, by where they came from."""

from datetime import date
from typing import Any

from pydantic import BaseModel
from scipy.stats import binomtest
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import query

CONFIDENCE = 0.95
# Smaller sources are left out of the ranking: their rates are mostly luck.
MINIMUM_LEADS = 100

TOTALS = """
SELECT COUNT(*) AS leads,
       COUNT(*) FILTER (WHERE is_won) AS won,
       COUNT(*) FILTER (WHERE is_won AND is_active) AS active,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY days_to_win)
           FILTER (WHERE is_won)::float AS median_days_to_win,
       MIN(contacted_on) AS first_contact,
       MAX(contacted_on) AS last_contact
FROM reporting.leads
WHERE dataset_key = :dataset_key
"""

SOURCES = """
SELECT source AS name,
       COUNT(*) AS leads,
       COUNT(*) FILTER (WHERE is_won) AS won,
       COUNT(*) FILTER (WHERE is_won AND is_active) AS active,
       COALESCE(SUM(sales_amount) FILTER (WHERE is_won), 0)::float AS sales
FROM reporting.leads
WHERE dataset_key = :dataset_key
GROUP BY source
HAVING COUNT(*) >= :minimum_leads
"""


class FunnelTotals(BaseModel):
    """Every lead. Won leads agreed to sell, active ones then sold something."""

    leads: int
    won: int
    active: int
    median_days_to_win: float
    first_contact: date
    last_contact: date


class LeadSource(BaseModel):
    """One source of leads. ``low`` and ``high`` bound the true win rate (95% interval)."""

    name: str
    leads: int
    won: int
    active: int
    sales: float
    win_rate: float
    low: float
    high: float


class MarketingReport(BaseModel):
    """The funnel and its sources, best win rate first."""

    totals: FunnelTotals
    sources: list[LeadSource]


def rate_source(row: dict[str, Any]) -> LeadSource:
    """Add the win rate and its uncertainty (Wilson interval)."""
    result = binomtest(row["won"], row["leads"])
    interval = result.proportion_ci(CONFIDENCE, method="wilson")
    return LeadSource(
        **row, win_rate=row["won"] / row["leads"], low=interval.low, high=interval.high
    )


def analyse_marketing(session: Session, dataset: Dataset) -> MarketingReport:
    """Build the marketing report."""
    totals = query(session, TOTALS, dataset).to_dict("records")[0]
    sources = query(session, SOURCES, dataset, minimum_leads=MINIMUM_LEADS).to_dict("records")
    rated = [rate_source({str(name): value for name, value in row.items()}) for row in sources]
    return MarketingReport(
        totals=FunnelTotals.model_validate(totals),
        sources=sorted(rated, key=lambda source: source.win_rate, reverse=True),
    )
