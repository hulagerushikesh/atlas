"""The release gate's decisions (E6.3) and the answer_correct metric."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import release_gate as gate  # noqa: E402

from atlas.evaluation.metrics.answer_correct import AnswerCorrectMetric  # noqa: E402
from atlas.interfaces.llm import GenerationRequest  # noqa: E402

MODELS = {"OPENAI_PRIMARY_MODEL": "m1", "OPENAI_EMBEDDING_DIMENSIONS": "1536"}


def _record(**over: Any) -> dict[str, Any]:
    return {"commit": "abc1234def", "passed": True, "reasons": [], "models": dict(MODELS),
            "scores": {"answer_correct": 0.95}, **over}


def test_deploy_models_read_from_the_real_deploy_script() -> None:
    found = gate.deploy_models(gate.DEPLOY_SCRIPT.read_text())
    assert set(found) == set(gate.MODEL_KEYS)
    assert found["OPENAI_EMBEDDING_DIMENSIONS"].isdigit()


def test_deploy_models_stop_at_the_comma() -> None:
    text = '--set-env-vars "A=1,OPENAI_PRIMARY_MODEL=gemini-x,OPENAI_FALLBACK_MODEL=y,\\\n'
    assert gate.deploy_models(text) == {"OPENAI_PRIMARY_MODEL": "gemini-x",
                                        "OPENAI_FALLBACK_MODEL": "y"}


def test_verdict_passes_at_the_threshold_and_fails_below() -> None:
    assert gate.verdict({"answer_correct": 0.85}, []) == []
    assert gate.verdict({"answer_correct": 0.84}, []) == [
        "84% of questions answered correctly, below 85%"]
    assert gate.verdict({}, []) == ["answer_correct was not measured"]


def test_verdict_fails_on_a_drop_even_above_the_threshold() -> None:
    assert gate.verdict({"answer_correct": 0.97}, ["answer_correctness fell"]) == [
        "answer_correctness fell"]


def test_check_lets_a_covered_commit_deploy() -> None:
    assert gate.check(_record(), [], [], MODELS) == []


def test_check_refuses_without_a_record() -> None:
    assert "no release gate" in gate.check(None, [], [], MODELS)[0]


def test_check_refuses_a_failed_record() -> None:
    problems = gate.check(_record(passed=False, reasons=["70% answered"]), [], [], MODELS)
    assert problems == ["the last release gate failed: 70% answered"]


def test_check_refuses_when_answer_code_changed_or_is_uncommitted() -> None:
    problems = gate.check(_record(), ["src/atlas/orchestration/generator.py"],
                          ["src/atlas/config.py"], MODELS)
    assert "changed since the gate ran at abc1234" in problems[0]
    assert "uncommitted" in problems[1]


def test_check_refuses_when_the_deploy_switches_model() -> None:
    problems = gate.check(_record(), [], [], {**MODELS, "OPENAI_PRIMARY_MODEL": "m2"})
    assert problems == ["the deploy's model settings differ from the gated run: "
                        "OPENAI_PRIMARY_MODEL=m2"]


def test_the_release_set_has_forty_rows_each_gradable() -> None:
    data = json.loads(gate.DATASET.read_text())
    assert len(data["samples"]) == 40
    for s in data["samples"]:
        assert s["metadata"].get("key_facts") or s["metadata"].get("out_of_scope"), s["id"]


# ── answer_correct ───────────────────────────────────────────────────────────


class _Judge:
    def __init__(self, reply: str) -> None:
        self.reply, self.calls = reply, 0

    async def generate(self, request: GenerationRequest) -> Any:
        self.calls += 1
        return type("R", (), {"content": self.reply})()


async def _score(judge: _Judge, answer: str, docs: list[str] | None = None,
                 question: str = "q") -> Any:
    metric = AnswerCorrectMetric(judge, {"q": ["fact one", "fact two"]})  # type: ignore[arg-type]
    return await metric.score(question=question, ground_truth_answer="", generated_answer=answer,
                              retrieved_chunks=[], relevant_doc_ids=["d"] if docs is None else docs)


@pytest.mark.parametrize("verdicts,expected", [
    (["present", "present"], 1.0),
    (["present", "missing"], 0.0),
    (["present", "contradicted"], 0.0),
])
async def test_correct_only_when_every_key_fact_is_stated(verdicts: list[str],
                                                          expected: float) -> None:
    result = await _score(_Judge(json.dumps({"verdicts": verdicts})), "an answer [1]")
    assert result.score == expected and result.applicable


async def test_a_malformed_judge_reply_is_not_charged_to_the_pipeline() -> None:
    result = await _score(_Judge(json.dumps({"verdicts": ["present"]})), "an answer [1]")
    assert not result.applicable


async def test_refusals_are_scored_without_a_judge() -> None:
    from atlas.orchestration.generator import REFUSAL

    judge = _Judge("{}")
    assert (await _score(judge, REFUSAL, docs=[])).score == 1.0       # out of scope: right
    assert (await _score(judge, "It is 12 [1].", docs=[])).score == 0.0
    assert (await _score(judge, REFUSAL)).score == 0.0                # answerable: wrong
    assert judge.calls == 0


async def test_a_row_without_key_facts_is_inapplicable() -> None:
    result = await _score(_Judge("{}"), "an answer [1]", question="other")
    assert not result.applicable
