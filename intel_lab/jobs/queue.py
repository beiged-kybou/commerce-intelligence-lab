"""Puts runs in the queue, takes them out and records how they ended."""

import logging
import time
from datetime import timedelta
from typing import Any

from pydantic import BaseModel, ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, aliased

from intel_lab.core.errors import ConflictError, DomainError
from intel_lab.db.base import utc_now
from intel_lab.db.session import new_session
from intel_lab.ingestion.manifest import load_manifest
from intel_lab.jobs.kinds import KINDS
from intel_lab.models import Dataset, Run, RunStatus
from intel_lab.observability.metrics import RUN_DURATION, RUNS_FINISHED

QUEUE_LIMIT = 50
# The longest run takes under three minutes. Until then, an abandoned run holds up its dataset.
ABANDONED_AFTER = timedelta(minutes=10)
UNFINISHED = (RunStatus.QUEUED, RunStatus.RUNNING)

logger = logging.getLogger(__name__)


def _check_params(kind: str, params: dict[str, Any]) -> BaseModel:
    """Validate the settings of a run and fill in the defaults."""
    if kind not in KINDS:
        raise DomainError("kind_unknown", f"Choose one of: {', '.join(KINDS)}.")
    try:
        return KINDS[kind].params.model_validate(params)
    except ValidationError as error:
        problem = error.errors()[0]
        field = ".".join(str(part) for part in problem["loc"])
        raise DomainError("params_invalid", f"{field}: {problem['msg']}") from error


def enqueue(session: Session, kind: str, dataset_key: str, params: dict[str, Any]) -> Run:
    """Add a run to the queue."""
    load_manifest(dataset_key)
    checked = _check_params(kind, params)
    queued = select(func.count()).where(Run.status == RunStatus.QUEUED)
    if (session.scalar(queued) or 0) >= QUEUE_LIMIT:
        raise ConflictError("queue_full", "Too many runs are waiting. Try again later.")
    run = Run(kind=kind, dataset_key=dataset_key, params=checked.model_dump(mode="json"))
    session.add(run)
    session.flush()
    return run


def _claim_next() -> Run | None:
    """Mark the next run as running. Two workers never get the same one.

    A run waits for all earlier runs of its dataset, because analyses need the import before them.
    """
    earlier = aliased(Run)
    must_wait = (
        select(earlier.id)
        .where(
            earlier.dataset_key == Run.dataset_key,
            earlier.position < Run.position,
            earlier.status.in_(UNFINISHED),
        )
        .exists()
    )
    with new_session() as session, session.begin():
        run = session.scalar(
            select(Run)
            .where(Run.status == RunStatus.QUEUED, ~must_wait)
            .order_by(Run.position)
            .limit(1)
            .with_for_update(of=Run, skip_locked=True)
        )
        if run is not None:
            run.status = RunStatus.RUNNING
            run.started_at = utc_now()
        return run


def _finish(run_id: str, status: RunStatus, **outcome: Any) -> None:
    """Record how a run ended."""
    with new_session() as session, session.begin():
        session.execute(
            update(Run)
            .where(Run.id == run_id)
            .values(status=status, finished_at=utc_now(), **outcome)
        )


def _execute(run: Run) -> RunStatus:
    """Do the work in its own transaction, so that a failure leaves no half results."""
    try:
        with new_session() as session, session.begin():
            params = _check_params(run.kind, run.params)
            result = KINDS[run.kind].work(session, run.dataset_key, params)
            checksum = session.scalar(
                select(Dataset.file_sha256).where(Dataset.key == run.dataset_key)
            )
    except DomainError as error:
        _finish(run.id, RunStatus.FAILED, error=error.message)
        return RunStatus.FAILED
    except Exception as error:
        logger.exception("Run %s failed", run.id)
        _finish(run.id, RunStatus.FAILED, error=f"Unexpected problem: {type(error).__name__}")
        return RunStatus.FAILED
    _finish(
        run.id,
        RunStatus.SUCCEEDED,
        result=result.model_dump(mode="json"),
        data_sha256=checksum,
    )
    return RunStatus.SUCCEEDED


def run_next() -> bool:
    """Take one run from the queue and do it. Return False when none is waiting."""
    run = _claim_next()
    if run is None:
        return False
    started_at = time.perf_counter()
    status = _execute(run)
    seconds = time.perf_counter() - started_at
    RUNS_FINISHED.labels(run.kind, status).inc()
    RUN_DURATION.labels(run.kind).observe(seconds)
    logger.info("Run %s (%s) %s in %.1f s", run.id, run.kind, status, seconds)
    return True


def fail_abandoned_runs() -> None:
    """Close runs whose worker stopped before finishing them."""
    with new_session() as session, session.begin():
        kinds = session.scalars(
            update(Run)
            .where(Run.status == RunStatus.RUNNING, Run.started_at < utc_now() - ABANDONED_AFTER)
            .values(status=RunStatus.FAILED, error="The worker stopped.", finished_at=utc_now())
            .returning(Run.kind)
            .execution_options(synchronize_session=False)
        ).all()
    for kind in kinds:
        RUNS_FINISHED.labels(kind, RunStatus.FAILED).inc()


def count_unfinished(run_ids: list[str]) -> int:
    """Tell how many of these runs are still waiting or running."""
    unfinished = select(func.count()).where(Run.id.in_(run_ids), Run.status.in_(UNFINISHED))
    with new_session() as session:
        return session.scalar(unfinished) or 0


def prepare_run_counters() -> None:
    """Start every counter at zero. Prometheus cannot see the first step of a new counter."""
    for kind in KINDS:
        for status in (RunStatus.SUCCEEDED, RunStatus.FAILED):
            RUNS_FINISHED.labels(kind, status)
