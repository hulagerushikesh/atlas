"""The live "may be incomplete" signal, with a stand-in model."""

from __future__ import annotations

import json
import sys
from unittest.mock import AsyncMock, MagicMock, patch

from atlas.config import GeneratorConfig
from atlas.interfaces.llm import GenerationResponse
from atlas.orchestration.coverage import CoverageChecker
from atlas.orchestration.generator import REFUSAL
from tests.unit.orchestration.test_pipeline import _pipeline

_REPLY = json.dumps({"asks": ["the limit", "the reason", "the unit"],
                     "gives": ["yes", "no", "partly"]})


def _llm(content: str = _REPLY) -> MagicMock:
    llm = MagicMock()
    llm.generate = AsyncMock(return_value=GenerationResponse(
        content=content, model_used="fake", prompt_tokens=1, completion_tokens=1,
        total_tokens=2))
    return llm


def test_off_by_default() -> None:
    assert GeneratorConfig(_env_file=None).coverage_note is False


async def test_note_off_leaves_the_result_without_coverage() -> None:
    result = await _pipeline().run("What is the limit and why?")

    assert result.coverage is None


async def test_note_on_makes_one_call_and_names_the_missing_parts() -> None:
    llm = _llm()
    pipeline = _pipeline()
    pipeline._coverage = CoverageChecker(llm)

    result = await pipeline.run("What is the limit and why?")

    assert llm.generate.await_count == 1
    assert result.coverage is not None
    assert result.coverage.score == 0.5
    assert result.coverage.missing == ["the reason"]
    assert result.coverage.partial == ["the unit"]
    assert "coverage" in result.stage_ms


async def test_no_faithfulness_check_means_no_coverage_call() -> None:
    llm = _llm()
    pipeline = _pipeline()
    pipeline._coverage = CoverageChecker(llm)
    pipeline._faithfulness.enabled = False

    result = await pipeline.run("What is the limit?")

    assert result.coverage is None
    llm.generate.assert_not_awaited()


async def test_a_failing_import_is_just_a_failed_check() -> None:
    with patch.dict(sys.modules, {"atlas.evaluation.metrics.coverage": None}):
        assert await CoverageChecker(_llm()).check("q", "An answer.") is None


async def test_a_refusal_is_not_measured_and_costs_nothing() -> None:
    llm = _llm()

    assert await CoverageChecker(llm).check("q", REFUSAL) is None
    llm.generate.assert_not_awaited()


async def test_an_unusable_reply_gives_no_result() -> None:
    assert await CoverageChecker(_llm("not json")).check("q", "An answer.") is None


async def test_a_failing_call_still_returns_the_answer() -> None:
    llm = MagicMock()
    llm.generate = AsyncMock(side_effect=RuntimeError("boom"))
    pipeline = _pipeline()
    pipeline._coverage = CoverageChecker(llm)

    result = await pipeline.run("What is the limit?")

    assert result.answer == "The answer [1]."
    assert result.coverage is None
