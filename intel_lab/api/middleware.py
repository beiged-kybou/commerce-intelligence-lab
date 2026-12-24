"""Gives every request an id and measures it."""

import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from intel_lab.core.logging import request_id_var
from intel_lab.observability.metrics import HTTP_DURATION, HTTP_REQUESTS

UNMATCHED_ROUTE = "unmatched"


def _route_template(scope: Scope) -> str:
    """Return the route pattern, not the real path, to keep the metrics few."""
    return getattr(scope.get("route"), "path", UNMATCHED_ROUTE)


class RequestContextMiddleware:
    """Wraps the application to add the id header and record timings."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        """Serve one request while timing it."""
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        request_id = f"req_{uuid.uuid4().hex[:16]}"
        request_id_var.set(request_id)
        started_at = time.perf_counter()
        status = 500

        async def send_with_id(message: Message) -> None:
            """Add the id header and remember the status code."""
            nonlocal status
            if message["type"] == "http.response.start":
                status = message["status"]
                MutableHeaders(scope=message)["x-request-id"] = request_id
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            route = _route_template(scope)
            HTTP_REQUESTS.labels(scope["method"], route, status).inc()
            HTTP_DURATION.labels(scope["method"], route).observe(time.perf_counter() - started_at)
