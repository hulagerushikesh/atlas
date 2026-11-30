"""
Per-request tracing middleware.

Design rationale:
    Every log line emitted during a request carries a request_id so that all
    stages of the pipeline (routing, retrieval, grading, generation) can be
    correlated in a log aggregator without any plumbing in the business logic.

    We use structlog's contextvars integration: bind_contextvars() sets values
    in a thread-local (or asyncio-task-local) dict that structlog's
    merge_contextvars processor appends to every log record. This is the
    recommended pattern for async FastAPI applications — it doesn't require
    passing a logger or request object through every function call.

    Timing: we record X-Request-ID and X-Response-Time as response headers so
    clients and load balancers can correlate requests without log access. The
    header values are also emitted in the final structured log line so they
    appear in the aggregator alongside all stage-level logs for the request.

    The id is also put on `request.state.request_id`, where the audit record
    (atlas.api.audit) picks it up: an admin who sees a wrong or slow answer in
    Admin → Questions → Activity has the id that finds every log line for it.

    Cloud Run (E5.4): the platform sends a trace id with every request. When
    the project is known, each line also carries Cloud Logging's trace field,
    so Logs Explorer groups our lines under the platform's own request entry
    (status, latency, instance) without a tracing backend. The request id
    stays a uuid of our own: it is what callers quote, and it exists outside
    Cloud Run too.
"""

from __future__ import annotations

import os
import re
import time
import uuid
from typing import Any

import structlog
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = structlog.get_logger(__name__)

TRACE_FIELD = "logging.googleapis.com/trace"
_CLOUD_TRACE = re.compile(r"^([0-9a-fA-F]{32})(?:/|;|$)")         # X-Cloud-Trace-Context
_TRACEPARENT = re.compile(r"^[0-9a-f]{2}-([0-9a-f]{32})-[0-9a-f]{16}-[0-9a-f]{2}$")


def trace_id(headers: Any) -> str | None:
    """The platform's trace id from a request's headers, or None."""
    m = _TRACEPARENT.match(headers.get("traceparent") or "") or _CLOUD_TRACE.match(
        headers.get("x-cloud-trace-context") or "")
    if m is None or set(m.group(1)) == {"0"}:
        return None
    return m.group(1).lower()


def trace_field(trace: str | None, project: str | None) -> str | None:
    """Cloud Logging's trace value, or None when either half is unknown."""
    return f"projects/{project}/traces/{trace}" if trace and project else None


class TracingMiddleware(BaseHTTPMiddleware):
    """Attach request_id and timing to every request; emit a completion log."""

    async def dispatch(self, request: Request, call_next: object) -> Response:
        request_id = str(uuid.uuid4())
        start = time.perf_counter()
        request.state.request_id = request_id

        bound = {"request_id": request_id, "method": request.method,
                 "path": request.url.path}
        # Read per request rather than at import: the deploy sets it, tests do not.
        trace = trace_field(trace_id(request.headers), os.environ.get("GOOGLE_CLOUD_PROJECT"))
        if trace:
            bound[TRACE_FIELD] = trace
        # Bind to structlog context — visible in ALL log lines for this request
        structlog.contextvars.bind_contextvars(**bound)

        try:
            response: Response = await call_next(request)  # type: ignore[operator]
        except Exception:
            structlog.contextvars.unbind_contextvars(*bound)
            raise

        duration_ms = (time.perf_counter() - start) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{duration_ms:.1f}"

        logger.info(
            "request_complete",
            status_code=response.status_code,
            duration_ms=round(duration_ms, 1),
        )
        structlog.contextvars.unbind_contextvars(*bound)
        return response
