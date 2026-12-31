#!/usr/bin/env python3
"""
r2_judge.py — score a local writer's saved test-set answers with the same judges
the live runs used (steps E–F of docs/research/plan-preprint-jan-2027.md). PAID.

    python scripts/r2_judge.py --writer qwen2.5:3b --batch stepA --budget 15
    python scripts/r2_judge.py --writer qwen2.5:3b --batch stepB1 --budget 15 --spent 4.8
    python scripts/r2_judge.py --writer gemini --fixes 12 --batch stepA --budget 40 --spent 12

Nothing is generated again: a replay pipeline hands each judge the writer's saved
answer (eval_data/research/r2/test__<writer>.jsonl) and the passages it was given,
read from the local keyword index by chunk id. The judges, the dataset, the key
facts and the report format are exactly run_eval.py --research's, so r2_tables
reads the report beside Gemini's.

Batches are the registered id files (40 questions each). Before a batch starts,
``--spent`` (what earlier batches of this approval cost) plus the batch's
forecast must fit in ``--budget``; afterwards the report's measured cost is
printed for the next call.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

sys.path.insert(0, "src")
sys.path.insert(0, str(Path(__file__).parent))

import r2_study as study  # noqa: E402

BATCHES = {name: study.RESEARCH / f"drift_test_{name}.ids"
           for name in ("stepA", "stepB1", "stepB2")}
# Measured on 30 Dec 2026: the judges cost ₹0.12 a question (step-a-results.md).
JUDGE_INR_PER_QUESTION = 0.12
REPORTS_DIR = Path("eval_data/reports")


# ── pure decisions (tested) ───────────────────────────────────────────────────


def answers_sha(text: str) -> str:
    """What a judged report records about the answer file it scored."""
    return hashlib.sha256(text.encode()).hexdigest()


def fits_budget(spent_inr: float, questions: int, budget_inr: float,
                per_question: float = JUDGE_INR_PER_QUESTION, margin: float = 1.1) -> bool:
    """True when a batch's forecast, padded by *margin*, still fits the approval."""
    return spent_inr + questions * per_question * margin <= budget_inr


def replay_index(lines: list[str], writer: str,
                 fixes: str = "none") -> dict[str, dict[str, Any]]:
    """Saved answers by question text, checked: one writer, the pinned build (no
    digest for the serving model), the expected fixes, and passages from a live
    test report."""
    reports = {p.name for p in study.TEST_REPORTS}
    out: dict[str, dict[str, Any]] = {}
    for n, line in enumerate((x for x in lines if x.strip()), 1):
        r = json.loads(line)
        if r.get("model") != writer or r.get("digest") != study.WRITERS.get(writer):
            raise ValueError(f"line {n}: not the pinned {writer}")
        if r.get("fixes") != fixes or r.get("passages_from") not in reports:
            raise ValueError(f"line {n}: fixes or passages_from is not the registered run")
        if r["question"] in out:
            raise ValueError(f"line {n}: {r['id']} appears twice")
        out[r["question"]] = r
    return out


# ── running ──────────────────────────────────────────────────────────────────


class ReplayPipeline:
    """Duck-types RAGPipeline.run for EvalRunner: the saved answer, no model call."""

    def __init__(self, answers: dict[str, dict[str, Any]], index: dict[str, Any]) -> None:
        self._answers, self._index = answers, index

    async def run(self, query: str) -> SimpleNamespace:
        r = self._answers[query]
        return SimpleNamespace(answer=r["answer"], stage_ms={},
                               retrieved_chunks=[self._index[c] for c in r["chunk_ids"]])


def report_cost_inr(path: Path) -> float:
    from atlas.cost import USD_TO_INR, estimate_usage_cost
    from atlas.usage import ModelUsage

    usage = json.loads(path.read_text())["token_usage"]
    return float(estimate_usage_cost({m: ModelUsage(**u) for m, u in usage.items()})
                 * USD_TO_INR)


