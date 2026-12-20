"""P1 self-serve: strangers on their own files (docs/p1-own-documents.md, B1).

Sign-in uses the same stand-in for Google as test_sign_in.py. Everything after
the signature check is the real code: placement, the personal organisation and
its one sheet, the self-serve total, the nested allowance, and the upload limits.
"""

from __future__ import annotations

import asyncio
import io
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import pypdf
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from atlas.api import auth, self_serve, sessions, sheet_budget, tenancy
from atlas.api.budget import SpendMeter
from atlas.api.middleware.auth_mw import APIKeyMiddleware
from atlas.api.routes import auth as auth_routes
from atlas.api.routes import org as org_routes
from atlas.api.routes import own_files as own_routes
from atlas.api.routes.query import _enforce_budget
from atlas.api.self_serve import SelfServeConfig
from atlas.api.tenancy import Invitation
from atlas.config import IngestConfig, get_settings
from atlas.cost import USD_TO_INR
from atlas.ingestion.indexer import IndexResult

from .test_sign_in import CONSOLE, SECRET, Key, token, verifier

OFF = SelfServeConfig()
ON = SelfServeConfig(enabled=True)


# ── pure decisions ───────────────────────────────────────────────────────────

class TestPages:
    def test_text_counts_three_thousand_characters_a_page(self) -> None:
        assert self_serve.estimate_pages("a.md", b"x" * 3000) == 1
        assert self_serve.estimate_pages("a.md", b"x" * 3001) == 2
        assert self_serve.estimate_pages("a.txt", b"") == 1

    def test_a_pdf_counts_its_pages(self) -> None:
        writer = pypdf.PdfWriter()
        for _ in range(3):
            writer.add_blank_page(width=72, height=72)
        buf = io.BytesIO()
        writer.write(buf)
        assert self_serve.estimate_pages("a.PDF", buf.getvalue()) == 3

    def test_an_unreadable_pdf_counts_one(self) -> None:
        assert self_serve.estimate_pages("a.pdf", b"not a pdf") == 1


class TestPlan:
    cfg = SelfServeConfig(max_files=2, max_pages=10, max_file_bytes=100)

    def test_pages_add_up_to_the_limit_and_no_further(self) -> None:
        plan = self_serve.plan_upload({}, [("a", 1, 6), ("b", 1, 5), ("c", 1, 4)], self.cfg)
        assert plan.accepted == ["a", "c"] and plan.files == {"a": 6, "c": 4}
        assert "10-page limit (6 used)" in plan.rejected[0][1]

    def test_the_file_count_is_per_sheet_not_per_upload(self) -> None:
        plan = self_serve.plan_upload({"a": 1, "b": 1}, [("c", 1, 1)], self.cfg)
        assert plan.accepted == [] and "already has its 2 files" in plan.rejected[0][1]

    def test_the_same_name_replaces_and_gives_its_pages_back(self) -> None:
        plan = self_serve.plan_upload({"a": 9, "b": 1}, [("a", 1, 9)], self.cfg)
        assert plan.accepted == ["a"] and plan.files == {"a": 9, "b": 1}

    def test_a_big_file_is_refused_by_size(self) -> None:
        plan = self_serve.plan_upload({}, [("a", 101, 1)], self.cfg)
        assert plan.accepted == [] and "MB limit" in plan.rejected[0][1]

    def test_one_upload_a_minute(self) -> None:
        assert self_serve.wait_seconds({"last_upload_at": 100.0}, ON, now=130.0) == 30
        assert self_serve.wait_seconds({"last_upload_at": 100.0}, ON, now=160.0) == 0
        assert self_serve.wait_seconds({}, ON, now=5.0) == 0


# ── the app ──────────────────────────────────────────────────────────────────

@dataclass
class Site:
    app: Any
    key: Key

    def sign_in(self, email: str) -> TestClient:
        c = TestClient(self.app, base_url="https://testserver")
        r = c.post("/auth/google", json={"credential": token(self.key, email)}, headers=CONSOLE)
        assert r.status_code == 200, r.text
        return c

    def refused(self, email: str) -> int:
        c = TestClient(self.app, base_url="https://testserver")
        return c.post("/auth/google", json={"credential": token(self.key, email)},
                      headers=CONSOLE).status_code


