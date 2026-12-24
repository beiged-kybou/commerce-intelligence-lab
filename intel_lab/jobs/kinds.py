"""Every kind of run: its settings and the function that does the work."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.analysis.anomalies import analyse_anomalies
from intel_lab.analysis.cohorts import analyse_cohorts
from intel_lab.analysis.delivery import analyse_delivery
from intel_lab.analysis.marketing import analyse_marketing
from intel_lab.analysis.products import analyse_products
from intel_lab.analysis.sales import analyse_sales
from intel_lab.analysis.scenarios import Scenario, load_scenario, run_scenario
from intel_lab.analysis.segments import analyse_segments
from intel_lab.core.errors import NotFoundError
from intel_lab.forecasting.service import ForecastParams, ForecastReport, Target, run_forecast
from intel_lab.forecasting.tracking import track_forecast
from intel_lab.ingestion.manifest import load_manifest
from intel_lab.ingestion.pipeline import import_dataset
from intel_lab.models import Dataset

Work = Callable[[Session, str, Any], BaseModel]


class NoParams(BaseModel):
    """For work that has no settings."""


@dataclass(frozen=True)
class RunKind:
    """How to check the settings of a run and how to do it."""

    params: type[BaseModel]
    work: Work


def get_dataset(session: Session, key: str) -> Dataset:
    """Load an imported dataset or explain that it is missing."""
    dataset = session.get(Dataset, key)
    if dataset is None:
        raise NotFoundError("dataset_not_imported", f"Import the dataset {key} first.")
    return dataset


def _forecast(session: Session, key: str, params: ForecastParams) -> ForecastReport:
    """Forecast, then log the run if a tracking server is set."""
    dataset = get_dataset(session, key)
    report = run_forecast(session, dataset, params)
    track_forecast(dataset, report)
    return report


def _report(analyse: Callable[[Session, Dataset], BaseModel]) -> RunKind:
    """Wrap an analysis that has no settings."""
    return RunKind(NoParams, lambda session, key, _: analyse(session, get_dataset(session, key)))


# To add a new analysis, write its function and list it here.
KINDS: dict[str, RunKind] = {
    "import": RunKind(NoParams, lambda session, key, _: import_dataset(session, key)),
    "sales": _report(analyse_sales),
    "segments": _report(analyse_segments),
    "cohorts": _report(analyse_cohorts),
    "products": _report(analyse_products),
    "anomalies": _report(analyse_anomalies),
    "delivery": _report(analyse_delivery),
    "marketing": _report(analyse_marketing),
    "forecast": RunKind(ForecastParams, _forecast),
    "scenario": RunKind(
        Scenario,
        lambda session, key, params: run_scenario(session, get_dataset(session, key), params),
    ),
}


def refresh_runs(dataset_key: str) -> list[tuple[str, BaseModel]]:
    """List the runs that a full refresh of a dataset consists of, the import first."""
    reports = ("import", "sales", "segments", "cohorts", "products", "anomalies")
    extra = load_manifest(dataset_key).extra_runs
    scenarios = ("promotion_week", "price_rise", "stockout")
    return [
        *((kind, NoParams()) for kind in (*reports, *extra)),
        *(("forecast", ForecastParams(target=target)) for target in Target),
        *(("scenario", load_scenario(key)) for key in scenarios),
    ]
