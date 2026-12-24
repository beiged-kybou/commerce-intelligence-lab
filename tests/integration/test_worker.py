"""What the worker does besides the runs themselves."""

from datetime import timedelta

from prometheus_client import REGISTRY
from sqlalchemy.orm import Session

from intel_lab.db.base import utc_now
from intel_lab.jobs.queue import (
    ABANDONED_AFTER,
    enqueue,
    fail_abandoned_runs,
    prepare_run_counters,
    run_next,
)
from intel_lab.models import Run, RunStatus
from tests.shop import SHOP_KEY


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
        dataset_key=SHOP_KEY,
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


def test_analyses_wait_for_the_import_before_them(session: Session) -> None:
    first = enqueue(session, "import", SHOP_KEY, {})
    second = enqueue(session, "sales", SHOP_KEY, {})
    first.status, first.started_at = RunStatus.RUNNING, utc_now()
    session.commit()

    assert not run_next()

    first.status = RunStatus.SUCCEEDED
    session.commit()
    assert run_next()
    session.refresh(second)
    assert second.finished_at is not None
