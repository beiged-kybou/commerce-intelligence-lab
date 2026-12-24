"""The forecasting models, from the simplest up. Each sees only the past it is given."""

import warnings
from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX

Values = np.ndarray
# A model takes past values, the season length and how many steps to look ahead.
Forecaster = Callable[[Values, int, int], Values]

MOVING_AVERAGE_SEASONS = 4


def naive(past: Values, season: int, horizon: int) -> Values:
    """Expect the last value to continue."""
    return np.repeat(past[-1], horizon)


def seasonal_naive(past: Values, season: int, horizon: int) -> Values:
    """Expect the last season to repeat."""
    return np.resize(past[-season:], horizon)


def seasonal_average(past: Values, season: int, horizon: int) -> Values:
    """Expect the average of the last few seasons, position by position."""
    seasons = min(MOVING_AVERAGE_SEASONS, len(past) // season)
    return np.resize(past[-seasons * season :].reshape(seasons, season).mean(axis=0), horizon)


def exponential_smoothing(past: Values, season: int, horizon: int) -> Values:
    """Follow level, a fading trend and the season, trusting recent values most (ETS)."""
    model = ExponentialSmoothing(
        past,
        trend="add",
        damped_trend=True,
        seasonal="add" if season > 1 else None,
        seasonal_periods=season if season > 1 else None,
        initialization_method="estimated",
    )
    return model.fit().forecast(horizon)


def sarima(past: Values, season: int, horizon: int) -> Values:
    """Learn from recent values, recent errors and the same day last season (ARIMA)."""
    seasonal_order = (0, 1, 1, season) if season > 1 else (0, 0, 0, 0)
    model = SARIMAX(past, order=(1, 0, 1), seasonal_order=seasonal_order, trend="c")
    return model.fit(disp=False).forecast(horizon)


@dataclass(frozen=True)
class Candidate:
    """A model that takes part in the comparison."""

    name: str
    forecast: Forecaster
    is_baseline: bool = False


CANDIDATES = [
    Candidate("Last value", naive, is_baseline=True),
    Candidate("Same as last season", seasonal_naive, is_baseline=True),
    Candidate("Average of last seasons", seasonal_average, is_baseline=True),
    Candidate("Exponential smoothing", exponential_smoothing),
    Candidate("Seasonal ARIMA", sarima),
]


def predict(candidate: Candidate, past: Values, season: int, horizon: int) -> Values:
    """Run a model. Sales cannot be negative, so lower values become zero.

    The models see values around 1. With large amounts their fitting stops early, at a slightly
    different point on every kind of computer.
    """
    scale = past.mean() or 1.0
    with warnings.catch_warnings():
        # The backtest judges poor fits; warnings about them would only fill the logs.
        warnings.simplefilter("ignore")
        return np.clip(candidate.forecast(past / scale, season, horizon), 0, None) * scale
