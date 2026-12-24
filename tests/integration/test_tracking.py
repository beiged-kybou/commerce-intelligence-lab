"""Forecasts must not depend on the tracking server."""

import mlflow
import pytest
from sqlalchemy.orm import Session

from intel_lab.core.config import get_settings
from intel_lab.forecasting.service import ForecastParams, run_forecast
from intel_lab.forecasting.tracking import track_forecast
from intel_lab.models import Dataset


def test_a_broken_tracking_server_is_only_logged(
    session: Session,
    shop: Dataset,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def refuse(name: str) -> None:
        raise ConnectionError(name)

    monkeypatch.setattr(get_settings(), "mlflow_tracking_uri", "http://127.0.0.1:9")
    monkeypatch.setattr(mlflow, "set_experiment", refuse)
    track_forecast(shop, run_forecast(session, shop, ForecastParams()))
    assert "could not be sent" in caplog.text
