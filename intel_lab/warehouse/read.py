"""Reads warehouse data into tables for analysis."""

import calendar
from datetime import date, timedelta
from typing import Any

import pandas as pd
from sqlalchemy import text
from sqlalchemy.orm import Session

from intel_lab.models import Dataset

DAILY_SALES = """
SELECT day, week_start, month_start, weekday, orders, units,
       gross_sales::float, returns::float, net_sales::float
FROM reporting.daily_sales
WHERE dataset_key = :dataset_key
ORDER BY day
"""


def query(session: Session, sql: str, dataset: Dataset, **values: Any) -> pd.DataFrame:
    """Run a query about one dataset."""
    params = {"dataset_key": dataset.key} | values
    return pd.read_sql(text(sql), session.connection(), params=params)


def daily_sales(session: Session, dataset: Dataset) -> pd.DataFrame:
    """Return one row per calendar day, with days as real dates."""
    table = query(session, DAILY_SALES, dataset)
    for name in ("day", "week_start", "month_start"):
        table[name] = pd.to_datetime(table[name])
    return table


def _month_end(day: date) -> date:
    """Return the last day of a month."""
    return day.replace(day=calendar.monthrange(day.year, day.month)[1])


def complete_months(dataset: Dataset) -> list[date]:
    """List the months that the data covers from the first day to the last."""
    month = dataset.first_order_date.replace(day=1)
    if month < dataset.first_order_date:
        month = _month_end(month) + timedelta(days=1)
    months = []
    while _month_end(month) <= dataset.last_order_date:
        months.append(month)
        month = _month_end(month) + timedelta(days=1)
    return months
