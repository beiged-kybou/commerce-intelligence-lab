"""Compares the models on past data and forecasts with the one that earned it."""

from datetime import date
from enum import StrEnum
from typing import Literal

import numpy as np
import pandas as pd
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from intel_lab.core.errors import DomainError
from intel_lab.forecasting import accuracy
from intel_lab.forecasting.backtest import (
    Fold,
    interval_width,
    measured_coverage,
    replay,
    split_folds,
)
from intel_lab.forecasting.models import CANDIDATES, Candidate, predict
from intel_lab.models import Dataset
from intel_lab.warehouse.read import daily_sales

SEASON_DAYS = 7
MINIMUM_PAST_DAYS = 8 * SEASON_DAYS
MINIMUM_FOLDS = 2
INTERVAL_COVERAGE = 0.8
# How much smaller the error of a complex model must be. Smaller gains can be luck.
MINIMUM_GAIN = 0.05
HISTORY_SHOWN_DAYS = 120


class Target(StrEnum):
    """What can be forecast."""

    GROSS_SALES = "gross_sales"
    ORDERS = "orders"


class ForecastParams(BaseModel):
    """Settings of a forecast run. ``folds`` is how many past periods to replay."""

    target: Target = Target.GROSS_SALES
    horizon_days: int = Field(default=28, ge=7, le=56)
    folds: int = Field(default=8, ge=MINIMUM_FOLDS, le=20)


class ModelScore(BaseModel):
    """How one model did over all replays."""

    name: str
    is_baseline: bool
    mae: float
    rmse: float
    wape: float
    mase: float
    # In how many replays it beat repeating last season.
    folds_won: int


class Point(BaseModel):
    """A day in the past."""

    day: date
    value: float


class ForecastPoint(BaseModel):
    """A day ahead, with the range that should hold it four times out of five."""

    day: date
    value: float
    lower: float
    upper: float


class ForecastReport(BaseModel):
    """The forecast and everything needed to judge it."""

    params: ForecastParams
    data_cutoff: date
    folds: int
    first_test_day: date
    scores: list[ModelScore]
    benchmark: str
    chosen_model: str
    interval_target: float
    interval_measured: float
    history: list[Point]
    forecast: list[ForecastPoint]
    output_label: Literal["forecast_not_observed"] = "forecast_not_observed"


BENCHMARK = next(candidate for candidate in CANDIDATES if candidate.name == "Same as last season")


def _score(
    candidate: Candidate, predicted: np.ndarray, benchmark: np.ndarray, folds: list[Fold]
) -> ModelScore:
    """Compare the replays of one model with what happened."""
    actual = np.array([fold.actual for fold in folds])
    misses = np.abs(actual - predicted).mean(axis=1)
    benchmark_misses = np.abs(actual - benchmark).mean(axis=1)
    yardsticks = [accuracy.seasonal_naive_error(fold.past, SEASON_DAYS) for fold in folds]
    return ModelScore(
        name=candidate.name,
        is_baseline=candidate.is_baseline,
        mae=accuracy.mean_absolute_error(actual, predicted),
        rmse=accuracy.root_mean_squared_error(actual, predicted),
        wape=accuracy.weighted_percentage_error(actual, predicted),
        mase=float(np.mean(misses / yardsticks)),
        folds_won=int((misses < benchmark_misses).sum()),
    )


def choose_model(scores: list[ModelScore], folds: int) -> str:
    """Pick the smallest error among the models that win most replays against the benchmark.

    A complex model must earn its place: a simple one is kept unless the gain is clear.
    """
    proven = sorted((s for s in scores if s.folds_won > folds / 2), key=lambda s: s.mae)
    if not proven:
        return BENCHMARK.name
    best = proven[0]
    simple = next((score for score in proven if score.is_baseline), best)
    return best.name if best.mae <= simple.mae * (1 - MINIMUM_GAIN) else simple.name


def forecast_series(series: pd.Series, params: ForecastParams) -> ForecastReport:
    """Backtest all models on a daily series, then forecast with the chosen one."""
    values = series.to_numpy(dtype=float)
    horizon = params.horizon_days
    folds = list(split_folds(values, horizon, params.folds, MINIMUM_PAST_DAYS))
    if len(folds) < MINIMUM_FOLDS:
        raise DomainError("history_too_short", "There is too little history to test a forecast.")

    replays = {model.name: replay(model, folds, SEASON_DAYS) for model in CANDIDATES}
    benchmark = replays[BENCHMARK.name]
    scores = [_score(model, replays[model.name], benchmark, folds) for model in CANDIDATES]
    chosen = next(m for m in CANDIDATES if m.name == choose_model(scores, len(folds)))

    errors = np.array([fold.actual for fold in folds]) - replays[chosen.name]
    width = interval_width(errors, INTERVAL_COVERAGE)
    ahead = predict(chosen, values, SEASON_DAYS, horizon)
    days = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=horizon)
    return ForecastReport(
        params=params,
        data_cutoff=series.index[-1].date(),
        folds=len(folds),
        first_test_day=series.index[len(folds[0].past)].date(),
        scores=scores,
        benchmark=BENCHMARK.name,
        chosen_model=chosen.name,
        interval_target=INTERVAL_COVERAGE,
        interval_measured=measured_coverage(errors, INTERVAL_COVERAGE),
        history=[
            Point(day=day, value=value) for day, value in series.tail(HISTORY_SHOWN_DAYS).items()
        ],
        forecast=[
            ForecastPoint(day=day, value=value, lower=max(0, value - width), upper=value + width)
            for day, value in zip(days, ahead, strict=True)
        ],
    )


def run_forecast(session: Session, dataset: Dataset, params: ForecastParams) -> ForecastReport:
    """Forecast one target of a dataset. The last day is left out, as it may be cut short."""
    daily = daily_sales(session, dataset).set_index("day").iloc[:-1]
    return forecast_series(daily[params.target.value], params)
