"""Endpoints for machines: is it alive, is it ready, what are its metrics."""

from fastapi import APIRouter, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from sqlalchemy import text

from intel_lab.api.dependencies import SessionDep

router = APIRouter(tags=["health"])


@router.get("/health/live")
def live() -> dict[str, str]:
    """Confirm that the process answers."""
    return {"status": "ok"}


@router.get("/health/ready")
def ready(session: SessionDep) -> dict[str, str]:
    """Confirm that the database answers too."""
    session.execute(text("SELECT 1"))
    return {"status": "ok"}


@router.get("/metrics")
def metrics() -> Response:
    """Return all metrics in the Prometheus text format."""
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
