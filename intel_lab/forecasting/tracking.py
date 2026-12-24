"""Logs forecast runs to MLflow, for comparing models over time. Off unless configured."""

import logging
import os

from intel_lab.core.config import get_settings
from intel_lab.forecasting.service import ForecastReport
from intel_lab.models import Dataset

logger = logging.getLogger(__name__)
# MLflow would otherwise keep trying for minutes.
PATIENCE = {"MLFLOW_HTTP_REQUEST_MAX_RETRIES": "1", "MLFLOW_HTTP_REQUEST_TIMEOUT": "10"}


def track_forecast(dataset: Dataset, report: ForecastReport) -> None:
    """Record settings, data version and the errors of every model.

    A tracking server that is away must not cost us the forecast, so problems are only logged.
    """
    address = get_settings().mlflow_tracking_uri
    if not address:
        return
    for name, value in PATIENCE.items():
        os.environ.setdefault(name, value)
    try:
        # Imported here, because it is slow to load and most runs do not need it.
        import mlflow

        mlflow.set_tracking_uri(address)
        mlflow.set_experiment(f"{dataset.key}_{report.params.target}")
        with mlflow.start_run(run_name=report.chosen_model):
            mlflow.log_params(report.params.model_dump(mode="json"))
            mlflow.set_tags(
                {
                    "chosen_model": report.chosen_model,
                    "data_sha256": dataset.file_sha256,
                    "data_cutoff": str(report.data_cutoff),
                }
            )
            mlflow.log_metric("interval_measured", report.interval_measured)
            for score in report.scores:
                with mlflow.start_run(run_name=score.name, nested=True):
                    mlflow.log_param("model", score.name)
                    mlflow.log_metrics(score.model_dump(include={"mae", "rmse", "wape", "mase"}))
    except Exception:
        logger.warning("The forecast could not be sent to MLflow", exc_info=True)
