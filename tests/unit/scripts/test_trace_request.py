"""scripts/trace_request.py: how one request's log lines are shown (E5.4)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import trace_request as tr  # noqa: E402


def test_slowest_names_the_step_with_the_most_time() -> None:
    assert tr.slowest({"routing": 300, "generation": 2100.4, "retrieval": 900}) == \
        "generation 2100 ms"
    assert tr.slowest({}) == "-" and tr.slowest(None) == "-"


def test_a_timeline_line_shows_the_steps_and_never_the_question() -> None:
    line = tr.timeline_line({
        "timestamp": "2026-11-29T06:12:12.640907Z", "severity": "INFO",
        "jsonPayload": {"event": "query_complete", "total_ms": 4100, "refused": False,
                        "query": "[withheld, 12 chars]",
                        "stage_ms": {"routing": 310.0, "generation": 2200.0}}})
    assert line.startswith("06:12:12.640  INFO  query_complete")
    assert "refused=False" in line and "steps: routing 310, generation 2200" in line
    assert "withheld" not in line


def test_a_recent_line_flags_what_went_wrong() -> None:
    line = tr.recent_line({"timestamp": "2026-11-29T06:12:12Z", "jsonPayload": {
        "request_id": "1a2b3c4d-0000", "total_ms": 4100, "refused": True, "faithful": False,
        "stage_ms": {"generation": 2200}}})
    assert "ref 1a2b3c4d" in line and "4.1 s" in line and "generation 2200 ms" in line
    assert line.endswith("refused unfaithful")
