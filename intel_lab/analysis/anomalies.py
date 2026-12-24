"""Flags unusual days with a rule that anyone can check by hand."""

from datetime import date

import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.models import Dataset
from intel_lab.warehouse.read import daily_sales

# Each day is compared with the same weekday of the weeks before it.
COMPARED_WEEKS = 8
# Flagged when the gap is this many times the usual gap.
THRESHOLD = 5.0
LIST_LENGTH = 12


class Anomaly(BaseModel):
    """A day whose sales were far from what its weekday usually brings."""

    day: date
    gross_sales: float
    usual_sales: float
    times_usual_gap: float


class AnomalyReport(BaseModel):
    """The most unusual days, strongest first."""

    compared_weeks: int
    threshold: float
    flagged_days: int
    days: list[Anomaly]


def compare_with_usual(daily: pd.DataFrame) -> pd.DataFrame:
    """Add what each weekday usually brings, using only earlier days."""
    by_weekday = daily.groupby("weekday")["gross_sales"]
    usual = by_weekday.transform(lambda sales: sales.shift().rolling(COMPARED_WEEKS).median())
    gap = (daily["gross_sales"] - usual).abs()
    usual_gap = gap.groupby(daily["weekday"]).transform(
        lambda gaps: gaps.shift().rolling(COMPARED_WEEKS, min_periods=4).median()
    )
    return daily.assign(usual_sales=usual, times_usual_gap=gap / usual_gap.where(usual_gap > 0))


def analyse_anomalies(session: Session, dataset: Dataset) -> AnomalyReport:
    """Build the report of unusual days."""
    compared = compare_with_usual(daily_sales(session, dataset))
    flagged = compared[compared["times_usual_gap"] >= THRESHOLD]
    strongest = flagged.nlargest(LIST_LENGTH, "times_usual_gap")
    return AnomalyReport(
        compared_weeks=COMPARED_WEEKS,
        threshold=THRESHOLD,
        flagged_days=len(flagged),
        days=[Anomaly.model_validate(row) for row in strongest.to_dict("records")],
    )
