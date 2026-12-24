"""Figures read from the database each time Prometheus asks."""

from collections.abc import Iterator

from prometheus_client.core import GaugeMetricFamily
from prometheus_client.registry import Collector
from sqlalchemy import func, select

from intel_lab.db.session import new_session
from intel_lab.models import Dataset, Run


class DatabaseCollector(Collector):
    """Reports the state of the queue and the age of each dataset."""

    def describe(self) -> list[GaugeMetricFamily]:
        """Promise nothing up front, so that starting the app needs no database."""
        return []

    def collect(self) -> Iterator[GaugeMetricFamily]:
        """Yield the current figures."""
        runs = GaugeMetricFamily("intel_lab_runs", "Runs by status", labels=["status"])
        imports = GaugeMetricFamily(
            "intel_lab_dataset_imported_timestamp_seconds", "Last import", labels=["dataset"]
        )
        with new_session() as session:
            for status, count in session.execute(
                select(Run.status, func.count()).group_by(Run.status)
            ):
                runs.add_metric([status], count)
            for key, imported_at in session.execute(select(Dataset.key, Dataset.imported_at)):
                imports.add_metric([key], imported_at.timestamp())
        yield runs
        yield imports
