"""Coverage: the share of what a question asks for that the answer gives (preprint H5)."""

from __future__ import annotations

import json
from unittest.mock import AsyncMock

from atlas.evaluation.metrics import CoverageMetric
from atlas.evaluation.metrics.coverage import coverage_score
from atlas.interfaces.llm import GenerationResponse
from atlas.orchestration.generator import OUT_OF_SCOPE_MSG, REFUSAL


def _llm(content: str) -> AsyncMock:
    llm = AsyncMock()
    llm.generate = AsyncMock(return_value=GenerationResponse(
        content=content, model_used="judge", prompt_tokens=30, completion_tokens=20,
        total_tokens=50))
    return llm


def _reply(asks: list[str], gives: list[str]) -> str:
    return json.dumps({"asks": asks, "gives": gives})


def test_score_counts_a_partial_as_half() -> None:
    assert coverage_score(["yes", "yes"]) == 1.0
    assert coverage_score(["yes", "partly", "no", "no"]) == 0.375
    assert coverage_score([]) is None
    assert coverage_score(["yes", "maybe"]) is None


async def test_full_answer_scores_one() -> None:
    ms = await CoverageMetric(_llm(_reply(["the result"], ["yes"]))).score(
        "What does SELECT 2 * 3!; return?", "", "It returns 12 [1].", [], ["d"])
    assert ms.score == 1.0 and ms.applicable
    assert "the result (yes)" in ms.reasoning


async def test_answer_that_leaves_half_out_scores_half() -> None:
    reply = _reply(["whether it works", "how to enable it"], ["yes", "no"])
    ms = await CoverageMetric(_llm(reply)).score("q", "", "Yes, it works [1].", [], ["d"])
    assert ms.score == 0.5


async def test_the_judge_sees_only_question_and_answer() -> None:
    llm = _llm(_reply(["x"], ["yes"]))
    await CoverageMetric(llm).score("the question", "SECRET REFERENCE", "the answer", [], ["d"])
    sent = " ".join(m.content for m in llm.generate.call_args.args[0].messages)
    assert "the question" in sent and "the answer" in sent
    assert "SECRET REFERENCE" not in sent


async def test_refusals_are_inapplicable_and_cost_nothing() -> None:
    for refusal in (REFUSAL, OUT_OF_SCOPE_MSG):
        llm = _llm("{}")
        ms = await CoverageMetric(llm).score("q", "", refusal, [], ["d"])
        assert ms.applicable is False
        llm.generate.assert_not_called()


async def test_malformed_judge_replies_are_inapplicable() -> None:
    for bad in ("not json", "[]", _reply(["a", "b"], ["yes"]), _reply(["a"], ["perhaps"])):
        ms = await CoverageMetric(_llm(bad)).score("q", "", "an answer", [], ["d"])
        assert ms.applicable is False, bad


def test_name() -> None:
    assert CoverageMetric(AsyncMock()).name == "coverage"
