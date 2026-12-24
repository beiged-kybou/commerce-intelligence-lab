"""The backtest must respect time and give no model an unfair advantage."""

import numpy as np
import pandas as pd
import pytest

from intel_lab.core.errors import DomainError
from intel_lab.forecasting import accuracy
from intel_lab.forecasting.backtest import measured_coverage, split_folds
from intel_lab.forecasting.models import CANDIDATES, predict
from intel_lab.forecasting.service import (
    BENCHMARK,
    ForecastParams,
    ModelScore,
    choose_model,
    forecast_series,
)

WEEK = np.array([10.0, 20, 30, 40, 50, 60, 0])


def _score(name: str, mae: float, folds_won: int, is_baseline: bool = False) -> ModelScore:
    """Build a score where only error and wins matter."""
    return ModelScore(
        name=name,
        is_baseline=is_baseline,
        mae=mae,
        rmse=0,
        wape=0,
        mase=0,
        folds_won=folds_won,
    )


def test_folds_never_see_the_future() -> None:
    series = np.arange(100.0)
    folds = list(split_folds(series, horizon=10, folds=3, minimum_past=20))
    assert [fold.actual[0] for fold in folds] == [70, 80, 90]
    assert all(fold.past[-1] < fold.actual[0] for fold in folds)


def test_folds_without_enough_past_are_dropped() -> None:
    assert len(list(split_folds(np.arange(40.0), 10, folds=4, minimum_past=20))) == 2


@pytest.mark.parametrize("candidate", CANDIDATES[1:], ids=lambda candidate: candidate.name)
def test_seasonal_models_learn_a_weekly_pattern(candidate: object) -> None:
    ahead = predict(candidate, np.tile(WEEK, 20), 7, 14)  # type: ignore[arg-type]
    assert ahead == pytest.approx(np.tile(WEEK, 2), abs=1.5)


@pytest.mark.parametrize("candidate", CANDIDATES, ids=lambda candidate: candidate.name)
def test_models_cope_with_no_sales_at_all(candidate: object) -> None:
    assert predict(candidate, np.zeros(80), 7, 7) == pytest.approx(np.zeros(7), abs=1e-6)  # type: ignore[arg-type]


def test_errors_match_a_hand_calculation() -> None:
    actual, predicted = np.array([0.0, 10, 20]), np.array([3.0, 10, 14])
    assert accuracy.mean_absolute_error(actual, predicted) == 3
    assert accuracy.weighted_percentage_error(actual, predicted) == pytest.approx(0.3)
    assert accuracy.root_mean_squared_error(actual, predicted) == pytest.approx(15**0.5)


def test_complex_model_must_win_most_replays() -> None:
    assert choose_model([_score("Lucky", 1, 4), _score("Steady", 2, 5)], folds=8) == "Steady"
    assert choose_model([_score("Lucky", 1, 4)], folds=8) == BENCHMARK.name


def test_complex_model_must_be_clearly_better_than_a_simple_one() -> None:
    simple = _score("Average", 100, 6, is_baseline=True)
    assert choose_model([simple, _score("Complex", 97, 7)], folds=8) == "Average"
    assert choose_model([simple, _score("Complex", 94, 7)], folds=8) == "Complex"


def test_interval_is_checked_on_unseen_folds() -> None:
    errors = np.array([[1.0, 1], [1, 1], [100, 100]])
    assert measured_coverage(errors, 0.8) == pytest.approx(2 / 3)


def test_short_history_is_refused() -> None:
    days = pd.date_range("2026-01-01", periods=60)
    with pytest.raises(DomainError, match="too little history"):
        forecast_series(pd.Series(1.0, index=days), ForecastParams())
