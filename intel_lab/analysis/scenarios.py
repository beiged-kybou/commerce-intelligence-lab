"""Plays through "what if" questions. Results are simulations, never observations."""

from datetime import date
from typing import Literal

import numpy as np
import pandas as pd
import yaml
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from intel_lab.core.config import get_settings
from intel_lab.core.errors import DomainError, NotFoundError
from intel_lab.models import Dataset
from intel_lab.warehouse.read import daily_sales

# Each simulated day repeats the same weekday from one of the last weeks, drawn by chance.
BASE_WEEKS = 8
SIMULATIONS = 2000


class Scenario(BaseModel):
    """The assumptions. They are inputs chosen by a person, not findings."""

    title: str = Field(min_length=3, max_length=80)
    rationale: str = Field(min_length=3, max_length=300)
    price_change: float = Field(default=0, ge=-0.9, le=1)
    demand_multiplier: float = Field(default=1, ge=0, le=5)
    available_share: float = Field(default=1, ge=0, le=1)
    duration_days: int = Field(default=7, ge=1, le=56)
    seed: int = 42


class Outcome(BaseModel):
    """Simulated gross sales. The range holds eight of ten simulations."""

    expected: float
    lower: float
    upper: float


class ScenarioReport(BaseModel):
    """A scenario next to business as usual."""

    scenario: Scenario
    base_from: date
    base_until: date
    base: Outcome
    simulated: Outcome
    change: float
    # Demand that would keep sales unchanged at the new price and availability.
    break_even_demand: float | None
    output_label: Literal["simulated_not_observed"] = "simulated_not_observed"


def load_scenario(key: str) -> Scenario:
    """Read one of the prepared scenarios."""
    known = {path.stem: path for path in get_settings().scenario_config_directory.glob("*.yaml")}
    if key not in known:
        raise NotFoundError("scenario_unknown", f"No scenario is configured with the key {key}.")
    return Scenario.model_validate(yaml.safe_load(known[key].read_text(encoding="utf-8")))


def draw_base_sales(recent: pd.DataFrame, scenario: Scenario) -> np.ndarray:
    """Simulate total sales of the period without the scenario, many times."""
    random = np.random.default_rng(scenario.seed)
    first_weekday = recent["day"].iloc[-1].isoweekday()
    totals = np.zeros(SIMULATIONS)
    for offset in range(scenario.duration_days):
        weekday = (first_weekday + offset) % 7 + 1
        past = recent.loc[recent["weekday"] == weekday, "gross_sales"].to_numpy()
        totals += random.choice(past, size=SIMULATIONS)
    return totals


def _outcome(totals: np.ndarray) -> Outcome:
    """Summarise many simulated totals."""
    lower, upper = np.quantile(totals, [0.1, 0.9])
    return Outcome(expected=totals.mean(), lower=lower, upper=upper)


def simulate(daily: pd.DataFrame, scenario: Scenario) -> ScenarioReport:
    """Apply the assumptions to simulated business as usual."""
    recent = daily.tail(BASE_WEEKS * 7)
    if len(recent) < BASE_WEEKS * 7:
        raise DomainError("history_too_short", f"A scenario needs {BASE_WEEKS} weeks of sales.")
    price_and_stock = (1 + scenario.price_change) * scenario.available_share
    effect = price_and_stock * scenario.demand_multiplier
    base = draw_base_sales(recent, scenario)
    return ScenarioReport(
        scenario=scenario,
        base_from=recent["day"].iloc[0].date(),
        base_until=recent["day"].iloc[-1].date(),
        base=_outcome(base),
        simulated=_outcome(base * effect),
        change=effect - 1,
        break_even_demand=1 / price_and_stock if price_and_stock else None,
    )


def run_scenario(session: Session, dataset: Dataset, scenario: Scenario) -> ScenarioReport:
    """Simulate a scenario. The last day is left out, as it may be cut short."""
    return simulate(daily_sales(session, dataset).iloc[:-1], scenario)
