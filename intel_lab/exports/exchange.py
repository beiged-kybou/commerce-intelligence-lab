"""Trades files with R: it gets the deliveries and gives back checks and one model."""

import math
from pathlib import Path

import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.analysis.delivery import DeliveryReport
from intel_lab.core.errors import DomainError
from intel_lab.models import Dataset
from intel_lab.warehouse.read import query

R_RESULTS = Path("reports/r")
# Differences beyond this are more than rounding.
TOLERANCE = 1e-6

# No order numbers: R does not need them.
DELIVERIES = """
SELECT :data_sha256 AS data_sha256, month_start, region, handover_days::float,
       delivery_days::float, promised_days, days_late, freight_amount::float, review_score
FROM reporting.deliveries
WHERE dataset_key = :dataset_key
ORDER BY order_ref
"""


class LateFactor(BaseModel):
    """How the odds of being late change with one fact, all else equal (95% interval)."""

    name: str
    odds_ratio: float
    low: float
    high: float


def write_deliveries(session: Session, dataset: Dataset, directory: Path) -> None:
    """Write the deliveries for R, if the dataset has any."""
    rows = query(session, DELIVERIES, dataset, data_sha256=dataset.file_sha256)
    if not rows.empty:
        rows["review_score"] = rows["review_score"].astype("Int64")
        rows.to_csv(directory / f"{dataset.key}_deliveries.csv", index=False)


def _compare(checks: pd.DataFrame, report: DeliveryReport) -> None:
    """Stop when R and Python disagree on a figure that both calculate."""
    totals = report.totals.model_dump()
    for name, value in zip(checks["name"], checks["value"], strict=True):
        if not math.isclose(value, totals[name], rel_tol=TOLERANCE):
            raise DomainError(
                "r_disagrees", f"{name} is {totals[name]} in Python but {value} in R."
            )


def read_late_factors(dataset_key: str, checksum: str, report: DeliveryReport) -> list[LateFactor]:
    """Return the model that R made of the same data, or nothing if R has not run on it."""
    path = R_RESULTS / f"{dataset_key}_delivery.csv"
    if not path.exists():
        return []
    results = pd.read_csv(path)
    if results["data_sha256"].iloc[0] != checksum:
        return []
    _compare(results[results["kind"] == "check"], report)
    odds = results[results["kind"] == "odds"].sort_values("value", ascending=False)
    return [
        LateFactor(name=row["name"], odds_ratio=row["value"], low=row["low"], high=row["high"])
        for row in odds.to_dict("records")
    ]
