"""The coverage note on /query: absent when off, beside the verdict when on."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from atlas.orchestration.coverage import CoverageResult
from tests.unit.api.test_stream_cache import _entries, _stream, eager_spawn

__all__ = ["eager_spawn"]

_FIELDS = {"coverage_score", "coverage_missing"}


def _pipeline(client: TestClient) -> Any:
    return client.app.state.atlas.registry.get("default").pipeline


def _turn_on(client: TestClient) -> AsyncMock:
    checker = MagicMock()
    checker.check = AsyncMock(return_value=CoverageResult(score=0.5, missing=["the reason"]))
    _pipeline(client)._coverage = checker
    return checker.check


def _verdict(events: list[dict]) -> dict:
    [verdict] = [e for e in events if e["type"] == "verdict"]
    return verdict


class TestNoteOff:
    def test_the_response_has_no_coverage_fields(self, client: TestClient) -> None:
        body = client.post("/query", json={"query": "q"}).json()

        assert not _FIELDS & body.keys()

    def test_neither_the_stream_nor_the_cache_has_them(self, client: TestClient) -> None:
        events, _ = _stream(client)

        assert not _FIELDS & _verdict(events).keys()
        assert not _FIELDS & _entries(client)[0].keys()


class TestNoteOn:
    def test_the_response_carries_the_pipeline_result(self, client: TestClient) -> None:
        _pipeline(client).run.return_value.coverage = CoverageResult(0.5, ["the reason"])

        body = client.post("/query", json={"query": "q"}).json()

        assert body["coverage_score"] == 0.5
        assert body["coverage_missing"] == ["the reason"]

    def test_a_stream_and_its_replay_carry_it_from_one_call(self, client: TestClient) -> None:
        check = _turn_on(client)

        live = _verdict(_stream(client)[0])
        replay = _verdict(_stream(client)[0])
        cached = client.post("/query", json={"query": "q"}).json()

        for seen in (live, replay, cached):
            assert seen["coverage_score"] == 0.5
            assert seen["coverage_missing"] == ["the reason"]
        check.assert_awaited_once_with("q", "Hello world")

    def test_an_out_of_scope_stream_is_never_measured(self, client: TestClient) -> None:
        check = _turn_on(client)
        _pipeline(client)._router.classify = AsyncMock(return_value="out_of_scope")

        _stream(client)

        check.assert_not_awaited()
        assert not _FIELDS & _entries(client)[0].keys()
