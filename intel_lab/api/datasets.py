"""Imported datasets and their results."""

from typing import Any

from fastapi import APIRouter, Response
from sqlalchemy import select

from intel_lab.api.dependencies import SessionDep
from intel_lab.api.envelope import Envelope, wrap
from intel_lab.exports.snapshot import DatasetInfo, Snapshot, build_snapshot
from intel_lab.exports.workbook import build_workbook
from intel_lab.models import Dataset

EXCEL_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.get("", response_model=Envelope[list[DatasetInfo]])
def list_datasets(session: SessionDep) -> dict[str, Any]:
    """List the imported datasets."""
    return wrap(session.scalars(select(Dataset).order_by(Dataset.key)).all())


@router.get("/{key}/snapshot", response_model=Envelope[Snapshot])
def read_snapshot(session: SessionDep, key: str) -> dict[str, Any]:
    """Return the latest results of a dataset."""
    return wrap(build_snapshot(session, key))


@router.get("/{key}/report.xlsx")
def download_report(session: SessionDep, key: str) -> Response:
    """Download the latest results as an Excel workbook."""
    headers = {"Content-Disposition": f'attachment; filename="{key}.xlsx"'}
    content = build_workbook(build_snapshot(session, key))
    return Response(content, media_type=EXCEL_TYPE, headers=headers)
