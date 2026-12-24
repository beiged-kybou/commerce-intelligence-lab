"""Gathers the latest results of a dataset into one document for the dashboard."""

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import distinct_on
from sqlalchemy.orm import Session

from intel_lab.analysis.anomalies import AnomalyReport
from intel_lab.analysis.cohorts import CohortReport
from intel_lab.analysis.delivery import DeliveryReport
from intel_lab.analysis.marketing import MarketingReport
from intel_lab.analysis.products import ProductReport
from intel_lab.analysis.sales import SalesReport
from intel_lab.analysis.scenarios import ScenarioReport
from intel_lab.analysis.segments import SegmentReport
from intel_lab.exports.exchange import LateFactor, read_late_factors
from intel_lab.forecasting.service import ForecastReport
from intel_lab.ingestion.manifest import load_manifest
from intel_lab.ingestion.quality import QualityReport
from intel_lab.jobs.kinds import get_dataset
from intel_lab.models import Run, RunStatus


class DatasetInfo(BaseModel):
    """Where the data came from and how good it is."""

    model_config = ConfigDict(from_attributes=True)

    key: str
    title: str
    source_uri: str
    license: str
    currency: str
    timezone: str
    file_name: str
    file_sha256: str
    first_order_date: date
    last_order_date: date
    imported_at: datetime
    quality: QualityReport


class Snapshot(BaseModel):
    """All results that belong to the current data. Missing ones have not run yet."""

    dataset: DatasetInfo
    citation: str
    # What this dataset calls regions and products: countries or states, products or categories.
    region_kind: str
    product_kind: str
    sales: SalesReport | None = None
    segments: SegmentReport | None = None
    cohorts: CohortReport | None = None
    products: ProductReport | None = None
    anomalies: AnomalyReport | None = None
    delivery: DeliveryReport | None = None
    # Calculated in R. Empty when R has not run on this data.
    late_factors: list[LateFactor] = []
    marketing: MarketingReport | None = None
    forecasts: list[ForecastReport] = []
    scenarios: list[ScenarioReport] = []


SINGLE_REPORTS = ("sales", "segments", "cohorts", "products", "anomalies", "delivery", "marketing")


def _latest_runs(session: Session, dataset_key: str, checksum: str) -> list[Run]:
    """Return the newest successful run for each kind and settings, on the current data."""
    return list(
        session.scalars(
            select(Run)
            .ext(distinct_on(Run.kind, Run.params))
            .where(
                Run.dataset_key == dataset_key,
                Run.data_sha256 == checksum,
                Run.status == RunStatus.SUCCEEDED,
            )
            .order_by(Run.kind, Run.params, Run.finished_at.desc())
        )
    )


def build_snapshot(session: Session, dataset_key: str) -> Snapshot:
    """Assemble the document."""
    manifest = load_manifest(dataset_key)
    dataset = get_dataset(session, dataset_key)
    runs = _latest_runs(session, dataset_key, dataset.file_sha256)
    results = {run.kind: run.result for run in runs if run.kind in SINGLE_REPORTS}
    snapshot = Snapshot.model_validate(
        {
            "dataset": DatasetInfo.model_validate(dataset),
            "citation": manifest.citation,
            "region_kind": manifest.region_kind,
            "product_kind": manifest.product_kind,
            "forecasts": [run.result for run in runs if run.kind == "forecast"],
            "scenarios": [run.result for run in runs if run.kind == "scenario"],
            **results,
        }
    )
    if snapshot.delivery:
        snapshot.late_factors = read_late_factors(
            dataset_key, dataset.file_sha256, snapshot.delivery
        )
    return snapshot
