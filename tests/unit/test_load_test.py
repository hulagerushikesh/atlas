"""E5.3: the load test's arithmetic, without a server."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import httpx
import pytest

_PATH = Path(__file__).resolve().parents[2] / "scripts" / "load_test.py"
_spec = importlib.util.spec_from_file_location("load_test", _PATH)
assert _spec and _spec.loader
lt = importlib.util.module_from_spec(_spec)
sys.modules["load_test"] = lt
_spec.loader.exec_module(lt)


def test_percentile_is_nearest_rank() -> None:
    values = [float(v) for v in range(1, 101)]
    assert lt.percentile(values, 50) == 50
    assert lt.percentile(values, 95) == 95
    assert lt.percentile(values, 99) == 99
    assert lt.percentile([], 95) == 0.0


def test_summary_counts_errors_and_cache_hits() -> None:
    rs = [lt.Result(200, 100.0, cached=True), lt.Result(200, 300.0),
          lt.Result(429, 5.0, error="429 sheet_cap"), lt.Result(0, 9.0, error="ReadTimeout")]
    s = lt.summarise("x", 2.0, rs, wall_s=2.0)
    assert (s.sent, s.ok, s.cached, s.achieved_rate) == (4, 2, 1, 1.0)
    assert s.errors == {"429 sheet_cap": 1, "ReadTimeout": 1}
    assert lt._budget_stop(rs) == "429 sheet_cap"
    assert lt._budget_stop([lt.Result(429, 1.0, error="429 Rate limit exceeded")]) == ""


def test_fresh_wordings_are_distinct_and_bounded() -> None:
    base = ["What is X?", "How do I Y?"]
    got = lt.fresh_questions(base, 12, seed=1)
    assert len(set(got)) == 12 and all(q not in base for q in got)
    with pytest.raises(ValueError):
        lt.fresh_questions(base, 13, seed=1)


async def test_open_loop_sends_on_schedule_and_stops_at_a_cap() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls > 3:
            return httpx.Response(429, json={"detail": {"code": "daily_cap"}})
        return httpx.Response(200, json={"cached": calls > 1})

    async with httpx.AsyncClient(base_url="http://t",
                                 transport=httpx.MockTransport(handler)) as c:
        s = await lt.open_loop(c, ["q"], rate=50, seconds=1, namespace="d", phase="p")
    assert s.ok == 3 and s.cached == 2
    assert s.stopped_early == "429 daily_cap" and s.sent < 50
