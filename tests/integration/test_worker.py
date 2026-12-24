"""What the worker does besides the runs themselves."""

from datetime import timedelta

from prometheus_client import REGISTRY
from sqlalchemy.orm import Session

from intel_lab.db.base import utc_now
from intel_lab.jobs.queue import ABANDONED_AFTER, fail_abandoned_runs, prepare_run_counters
from intel_lab.models import Run, RunStatus


def _failed_runs(kind: str) -> float | None:
    """Read the counter that the alert watches."""
    labels = {"kind": kind, "status": "failed"}
    return REGISTRY.get_sample_value("intel_lab_runs_finished_total", labels)


def test_abandoned_runs_fail_and_are_counted(session: Session) -> None:
    prepare_run_counters()
    before = _failed_runs("cohorts")
    assert before is not None
    long_ago = utc_now() - ABANDONED_AFTER - timedelta(minutes=1)
    run = Run(
        kind="cohorts",
        dataset_key="shop",
        params={},
        status=RunStatus.RUNNING,
        started_at=long_ago,
    )
    session.add(run)
    session.commit()

    fail_abandoned_runs()

    session.refresh(run)
    assert run.status == RunStatus.FAILED
    assert _failed_runs("cohorts") == before + 1
