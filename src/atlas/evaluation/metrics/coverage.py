"""
Coverage: does the answer give everything the question asks for? (preprint, H5)

Why this exists beside faithfulness:
    The faithfulness score checks that every claim the answer makes is
    supported by the passages. An answer that leaves out half of what was
    asked makes fewer claims, not unsupported ones, so it scores 1.0. The
    pilots found exactly that: every incomplete answer was "faithful".

What it measures:
    A judge first writes down the separate things the question asks for,
    then marks each one as given, partly given or not given by the answer,
    without judging whether the answer is true (the documents may describe a
    release newer than the judge knows). The score is the share given, with
    a partial counting half. It reads only the question and the answer: no
    reference answer and no key facts, so it is a signal a live system could
    compute, which is what H5 compares against the faithfulness score.

    The idea of scoring the share of a question's parts an answer addresses
    is Q-CARE's (Choi et al., COLM 2026, arXiv 2608.11238); the "asks /
    gives" wording is the answer-reuse fit check's (atlas.api.reuse).

    A refusal gives nothing and claims nothing, so, as for faithfulness, it
    is inapplicable rather than 0.0: H5 compares the two signals on answers.

Cost: one short judge call per answered row (question plus answer).
"""

from __future__ import annotations

import json

from atlas.evaluation.metrics.base import BaseMetric
from atlas.interfaces.evaluator import MetricScore
from atlas.interfaces.llm import BaseLLMProvider, GenerationRequest, Message
from atlas.interfaces.retriever import RetrievedChunk
from atlas.orchestration.generator import is_non_answer
from atlas.orchestration.llm import parse_json_response

_PROMPT = """\
You check whether an ANSWER gives everything a QUESTION asks for.

First list what the question asks for: each separate thing a complete answer \
must give (a value, a yes or no, a name, a step, a reason), one to five items, \
written from the question alone. Then, for each item, say whether the answer \
gives it:
- "yes": the answer gives it directly
- "partly": the answer gives part of it, or only something close to it
- "no": the answer does not give it

Do NOT judge whether the answer is true. It may describe software versions or \
features newer than anything you know. Judge only whether it gives what was asked.

Return valid JSON: {"asks": ["...", ...], "gives": ["yes|partly|no", ...]} \
with exactly one "gives" entry per "asks" item, in order."""

_CREDIT = {"yes": 1.0, "partly": 0.5, "no": 0.0}


def coverage_score(gives: list[str]) -> float | None:
    """Share of asked items given, a partial counting half; None if unusable."""
    if not gives or any(g not in _CREDIT for g in gives):
        return None
    return sum(_CREDIT[g] for g in gives) / len(gives)


class CoverageMetric(BaseMetric):
    """Share of what the question asks for that the answer gives (0.0 to 1.0)."""

    def __init__(self, llm: BaseLLMProvider) -> None:
        self._llm = llm

    @property
    def name(self) -> str:
        return "coverage"

    async def score(
        self,
        question: str,
        ground_truth_answer: str,
        generated_answer: str,
        retrieved_chunks: list[RetrievedChunk],
        relevant_doc_ids: list[str],
    ) -> MetricScore:
        if is_non_answer(generated_answer):
            return MetricScore(metric_name=self.name, score=0.0, applicable=False,
                               reasoning="A refusal gives nothing to measure.")
        response = await self._llm.generate(GenerationRequest(
            messages=[
                Message(role="system", content=_PROMPT),
                Message(role="user",
                        content=f"QUESTION:\n{question}\n\nANSWER:\n{generated_answer}"),
            ],
            temperature=0.0, max_tokens=400, json_mode=True,
        ))
        try:
            parsed = parse_json_response(response.content)
        except json.JSONDecodeError:
            parsed = {}
        asks = parsed.get("asks", []) if isinstance(parsed, dict) else []
        gives = parsed.get("gives", []) if isinstance(parsed, dict) else []
        ok = isinstance(asks, list) and isinstance(gives, list) and len(asks) == len(gives)
        value = coverage_score(gives) if ok else None
        if value is None:
            # The judge's malformed reply is not the answer's fault.
            return MetricScore(metric_name=self.name, score=0.0, applicable=False,
                               reasoning=f"Unusable judge reply: asks={asks!r} gives={gives!r}")
        listed = "; ".join(f"{a} ({g})" for a, g in zip(asks, gives, strict=True))
        return MetricScore(metric_name=self.name, score=value, reasoning=listed)