@pytest.fixture
def site(client: TestClient, tmp_path: Path, google_key: Key,
         monkeypatch: pytest.MonkeyPatch) -> Iterator[Site]:
    monkeypatch.setenv("ADMIN_SECRET", "s3cret")
    get_settings.cache_clear()
    asyncio.run(auth.configure_store("sqlite", sqlite_path=tmp_path / "k.db").init())
    auth._windows.clear()
    sheet_budget.reset()
    store = tenancy.get_tenancy()

    async def build() -> None:
        await store.create_org("Acme", "acme.com", org_id="org_a")
        await store.create_workspace("org_a", "docs")
        await store.put_invitation(Invitation(email="friend@gmail.com", org_id="org_a"))

    asyncio.run(build())
    app = client.app
    app.include_router(auth_routes.router)  # type: ignore[attr-defined]
    app.include_router(org_routes.router)  # type: ignore[attr-defined]
    app.include_router(own_routes.router)  # type: ignore[attr-defined]
    app.add_middleware(APIKeyMiddleware, enabled=True,  # type: ignore[attr-defined]
                       session_secret=SECRET)
    app.state.sign_in = sessions.SignIn(  # type: ignore[attr-defined]
        "test-client.apps.googleusercontent.com", SECRET, verifier(google_key))
    state = app.state.atlas  # type: ignore[attr-defined]
    state.ingest = IngestConfig(root=str(tmp_path))
    state.registry.list_namespaces = AsyncMock(return_value=[])
    done = IndexResult()
    done.documents_processed, done.chunks_indexed = 1, 2
    state.registry.get.return_value.indexer.index_directory = AsyncMock(return_value=done)
    state.registry.get.return_value.indexer.delete_document = AsyncMock(return_value=2)
    self_serve.configure(ON)
    yield Site(app, google_key)
    self_serve.configure(OFF)
    sheet_budget.reset()
    auth._windows.clear()
    get_settings.cache_clear()


@pytest.fixture(scope="module")
def google_key() -> Key:
    from .test_sign_in import _make_key
    return _make_key()


def _sheets(c: TestClient) -> list[str]:
    return [n["name"] for n in c.get("/namespaces").json()["namespaces"]]


def _personal_ws(c: TestClient) -> tenancy.Workspace:
    org = c.get("/auth/me").json()["org"]
    store = tenancy.get_tenancy()
    found = asyncio.run(store.list_workspaces(org["id"]))
    assert len(found) == 1
    return found[0]


