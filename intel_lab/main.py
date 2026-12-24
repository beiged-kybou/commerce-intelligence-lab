"""Builds the web application: the API and, once built, the dashboard.

Run locally with: ``uvicorn intel_lab.main:app --port 8001``
"""

from pathlib import Path

from fastapi import FastAPI
from prometheus_client import REGISTRY

from intel_lab.api import context, datasets, health, runs
from intel_lab.api.errors import register_error_handlers
from intel_lab.api.middleware import RequestContextMiddleware
from intel_lab.core.config import get_settings
from intel_lab.core.logging import configure_logging
from intel_lab.observability.database_collector import DatabaseCollector

# The built dashboard. Absent during backend tests and `npm run dev`.
WEB_BUILD_DIRECTORY = Path("web/dist")


def create_app() -> FastAPI:
    """Assemble routes, error handling, metrics and middleware."""
    configure_logging(get_settings().log_level)
    app = FastAPI(title="Commerce Intelligence Lab API", version="1.0.0")
    app.add_middleware(RequestContextMiddleware)
    register_error_handlers(app)
    app.include_router(health.router)
    for module in (datasets, context, runs):
        app.include_router(module.router, prefix="/api/v1")
    REGISTRY.register(DatabaseCollector())
    return app


app = create_app()
if WEB_BUILD_DIRECTORY.is_dir():
    app.frontend("/", directory=str(WEB_BUILD_DIRECTORY), fallback="index.html")
