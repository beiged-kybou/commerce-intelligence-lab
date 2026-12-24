"""Replays the past: forecast from an earlier day, then compare with what happened."""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

from intel_lab.forecasting.models import Candidate, predict

Values = np.ndarray


@dataclass(frozen=True)
class Fold:
    """One replay. ``past`` ends right before ``actual`` begins."""

    past: Values
    actual: Values


def split_folds(series: Values, horizon: int, folds: int, minimum_past: int) -> Iterator[Fold]:
    """Yield replays, oldest first. Test periods follow each other without overlap."""
    for steps_back in range(folds, 0, -1):
        origin = len(series) - steps_back * horizon
        if origin >= minimum_past:
            yield Fold(past=series[:origin], actual=series[origin : origin + horizon])


def replay(candidate: Candidate, folds: list[Fold], season: int) -> Values:
    """Forecast every fold with one model. Rows are folds, columns are steps ahead."""
    return np.array([predict(candidate, fold.past, season, len(fold.actual)) for fold in folds])


def interval_width(errors: Values, coverage: float) -> float:
    """Return the distance that held this share of past errors."""
    return float(np.quantile(np.abs(errors), coverage))


def measured_coverage(errors: Values, coverage: float) -> float:
    """Check the interval honestly: set its width without a fold, then test on that fold."""
    hits = [
        np.abs(errors[fold]) <= interval_width(np.delete(errors, fold, axis=0), coverage)
        for fold in range(len(errors))
    ]
    return float(np.mean(hits))
