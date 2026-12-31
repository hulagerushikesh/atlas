"""The coverage note on /query: absent when off, beside the verdict when on."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from atlas.api.namespaces import NamespaceRegistry, SharedComponents
from atlas.api.schemas import QueryResponse
from atlas.config import (
    GeneratorConfig,
    OpenAIConfig,
    RerankerConfig,
    RetrievalConfig,
    Settings,
)
from atlas.orchestration.coverage import CoverageChecker, CoverageResult
from atlas.orchestration.llm import OpenAILLMProvider
from tests.unit.api.test_stream_cache import _entries, _stream, eager_spawn

__all__ = ["eager_spawn"]

_FIELDS = {"coverage_score", "coverage_missing", "coverage_partial"}


def _pipeline(client: TestClient) -> Any:
    return client.app.state.atlas.registry.get("default").pipeline


def _turn_on(client: TestClient) -> AsyncMock:
    checker = MagicMock()
    checker.check = AsyncMock(
        return_value=CoverageResult(score=0.5, missing=["the reason"], partial=["the unit"]))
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
        _pipeline(client).run.return_value.coverage = CoverageResult(
            0.5, ["the reason"], ["the unit"])

        body = client.post("/query", json={"query": "q"}).json()

        assert body["coverage_score"] == 0.5
        assert body["coverage_missing"] == ["the reason"]
        assert body["coverage_partial"] == ["the unit"]

    def test_a_stream_and_its_replay_carry_it_from_one_call(self, client: TestClient) -> None:
        check = _turn_on(client)

        live = _verdict(_stream(client)[0])
        replay = _verdict(_stream(client)[0])
        cached = client.post("/query", json={"query": "q"}).json()

        for seen in (live, replay, cached):
            assert seen["coverage_score"] == 0.5
            assert seen["coverage_missing"] == ["the reason"]
            assert seen["coverage_partial"] == ["the unit"]
        check.assert_awaited_once_with("q", "Hello world")

    def test_no_faithfulness_check_means_no_coverage_in_a_stream(
        self, client: TestClient
    ) -> None:
        check = _turn_on(client)
        _pipeline(client)._faithfulness.enabled = False

        _stream(client)

        check.assert_not_awaited()
        assert not _FIELDS & _entries(client)[0].keys()

    def test_a_failing_judge_does_not_break_the_stream(self, client: TestClient) -> None:
        llm = MagicMock()
        llm.generate = AsyncMock(side_effect=RuntimeError("boom"))
        _pipeline(client)._coverage = CoverageChecker(llm)

        events, _ = _stream(client)

        assert not [e for e in events if e["type"] == "error"]
        assert events[-1]["type"] == "[DONE]"
        assert _verdict(events)["is_faithful"] is True
        assert not _FIELDS & _verdict(events).keys()
        llm.generate.assert_awaited_once()

    @pytest.mark.parametrize("stream", [False, True])
    def test_the_judge_call_is_counted_in_token_usage(
        self, client: TestClient, stream: bool
    ) -> None:
        # The real provider, so the recording is the production code's own.
        provider = OpenAILLMProvider(OpenAIConfig(api_key="test", _env_file=None))
        reply = MagicMock(model="gpt-4o-mini")
        reply.choices = [MagicMock()]
        reply.choices[0].message.content = '{"asks": ["a"], "gives": ["no"]}'
        reply.usage = MagicMock(prompt_tokens=1000, completion_tokens=200, total_tokens=1200)
        provider._client = MagicMock()
        provider._client.chat.completions.create = AsyncMock(return_value=reply)
        checker = CoverageChecker(provider)
        pipeline = _pipeline(client)

        if stream:
            pipeline._coverage = checker
            _stream(client)
            usage = _entries(client)[0]["token_usage"]
            # The stream's own answer is estimated at a few characters a token.
            assert usage["prompt_tokens"] == 1000 + len("q") // 4
            assert usage["completion_tokens"] == 200 + len("Hello world") // 4
        else:
            result = pipeline.run.return_value

            async def _run(query: str) -> Any:
                result.coverage = await checker.check(query, "An answer.")
                return result

            pipeline.run = _run
            usage = client.post("/query", json={"query": "q"}).json()["token_usage"]
            assert (usage["prompt_tokens"], usage["completion_tokens"]) == (1000, 200)

    def test_an_out_of_scope_stream_is_never_measured(self, client: TestClient) -> None:
        check = _turn_on(client)
        _pipeline(client)._router.classify = AsyncMock(return_value="out_of_scope")

        _stream(client)

        check.assert_not_awaited()
        assert not _FIELDS & _entries(client)[0].keys()


def test_the_serialization_schema_keeps_the_fields() -> None:
    schema = QueryResponse.model_json_schema(mode="serialization")

    assert {"answer", "faithfulness_score"} | _FIELDS <= schema["properties"].keys()


@pytest.mark.parametrize("on", [False, True])
def test_the_setting_decides_whether_a_pipeline_gets_a_checker(on: bool) -> None:
    settings = Settings(
        _env_file=None,
        openai=OpenAIConfig(api_key="test", _env_file=None),
        generator=GeneratorConfig(coverage_note=on, _env_file=None),
        reranker=RerankerConfig(enabled=False, _env_file=None),
        retrieval=RetrievalConfig(keyword_store="qdrant", _env_file=None),
    )

    pipeline = NamespaceRegistry(SharedComponents(settings)).get("default").pipeline

    assert isinstance(pipeline._coverage, CoverageChecker) is on
