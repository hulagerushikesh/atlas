"""Request tracing (E5.4): one id per request, joined to Cloud Run's trace."""

from __future__ import annotations

import pytest
import structlog
from fastapi.testclient import TestClient

from atlas.api.middleware.tracing import TRACE_FIELD, trace_field, trace_id
from atlas.logging import cloud_severity

TRACE = "105445aa7843bc8bf206b12000100000"


@pytest.mark.parametrize("headers,expected", [
    ({"x-cloud-trace-context": f"{TRACE}/1;o=1"}, TRACE),
    ({"x-cloud-trace-context": TRACE.upper()}, TRACE),
    ({"traceparent": f"00-{TRACE}-00f067aa0ba902b7-01"}, TRACE),
    ({"traceparent": "00-" + "0" * 32 + "-00f067aa0ba902b7-01"}, None),
    ({"x-cloud-trace-context": "not-a-trace"}, None),
    ({}, None),
])
def test_the_platforms_trace_id_is_read_from_either_header(
        headers: dict[str, str], expected: str | None) -> None:
    assert trace_id(headers) == expected


def test_the_trace_field_needs_both_the_trace_and_the_project() -> None:
    assert trace_field(TRACE, "p") == f"projects/p/traces/{TRACE}"
    assert trace_field(TRACE, None) is None and trace_field(None, "p") is None


def test_every_line_of_a_request_carries_its_id_and_trace(
        client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GOOGLE_CLOUD_PROJECT", "atlas-test")
    # The production processor that adds bound values to each line.
    with structlog.testing.capture_logs([structlog.contextvars.merge_contextvars]) as logs:
        r = client.post("/query", json={"query": "q"},
                        headers={"X-Cloud-Trace-Context": f"{TRACE}/1;o=1"})
    rid = r.headers["X-Request-ID"]
    done = [e for e in logs if e.get("event") in ("query_complete", "request_complete")]
    assert len(done) == 2
    for e in done:
        assert e["request_id"] == rid
        assert e[TRACE_FIELD] == f"projects/atlas-test/traces/{TRACE}"


def test_without_a_project_no_trace_field_is_written(client: TestClient,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GOOGLE_CLOUD_PROJECT", raising=False)
    with structlog.testing.capture_logs([structlog.contextvars.merge_contextvars]) as logs:
        client.get("/health", headers={"X-Cloud-Trace-Context": TRACE})
    assert all(TRACE_FIELD not in e for e in logs)


@pytest.mark.parametrize("level,severity", [
    ("info", "INFO"), ("warning", "WARNING"), ("warn", "WARNING"), ("error", "ERROR")])
def test_cloud_logging_is_told_the_severity(level: str, severity: str) -> None:
    assert cloud_severity(None, "", {"level": level})["severity"] == severity
