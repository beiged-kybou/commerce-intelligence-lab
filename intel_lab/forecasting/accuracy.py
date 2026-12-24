"""Measures of forecast error. Smaller is better for all of them."""

import numpy as np

Values = np.ndarray


def mean_absolute_error(actual: Values, predicted: Values) -> float:
    """Average size of the miss, in the unit of the series (MAE)."""
    return float(np.mean(np.abs(actual - predicted)))


def root_mean_squared_error(actual: Values, predicted: Values) -> float:
    """Like the average miss, but large misses weigh more (RMSE)."""
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def weighted_percentage_error(actual: Values, predicted: Values) -> float:
    """All misses as a share of all sales (WAPE). Single days without sales do no harm."""
    total = np.abs(actual).sum()
    return float(np.abs(actual - predicted).sum() / total) if total else float("nan")


def seasonal_naive_error(past: Values, season: int) -> float:
    """Average miss of repeating last season within the past: the yardstick of MASE."""
    return mean_absolute_error(past[season:], past[:-season])
