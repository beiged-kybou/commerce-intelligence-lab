"""Writes result files: JSON for the dashboard, Excel and CSV for people."""

import json
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from intel_lab.analysis.rfm import assign_segments, customer_table
from intel_lab.exports.snapshot import build_snapshot
from intel_lab.exports.workbook import build_workbook
from intel_lab.models import Dataset

DASHBOARD_DIRECTORY = Path("web/public/data")
# Not committed: these files describe single customers, though only by number.
REPORT_DIRECTORY = Path("reports/generated")
DECIMALS = 4


def round_numbers(value: Any) -> Any:
    """Shorten all decimals in nested data, to keep the download small."""
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {key: round_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [round_numbers(item) for item in value]
    return value


def _write_json(path: Path, content: Any) -> None:
    """Write compact JSON that ends with a line break."""
    text = json.dumps(round_numbers(content), separators=(",", ":"), ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def _write_reports(session: Session, dataset: Dataset, workbook: bytes) -> None:
    """Write the Excel workbook and the list of customers with their segments."""
    customers = customer_table(session, dataset)
    customers["segment"] = assign_segments(customers)
    customers["analysis_cutoff_date"] = dataset.last_order_date
    customers.to_csv(REPORT_DIRECTORY / f"{dataset.key}_customers.csv", index=False)
    (REPORT_DIRECTORY / f"{dataset.key}.xlsx").write_bytes(workbook)


def export_all(session: Session) -> list[Path]:
    """Write the files of every imported dataset and return the dashboard ones."""
    for directory in (DASHBOARD_DIRECTORY, REPORT_DIRECTORY):
        directory.mkdir(parents=True, exist_ok=True)
    written = []
    datasets = session.scalars(select(Dataset).order_by(Dataset.key.desc())).all()
    for dataset in datasets:
        snapshot = build_snapshot(session, dataset.key)
        _write_reports(session, dataset, build_workbook(snapshot))
        written.append(DASHBOARD_DIRECTORY / f"{dataset.key}.json")
        _write_json(written[-1], snapshot.model_dump(mode="json"))
    index = [{"key": dataset.key, "title": dataset.title} for dataset in datasets]
    _write_json(DASHBOARD_DIRECTORY / "index.json", index)
    return written
