"""The queue and history of background runs."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import BigInteger, Identity, String
from sqlalchemy.orm import Mapped, mapped_column

from intel_lab.db.base import Base, utc_now


class RunStatus(StrEnum):
    """Where a run stands."""

    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


def new_run_id() -> str:
    """Create an id such as ``run_1f0c...``."""
    return f"run_{uuid.uuid4().hex}"


class Run(Base):
    """One piece of work: what was asked, with which settings, and what came out."""

    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True, default=new_run_id)
    # Place in the queue. Times are no use here: two runs can be added in the same instant.
    position: Mapped[int] = mapped_column(BigInteger, Identity())
    kind: Mapped[str]
    dataset_key: Mapped[str] = mapped_column(index=True)
    params: Mapped[dict[str, Any]]
    status: Mapped[RunStatus] = mapped_column(String(20), default=RunStatus.QUEUED, index=True)
    # The checksum of the data used, so that a result can be traced to its source.
    data_sha256: Mapped[str | None]
    result: Mapped[dict[str, Any] | None]
    error: Mapped[str | None]
    created_at: Mapped[datetime] = mapped_column(default=utc_now)
    started_at: Mapped[datetime | None]
    finished_at: Mapped[datetime | None]