async def main(args: argparse.Namespace) -> int:
    import release_gate as gate
    import run_eval

    from atlas.config import get_settings
    from atlas.evaluation.dataset import load_dataset
    from atlas.evaluation.metrics.answer_correct import AnswerCorrectMetric
    from atlas.evaluation.reporter import save_report
    from atlas.evaluation.runner import EvalRunner
    from atlas.interfaces.evaluator import PipelineConfig
    from atlas.logging import configure_logging
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    if not study.frozen_ok(study.TEST_SET.read_bytes(), study.TEST_HASH.read_text()):
        print("Test set does not match its frozen hash; refusing to run.", file=sys.stderr)
        return 1
    settings = get_settings()
    differ = run_eval.live_settings_differ(
        settings, gate.deploy_models(gate.DEPLOY_SCRIPT.read_text()))
    if differ:
        print(f"Error: judge settings differ from the live site: {differ}", file=sys.stderr)
        return 1

    o = settings.openai
    # "gemini" is the serving model's own replay with the fixes on (step C).
    writer = o.primary_model if args.writer == study.GEMINI else args.writer
    if writer not in study.WRITERS and args.fixes == "none":
        print("Error: the serving model's fixes-off answers are the live reports.",
              file=sys.stderr)
        return 1
    path = study.out_path("test", writer, args.fixes)
    text = path.read_text()
    answers = replay_index(text.splitlines(), writer, args.fixes)
    wanted = run_eval.only_ids(BATCHES[args.batch].read_text())
    dataset, _ = load_dataset(study.TEST_SET)
    dataset = dataset.model_copy(update={"samples": [s for s in dataset.samples
                                                     if s.id in wanted]})
    missing = [s.id for s in dataset.samples if s.question not in answers]
    if missing or len(dataset.samples) != len(wanted):
        print(f"Error: no saved answer for {missing[:5]}", file=sys.stderr)
        return 1
    n = len(dataset.samples)
    if not fits_budget(args.spent, n, args.budget):
        print(f"Stop: ₹{args.spent:.2f} spent + ≈₹{n * JUDGE_INR_PER_QUESTION:.2f} for "
              f"{n} questions may pass the ₹{args.budget:.0f} approved.", file=sys.stderr)
        return 1

    metrics = run_eval._build_metrics(settings)
    metrics.append(AnswerCorrectMetric(OpenAILLMProvider(settings.openai),
                                       gate._key_facts(dataset)))
    tag = "" if args.fixes == "none" else f"-fix{args.fixes}"
    run_name = f"r2-judge-{writer.replace(':', '_')}{tag}-{args.batch}"
    config = PipelineConfig(
        name=run_name,
        description=(f"chat={writer} writer=local digest={study.WRITERS.get(writer, 'none')} "
                     f"judge={o.primary_model} keyword_store=qdrant fixes={args.fixes} "
                     f"answers={path.name} answers_sha={answers_sha(text)}"),
        overrides={})
    print(f"Judging {n} {writer} (fixes {args.fixes}) answers ({args.batch}), forecast "
          f"≈₹{n * JUDGE_INR_PER_QUESTION:.2f}…")
    result = await EvalRunner(pipeline=ReplayPipeline(answers, study._load_index()),
                              metrics=metrics, concurrency=4).run(dataset, config)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    report, _ = save_report(result, output_dir=REPORTS_DIR, run_name=f"{run_name}_{stamp}")
    cost = report_cost_inr(report)
    print(f"Report: {report}\nCost ≈₹{cost:.2f}; spent so far ≈₹{args.spent + cost:.2f} "
          f"of ₹{args.budget:.0f}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--writer", required=True, choices=sorted([*study.WRITERS, study.GEMINI]))
    parser.add_argument("--fixes", default="none", choices=sorted(study.FIXES))
    parser.add_argument("--batch", required=True, choices=sorted(BATCHES))
    parser.add_argument("--budget", type=float, required=True, help="₹ approved")
    parser.add_argument("--spent", type=float, default=0.0, help="₹ already spent of it")
    sys.exit(asyncio.run(main(parser.parse_args())))
