"""
Answer correct: did the answer say what the question needed? (E6.3)

Why this exists beside answer_correctness:
    answer_correctness decomposes the whole reference answer and scores the
    share of its facts the answer repeats. The references are deliberately
    thorough, so a right but short answer scores low: on 2026-11-29 the
    40-row release set measured 0.75 with no contradiction in any row, and
    "SELECT 2 * 3! returns 12" scored 0.17 because the reference also
    explains the precedence change. That number measures completeness. A
    release gate needs the other question: would a person asking this be
    told the right thing?

What it measures:
    Each row names its key facts (metadata.key_facts): the one to three
    things an answer must say to be right, written from the question rather
    than from the reference's detail. The judge marks each one present,
    missing or contradicted. A row scores 1.0 only when every key fact is
    present and none is contradicted, else 0.0, so the mean is the share of
    questions answered correctly.

    Out-of-scope rows score 1.0 when the pipeline refused, without a judge.
    A refusal on an answerable row scores 0.0. A row with no key facts is
    inapplicable, never guessed.

Cost: one short judge call per answered row (the prompt holds the answer and
a few facts), about a tenth of a run.
"""

from __future__ import annotations

from atlas.evaluation.metrics.base import BaseMetric
from atlas.interfaces.evaluator import MetricScore
from atlas.interfaces.llm import BaseLLMProvider, GenerationRequest, Message
from atlas.interfaces.retriever import RetrievedChunk
from atlas.orchestration.generator import is_non_answer
from atlas.orchestration.llm import parse_json_response

_JUDGE_PROMPT = """\
You are checking whether an answer states specific facts.

For each numbered KEY FACT, judge it against the ANSWER:
- "present": the answer states it, or something equivalent in other words
- "missing": the answer neither states nor denies it
- "contradicted": the answer states something incompatible with it

Extra correct material in the answer does not matter. Judge only the key facts.

Return valid JSON: {"verdicts": ["present|missing|contradicted", ...]}
with exactly one verdict per key fact, in order."""


class AnswerCorrectMetric(BaseMetric):
    """1.0 when the answer states every key fact and contradicts none."""

    def __init__(self, llm: BaseLLMProvider, key_facts: dict[str, list[str]]) -> None:
        # Keyed by question text: the metric interface carries no sample id.
        self._llm = llm
        self._key_facts = key_facts

    @property
    def name(self) -> str:
        return "answer_correct"

    async def score(
        self,
        question: str,
        ground_truth_answer: str,
        generated_answer: str,
        retrieved_chunks: list[RetrievedChunk],
        relevant_doc_ids: list[str],
    ) -> MetricScore:
        refused = is_non_answer(generated_answer)
        if not relevant_doc_ids:
            return MetricScore(
                metric_name=self.name, score=1.0 if refused else 0.0,
                reasoning="Out of scope: refused." if refused
                else "Out of scope: answered instead of refusing.",
            )
        facts = self._key_facts.get(question)
        if not facts:
            return MetricScore(metric_name=self.name, score=0.0, applicable=False,
                               reasoning="No key facts on this row.")
        if refused:
            return MetricScore(metric_name=self.name, score=0.0,
                               reasoning="Refused a question the documents answer.")

        listed = "\n".join(f"{i}. {f}" for i, f in enumerate(facts, 1))
        response = await self._llm.generate(GenerationRequest(
            messages=[
                Message(role="system", content=_JUDGE_PROMPT),
                Message(role="user", content=(
                    f"Question:\n{question}\n\nKEY FACTS:\n{listed}\n\n"
                    f"ANSWER:\n{generated_answer}")),
            ],
            temperature=0.0, max_tokens=512, json_mode=True,
        ))
        verdicts = parse_json_response(response.content).get("verdicts", [])
        if len(verdicts) != len(facts):
            # A malformed verdict list is the judge's failure; scoring it 0.0
            # would charge the pipeline for it.
            return MetricScore(metric_name=self.name, score=0.0, applicable=False,
                               reasoning=f"Judge returned {len(verdicts)} verdicts "
                                         f"for {len(facts)} key facts.")
        failed = [f"{f} ({v})" for f, v in zip(facts, verdicts, strict=True)
                  if v != "present"]
        return MetricScore(
            metric_name=self.name, score=0.0 if failed else 1.0,
            reasoning=("Not stated: " + "; ".join(failed)) if failed
            else f"All {len(facts)} key facts stated.",
        )
