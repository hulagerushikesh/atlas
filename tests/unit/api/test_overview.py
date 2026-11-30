"""
E4.4: the admin overview — sources, members, usage and spend in one place.
"""

# ruff: noqa: F811 -- fixtures are imported, then used as arguments

from __future__ import annotations

import datetime as dt
from unittest.mock import AsyncMock

from atlas.api import overview
from tests.unit.api.test_audit import _entries, audited  # noqa: F401 -- fixture
from tests.unit.api.test_sheet_budget import _answering, _ask, _spend
from tests.unit.api.test_sign_in import (  # noqa: F401 -- pytest fixtures
    CONSOLE,
    Site,
    google_key,
    site,
)

DAYS = ["2026-11-28", "2026-11-29", "2026-11-30"]


def _ts(day: str, hour: int = 10) -> float:
    return dt.datetime.fromisoformat(f"{day}T{hour:02d}:00:00+00:00").timestamp()


def _e(action: str, day: str, sheet: str = "docs", who: str = "u1", status: int = 200,
       **detail: object) -> dict[str, object]:
    return {"action": action, "ts": _ts(day), "sheet": sheet, "status": status,
            "actor": {"id": who}, "detail": detail}


class TestCounting:
    def test_questions_are_counted_per_day_and_per_sheet(self) -> None:
        got = overview.summarise([
            _e("query", "2026-11-28"), _e("query", "2026-11-30", who="u2"),
            _e("mcp.search", "2026-11-30"), _e("query", "2026-11-30", sheet="hr"),
        ], DAYS)
        assert got["questions_by_day"] == [1, 0, 3]
        assert got["sheets"]["docs"]["questions_by_day"] == [1, 0, 2]
        assert got["sheets"]["docs"]["askers"] == 2
        assert got["active_people"] == 2

    def test_a_refused_question_is_not_an_answer(self) -> None:
        got = overview.summarise([_e("query", "2026-11-30", status=429)], DAYS)
        docs = got["sheets"]["docs"]
        assert docs["questions"] == 0 and docs["refused"] == 1 and got["active_people"] == 0

    def test_outcomes_and_the_window(self) -> None:
        got = overview.summarise([
            _e("unanswered", "2026-11-29"), _e("feedback", "2026-11-29", rating="down"),
            _e("feedback", "2026-11-29", rating="up"),
            _e("query", "2026-11-20"),                       # before the window
            _e("sign_in", "2026-11-30", sheet=""),            # not about a sheet
        ], DAYS)
        docs = got["sheets"]["docs"]
        assert docs["unanswered"] == 1 and docs["marked_down"] == 1 and docs["questions"] == 0

    def test_the_days_end_today_oldest_first(self) -> None:
        assert overview.day_list(dt.date(2026, 11, 30), 3) == DAYS


class TestTheRoute:
    def test_an_admin_sees_each_sheet_with_its_sources_usage_and_spend(
            self, audited: Site) -> None:
        state = audited.app.state.atlas
        state.registry.dense_chunk_count = AsyncMock(return_value=42)
        state.registry.get.return_value.sparse_index.sources.return_value = [{}, {}, {}]
        _answering(audited)
        admin = audited.sign_in("admin@acme.com")
        assert _ask(admin).status_code == 200
        _entries(audited)                       # write the pending audit entries
        _spend(audited, 3.5)

        r = admin.get("/org/overview?days=7")
        assert r.status_code == 200, r.text
        body = r.json()
        assert len(body["days"]) == 7 and body["people"]["members"] >= 1
        assert body["people"]["active"] == 1 and body["questions_by_day"][-1] == 1
        rows = {s["sheet"]: s for s in body["sheets"]}
        assert set(rows) == {"docs", "hr"}            # this organisation's sheets only
        docs = rows["docs"]
        assert docs["questions"] == 1 and docs["askers"] == 1
        assert docs["documents"] == 3 and docs["passages"] == 42
        assert docs["spend_by_day_inr"][-1] == 3.5 and docs["spent_today_inr"] == 3.5
        assert rows["hr"]["questions"] == 0 and body["truncated"] is False

    def test_admins_only_and_a_bounded_period(self, site: Site) -> None:
        assert site.sign_in("reader@gmail.com").get("/org/overview").status_code == 403
        admin = site.sign_in("admin@acme.com")
        assert admin.get("/org/overview?days=0").status_code == 422
        assert admin.get("/org/overview?days=32").status_code == 422

    def test_an_index_that_cannot_be_read_leaves_blanks_not_an_error(self, site: Site) -> None:
        state = site.app.state.atlas
        state.registry.dense_chunk_count = AsyncMock(side_effect=RuntimeError("qdrant down"))
        state.registry.get.side_effect = RuntimeError("no index")
        body = site.sign_in("admin@acme.com").get("/org/overview").json()
        assert all(s["passages"] is None and s["documents"] is None for s in body["sheets"])
