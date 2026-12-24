"""Starting runs and following them."""

from datetime import datetime
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select

from intel_lab.api.dependencies import SessionDep, require_api_key
from intel_lab.api.envelope import Envelope, wrap
from intel_lab.core.errors import NotFoundError
from intel_lab.jobs.queue import enqueue
from intel_lab.models import Run, RunStatus

router = APIRouter(prefix="/runs", tags=["runs"])


class NewRun(BaseModel):
    """What to run. ``params`` depends on the kind; leave it out for the defaults."""

    kind: str
    dataset_key: str
    params: dict[str, Any] = {}


class RunSummary(BaseModel):
    """The state of a run."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    kind: str
    dataset_key: str
    params: dict[str, Any]
    status: RunStatus
    error: str | None
    created_at: datetime
    started_at: datetime | None
    finished_at: datetime | None


class RunDetail(RunSummary):
    """The state of a run together with its result."""

    data_sha256: str | None
    result: dict[str, Any] | None


@router.get("", response_model=Envelope[list[RunSummary]])
def list_runs(
    session: SessionDep, limit: Annotated[int, Query(ge=1, le=100)] = 25
) -> dict[str, Any]:
    """List the newest runs."""
    return wrap(session.scalars(select(Run).order_by(Run.created_at.desc()).limit(limit)).all())


@router.get("/{run_id}", response_model=Envelope[RunDetail])
def read_run(session: SessionDep, run_id: str) -> dict[str, Any]:
    """Return one run with its result."""
    run = session.get(Run, run_id)
    if run is None:
        raise NotFoundError("run_not_found", f"No run has the id {run_id}.")
    return wrap(run)


@router.post(
    "",
    response_model=Envelope[RunSummary],
    status_code=202,
    dependencies=[Depends(require_api_key)],
)
def start_run(session: SessionDep, body: NewRun) -> dict[str, Any]:
    """Put a run in the queue. The worker picks it up within a second or two."""
    return wrap(enqueue(session, body.kind, body.dataset_key, body.params))
