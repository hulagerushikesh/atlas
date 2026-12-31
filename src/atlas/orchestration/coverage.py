"""
Live coverage check: which parts of the question did the answer not give?

The faithfulness check cannot see an answer that leaves part of a question
out. This wraps the preprint's coverage metric so the product asks the judge
exactly what the research asked; the metric itself is not changed. Its result
carries the parts only inside a prose string, so the judge's reply is kept and
read again for the list. The signal is advisory: any failure is logged and
reported as no result, never as a failed answer.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import cast

import structlog

from atlas.interfaces.llm import (
    BaseLLMProvider,
    GenerationRequest,
    GenerationResponse,
)
from atlas.orchestration.llm import parse_json_response

logger = structlog.get_logger(__name__)


@dataclass
class CoverageResult:
    score: float  # share of the question's parts given; "partly" counts half
    missing: list[str]  # the parts not given at all
    partial: list[str]  # the parts given only partly


class _Recorder:
    """Passes one call through to the provider and keeps the reply."""

    def __init__(self, llm: BaseLLMProvider) -> None:
        self._llm = llm
        self.content = ""

    async def generate(self, request: GenerationRequest) -> GenerationResponse:
        response = await self._llm.generate(request)
        self.content = response.content
        return response


class CoverageChecker:
    def __init__(self, llm: BaseLLMProvider) -> None:
        self._llm = llm

    async def check(self, question: str, answer: str) -> CoverageResult | None:
        """None when there is nothing to measure (a refusal) or no usable verdict."""
        try:
            # Imported here so a server with the note off never loads the
            # evaluation package; inside the try so a failed import is just
            # another failed check.
            from atlas.evaluation.metrics.coverage import CoverageMetric  # noqa: PLC0415

            recorder = _Recorder(self._llm)
            metric = CoverageMetric(cast(BaseLLMProvider, recorder))
            verdict = await metric.score(question, "", answer, [], [])
            if not verdict.applicable:
                return None
            parsed = parse_json_response(recorder.content)
            parts = list(zip(parsed["asks"], parsed["gives"], strict=True))
            missing = [str(ask) for ask, given in parts if given == "no"]
            partial = [str(ask) for ask, given in parts if given == "partly"]
        except Exception as exc:  # noqa: BLE001 -- the answer must survive this
            logger.warning("coverage_check_failed", error=str(exc),
                           error_type=type(exc).__name__)
            return None
        return CoverageResult(score=verdict.score, missing=missing, partial=partial)
