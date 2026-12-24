"""Splits the customer base into groups that call for different treatment."""

import pandas as pd
from pydantic import BaseModel
from sqlalchemy.orm import Session

from intel_lab.analysis.clusters import ClusterReport, find_clusters
from intel_lab.analysis.rfm import assign_segments, customer_table
from intel_lab.models import Dataset


class Segment(BaseModel):
    """One group of customers. Shares are of all known customers and their sales."""

    name: str
    customers: int
    customer_share: float
    sales_share: float
    median_recency_days: float
    median_orders: float
    median_spend: float


class SegmentReport(BaseModel):
    """The segments, and what clustering finds without being told the rules."""

    customers: int
    segments: list[Segment]
    clusters: ClusterReport | None


def profile_segments(customers: pd.DataFrame) -> list[Segment]:
    """Summarise each segment, the one with the highest sales first."""
    table = customers.groupby(assign_segments(customers)).agg(
        customers=("spend", "size"),
        sales=("spend", "sum"),
        median_recency_days=("recency_days", "median"),
        median_orders=("orders", "median"),
        median_spend=("spend", "median"),
    )
    table["customer_share"] = table["customers"] / table["customers"].sum()
    table["sales_share"] = table["sales"] / table["sales"].sum()
    table = table.sort_values("sales", ascending=False).rename_axis("name").reset_index()
    return [Segment.model_validate(row) for row in table.to_dict("records")]


def analyse_segments(session: Session, dataset: Dataset) -> SegmentReport:
    """Build the customer segment report."""
    customers = customer_table(session, dataset)
    return SegmentReport(
        customers=len(customers),
        segments=profile_segments(customers),
        clusters=find_clusters(customers),
    )