class TestSignUp:
    def test_switch_off_refuses_a_stranger_as_before(self, site: Site) -> None:
        self_serve.configure(OFF)
        assert site.refused("stranger@gmail.com") == 403

    def test_a_stranger_gets_one_private_sheet(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        assert _sheets(ana) == [self_serve.SHEET_NAME]
        assert ana.get("/auth/me").json()["org"]["id"].startswith("orgp_")

    def test_two_strangers_never_see_each_other(self, site: Site) -> None:
        ana, bo = site.sign_in("ana@gmail.com"), site.sign_in("bo@gmail.com")
        a, b = _personal_ws(ana), _personal_ws(bo)
        assert a.id != b.id and a.org_id != b.org_id
        assert _sheets(ana) == _sheets(bo) == [self_serve.SHEET_NAME]
        assert "docs" not in _sheets(ana)

    def test_an_invited_person_still_joins_the_inviting_organisation(self, site: Site) -> None:
        friend = site.sign_in("friend@gmail.com")
        assert friend.get("/auth/me").json()["org"]["id"] == "org_a"

    def test_signing_in_again_does_not_make_a_second_sheet(self, site: Site) -> None:
        site.sign_in("ana@gmail.com")
        again = site.sign_in("ana@gmail.com")
        assert _sheets(again) == [self_serve.SHEET_NAME]
        assert asyncio.run(self_serve.sheet_count(tenancy.get_tenancy())) == 1

    def test_one_sheet_a_person(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        r = ana.post("/org/workspaces", json={"name": "second"}, headers=CONSOLE)
        assert r.status_code == 409 and r.json()["detail"]["code"] == "one_sheet_only"

    def test_when_full_sign_in_works_and_a_sheet_waits(self, site: Site) -> None:
        self_serve.configure(SelfServeConfig(enabled=True, max_sheets=1))
        site.sign_in("ana@gmail.com")
        bo = site.sign_in("bo@gmail.com")
        assert _sheets(bo) == []
        r = bo.post("/org/workspaces", json={"name": "x"}, headers=CONSOLE)
        assert r.status_code == 409 and r.json()["detail"]["code"] == "self_serve_full"


class TestAllowance:
    def test_person_inside_pool_inside_site_cap(self, site: Site) -> None:
        ws = _personal_ws(site.sign_in("ana@gmail.com"))
        top = SpendMeter(budget_usd=1.0)
        meter = asyncio.run(sheet_budget.meter_for(ws, top))
        assert meter.budget_usd == pytest.approx(ON.person_daily_inr / USD_TO_INR)
        assert meter.parent is not None and meter.parent.scope == sheet_budget.POOL_SCOPE
        assert meter.parent.budget_usd == pytest.approx(ON.pool_daily_inr / USD_TO_INR)
        assert meter.parent.parent is top

    def test_the_stranger_can_lower_but_never_lift_it(self, site: Site) -> None:
        ws = _personal_ws(site.sign_in("ana@gmail.com"))
        asyncio.run(sheet_budget.set_daily_inr(ws, 500.0, by="ana"))
        assert asyncio.run(sheet_budget.daily_inr(ws)) == ON.person_daily_inr
        asyncio.run(sheet_budget.set_daily_inr(ws, 1.0, by="ana"))
        assert asyncio.run(sheet_budget.daily_inr(ws)) == 1.0

    def test_refusals_say_which_allowance_ran_out(self, site: Site) -> None:
        ws = _personal_ws(site.sign_in("ana@gmail.com"))
        top = SpendMeter(budget_usd=10.0)
        meter = asyncio.run(sheet_budget.meter_for(ws, top))
        asyncio.run(meter.add(ON.person_daily_inr / USD_TO_INR))
        with pytest.raises(HTTPException) as own:
            asyncio.run(_enforce_budget(meter))
        assert own.value.detail["code"] == "allowance_cap"
        # Another person's sheet now meets the shared pool, with ₹3 of ₹5 left.
        bo = _personal_ws(site.sign_in("bo@gmail.com"))
        other = asyncio.run(sheet_budget.meter_for(bo, top))
        asyncio.run(other.add(1.0 / USD_TO_INR))
        third = asyncio.run(sheet_budget.meter_for(
            _personal_ws(site.sign_in("cy@gmail.com")), top))
        asyncio.run(third.add(1.9 / USD_TO_INR))   # pool now ₹4.90 of ₹5
        with pytest.raises(HTTPException) as pool:
            asyncio.run(_enforce_budget(other))
        assert pool.value.detail["code"] == "self_serve_cap"


class TestUploads:
    def _up(self, c: TestClient, *files: tuple[str, bytes]) -> Any:
        return c.post("/ingest/upload", data={"namespace": self_serve.SHEET_NAME},
                      files=[("files", (n, b, "text/markdown")) for n, b in files],
                      headers=CONSOLE)

    def test_pages_are_counted_and_files_over_the_limit_named(self, site: Site) -> None:
        self_serve.configure(SelfServeConfig(enabled=True, max_pages=3))
        ana = site.sign_in("ana@gmail.com")
        r = self._up(ana, ("a.md", b"x" * 6000), ("b.md", b"y" * 6000))
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["accepted"] == ["a.md"]
        assert "3-page limit (2 used)" in body["rejected"][0]["reason"]
        record = asyncio.run(self_serve.record_for(_personal_ws(ana)))
        assert record["files"] == {"a.md": 2}

    def test_one_upload_a_minute(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        assert self._up(ana, ("a.md", b"x")).status_code == 200
        r = self._up(ana, ("b.md", b"x"))
        assert r.status_code == 429 and r.json()["detail"]["code"] == "upload_too_soon"
        assert int(r.headers["Retry-After"]) > 0

    def test_deleting_a_file_gives_its_pages_back(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        ws = _personal_ws(ana)
        asyncio.run(self_serve.save(ws, {"workspace_id": ws.id, "files": {"a.md": 4},
                                         "last_upload_at": 0.0}))
        asyncio.run(self_serve.forget_file(ws, "a.md"))
        assert asyncio.run(self_serve.record_for(ws))["files"] == {}

    def test_an_organisation_sheet_keeps_its_own_limits(self, site: Site) -> None:
        friend = site.sign_in("friend@gmail.com")
        # The friend is a plain member with no role on 'docs': not found, as before.
        r = friend.post("/ingest/upload", data={"namespace": "docs"},
                        files=[("files", ("a.md", b"x", "text/markdown"))], headers=CONSOLE)
        assert r.status_code == 404


class TestOwnSheetRoutes:
    def test_config_says_self_serve_is_on(self, site: Site) -> None:
        c = TestClient(site.app, base_url="https://testserver")
        assert c.get("/auth/config").json()["self_serve"] is True
        self_serve.configure(OFF)
        assert c.get("/auth/config").json()["self_serve"] is False

    def test_a_stranger_sees_files_pages_limits_and_allowance(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        ws = _personal_ws(ana)
        asyncio.run(self_serve.save(ws, {"workspace_id": ws.id, "last_upload_at": 0.0,
                                         "files": {"b.md": 3, "a.pdf": 4}}))
        body = ana.get("/me/sheet").json()
        assert body["sheet"] == self_serve.SHEET_NAME and body["full"] is False
        assert body["files"] == [{"name": "a.pdf", "pages": 4}, {"name": "b.md", "pages": 3}]
        assert body["pages_used"] == 7
        assert body["limits"]["max_pages"] == ON.max_pages
        assert body["allowance"]["daily_inr"] == ON.person_daily_inr

    def test_a_person_with_no_room_is_told_it_is_full(self, site: Site) -> None:
        self_serve.configure(SelfServeConfig(enabled=True, max_sheets=0))
        body = site.sign_in("ana@gmail.com").get("/me/sheet").json()
        assert body["sheet"] is None and body["full"] is True

    def test_an_organisation_member_has_no_personal_sheet(self, site: Site) -> None:
        friend = site.sign_in("friend@gmail.com")
        assert friend.get("/me/sheet").status_code == 404
        r = friend.delete("/me/sheet/documents", headers=CONSOLE)
        assert r.status_code == 404

    def test_delete_everything_empties_the_sheet(self, site: Site) -> None:
        from unittest.mock import MagicMock

        from atlas.interfaces.document import document_id

        ana = site.sign_in("ana@gmail.com")
        ws = _personal_ws(ana)
        asyncio.run(self_serve.save(ws, {"workspace_id": ws.id, "last_upload_at": 0.0,
                                         "files": {"a.md": 2, "gone.md": 1}}))
        parts = site.app.state.atlas.registry.get.return_value
        parts.sparse_index.sources = MagicMock(return_value=[{"source": "a.md", "chunks": 2},
                                                            {"source": "b.md", "chunks": 1}])
        parts.indexer.delete_document = AsyncMock(return_value=2)
        r = ana.delete("/me/sheet/documents", headers=CONSOLE)
        assert r.status_code == 200, r.text
        assert r.json()["removed_files"] == 3
        asked = {c.args[0] for c in parts.indexer.delete_document.await_args_list}
        assert asked == {document_id(s) for s in ("a.md", "b.md", "gone.md")}
        assert asyncio.run(self_serve.record_for(ws))["files"] == {}


# ── B3: suggested questions ──────────────────────────────────────────────────

from atlas.api import suggestions  # noqa: E402
from atlas.interfaces.llm import GenerationRequest, GenerationResponse  # noqa: E402
from atlas.usage import UsageMeter  # noqa: E402


def _entry(source: str, text: str) -> dict[str, Any]:
    return {"chunk_id": f"{source}-{text[:4]}", "content": text, "metadata": {"source": source}}


class FakeKeywords:
    """The keyword index's search, over a fixed list, best first."""

    def __init__(self, entries: list[dict[str, Any]]) -> None:
        self.entries, self.queries = entries, []

    async def search_async(self, query: str, top_k: int) -> list[tuple[dict[str, Any], float]]:
        self.queries.append(query)
        return [(e, 1.0) for e in self.entries[:top_k]]


class FakeLLM:
    """Replies with fixed text and counts its tokens like the real provider."""

    def __init__(self, reply: str) -> None:
        self.reply, self.requests, self.usage = reply, [], UsageMeter()

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        self.requests.append(request)
        self.usage.record("gemini-3.1-flash-lite", prompt_tokens=1200, completion_tokens=60)
        return GenerationResponse(content=self.reply, model_used="gemini-3.1-flash-lite",
                                  prompt_tokens=1200, completion_tokens=60, total_tokens=1260)


GOOD = '{"questions": ["How long is the notice period?", "Who approves leave?", ' \
       '"What does the travel policy cover?"]}'


class TestSuggestionsPure:
    def test_only_question_shaped_distinct_lines_survive(self) -> None:
        got = suggestions.clean(["What is X?", "what is x?", "Not a question", "?", 7,
                                 "Who signs the contract?", "When is it due?", "Why so?"])
        assert got == ["What is X?", "Who signs the contract?", "When is it due?"]
        assert suggestions.clean("nope") == []

    def test_kept_questions_go_stale_when_the_files_change(self) -> None:
        record: dict[str, Any] = {"files": {"a.md": 2}}
        suggestions.keep(record, ["Who?"])
        assert suggestions.stored(record) == ["Who?"]
        record["files"]["b.md"] = 1
        assert suggestions.stored(record) == []
        empty = {"files": {}, "suggestions": {"for": "", "questions": ["x?"]}}
        assert suggestions.stored(empty) == []

    def test_the_sample_spreads_across_files(self) -> None:
        index = FakeKeywords([_entry("big.md", f"passage {i}") for i in range(10)]
                             + [_entry("small.md", "only one")])
        got = asyncio.run(suggestions.sample_passages(index, ["big.md", "small.md"]))
        assert [s for s, _ in got] == ["big.md", "small.md", "big.md"]
        assert "big" in index.queries[0] and " the " in index.queries[0]

    def test_a_bad_reply_gives_no_questions_and_no_error(self) -> None:
        passages = [("a.md", "text")]
        assert asyncio.run(suggestions.write_questions(FakeLLM("not json"), passages)) == []
        assert asyncio.run(suggestions.write_questions(FakeLLM(GOOD), [])) == []


class TestSuggestionsRoute:
    def _ready(self, site: Site,
               reply: str = GOOD) -> tuple[TestClient, tenancy.Workspace, FakeLLM]:
        ana = site.sign_in("ana@gmail.com")
        ws = _personal_ws(ana)
        asyncio.run(self_serve.save(ws, {"workspace_id": ws.id, "last_upload_at": 0.0,
                                         "files": {"policy.md": 3}}))
        state = site.app.state.atlas
        state.registry.get.return_value.sparse_index = FakeKeywords(
            [_entry("policy.md", "Leave is approved by your manager. Notice is 30 days.")])
        llm = FakeLLM(reply)
        state.registry.llm = llm
        return ana, ws, llm

    def test_three_questions_once_then_free_from_the_record(self, site: Site) -> None:
        ana, ws, llm = self._ready(site)
        r = ana.post("/me/sheet/suggestions", headers=CONSOLE)
        assert r.status_code == 200, r.text
        assert len(r.json()["suggestions"]) == 3
        assert ana.post("/me/sheet/suggestions", headers=CONSOLE).json() == r.json()
        assert len(llm.requests) == 1
        assert ana.get("/me/sheet").json()["suggestions"] == r.json()["suggestions"]
        # The passages reach the model; their instructions are content.
        assert "Leave is approved" in llm.requests[0].messages[1].content

    def test_the_call_is_charged_to_the_persons_allowance(self, site: Site) -> None:
        ana, ws, _ = self._ready(site)
        ana.post("/me/sheet/suggestions", headers=CONSOLE)
        assert ana.get("/me/sheet").json()["allowance"]["spent_today_inr"] > 0

    def test_a_used_up_allowance_refuses_politely(self, site: Site) -> None:
        ana, ws, llm = self._ready(site)
        meter = asyncio.run(sheet_budget.meter_for(ws, site.app.state.atlas.spend))
        asyncio.run(meter.add(ON.person_daily_inr / USD_TO_INR))
        r = ana.post("/me/sheet/suggestions", headers=CONSOLE)
        assert r.status_code == 429 and r.json()["detail"]["code"] == "allowance_cap"
        assert llm.requests == []

    def test_no_files_means_no_call(self, site: Site) -> None:
        ana = site.sign_in("ana@gmail.com")
        llm = FakeLLM(GOOD)
        site.app.state.atlas.registry.llm = llm
        assert ana.post("/me/sheet/suggestions", headers=CONSOLE).json() == {"suggestions": []}
        assert llm.requests == []

    def test_an_organisation_member_gets_none(self, site: Site) -> None:
        friend = site.sign_in("friend@gmail.com")
        assert friend.post("/me/sheet/suggestions", headers=CONSOLE).status_code == 404
