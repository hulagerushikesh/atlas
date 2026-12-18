#!/usr/bin/env python3
"""
r1_pilot.py — the research pilot that decides whether R2 is worth its spend.

    python scripts/r1_pilot.py                    # run it (≈₹15), write the report
    python scripts/r1_pilot.py --summarise R      # free: re-read a stored report
    python scripts/r1_pilot.py --rescore R        # ≈₹0.5: re-judge stored answers

Pre-registered in docs/research/r0-analysis-plan.md, section 3. The 40 pilot
questions go through the live configuration and are judged with the release
gate's answer_correct. The trust signals R2 studies are only measurable where
answers are sometimes wrong, so the pilot passes when Atlas is wrong on 15-35%
of them. The release gate record is never touched.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, "src")
sys.path.insert(0, str(Path(__file__).parent))

DATASET = Path("eval_data/research/drift_pilot.json")
REPORTS = Path("eval_data/reports")
OUT = Path("eval_data/research/pilot_summary.json")
BAND = (0.15, 0.35)
# The benchmark's target mix (analysis plan §2), for the exploratory reweighted rate.
TARGET_MIX = {"changed": 0.4, "unchanged": 0.5, "unanswerable": 0.1}


# ── pure decisions (tested) ───────────────────────────────────────────────────


def wilson(wrong: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a proportion; (0, 1) when n is 0."""
    if n == 0:
        return (0.0, 1.0)
    p = wrong / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (max(0.0, centre - half), min(1.0, centre + half))


def summarise(rows: list[tuple[str, float | None]]) -> dict[str, Any]:
    """Error rates from (drift label, answer_correct) pairs; None = not scored."""
    scored = [(d, c) for d, c in rows if c is not None]
    strata: dict[str, dict[str, Any]] = {}
    for label in sorted({d for d, _ in scored}):
        got = [c for d, c in scored if d == label]
        wrong = sum(1 for c in got if c < 1.0)
        strata[label] = {"n": len(got), "wrong": wrong, "error": wrong / len(got),
                         "ci95": wilson(wrong, len(got))}
    wrong = sum(1 for _, c in scored if c < 1.0)
    n = len(scored)
    error = wrong / n if n else 0.0
    weights = {k: v for k, v in TARGET_MIX.items() if k in strata}
    total = sum(weights.values())
    reweighted = (sum(strata[k]["error"] * w for k, w in weights.items()) / total
                  if total else None)
    if n == 0:
        decision = "no scored rows"
    elif error < BAND[0]:
        decision = "too easy: add harder items or the cheaper model (S2), re-pilot once"
    elif error > BAND[1]:
        decision = "too many errors: check the labels before blaming the system"
    else:
        decision = "go: inside the 15-35% band"
    return {"n": n, "unscored": len(rows) - n, "wrong": wrong, "error": error,
            "ci95": wilson(wrong, n), "strata": strata,
            "reweighted_error_exploratory": reweighted, "band": BAND,
            "decision": decision}


def rows_from_report(report: dict[str, Any],
                     labels: dict[str, str]) -> list[tuple[str, float | None]]:
    rows = []
    for s in report["sample_results"]:
        score = next((m["score"] for m in s["metrics"]
                      if m["metric_name"] == "answer_correct" and m.get("applicable", True)), None)
        rows.append((labels[s["sample_id"]], score))
    return rows


# ── running ──────────────────────────────────────────────────────────────────


def _labels() -> dict[str, str]:
    data = json.loads(DATASET.read_text())
    return {s["id"]: s["metadata"]["drift"] for s in data["samples"]}


def _print(summary: dict[str, Any], report: str) -> None:
    lo, hi = summary["ci95"]
    print(f"\nPilot: {summary['wrong']} of {summary['n']} wrong = {summary['error']:.0%} "
          f"(95% {lo:.0%}-{hi:.0%}); unscored {summary['unscored']}")
    for k, v in summary["strata"].items():
        print(f"  {k:<12} {v['wrong']:>2} of {v['n']:>2} wrong = {v['error']:.0%}")
    rw = summary["reweighted_error_exploratory"]
    if rw is not None:
        print(f"  reweighted to the 40/50/10 mix (exploratory): {rw:.0%}")
    print(f"Decision: {summary['decision']}\nReport: {report}")


async def _rescore(report: Path) -> int:
    """Re-judge a stored report's answers against today's key facts (≈₹0.5)."""
    import release_gate as gate

    from atlas.config import get_settings
    from atlas.evaluation.dataset import load_dataset
    from atlas.evaluation.metrics.answer_correct import AnswerCorrectMetric
    from atlas.orchestration.llm import OpenAILLMProvider

    dataset, _ = load_dataset(DATASET, None, strict=True)
    rows = {s.id: s for s in dataset.samples}
    metric = AnswerCorrectMetric(OpenAILLMProvider(get_settings().openai), gate._key_facts(dataset))
    stored = json.loads(report.read_text())
    scored = await asyncio.gather(*(
        metric.score(question=s["question"], ground_truth_answer="",
                     generated_answer=s["generated_answer"], retrieved_chunks=[],
                     relevant_doc_ids=rows[s["sample_id"]].relevant_doc_ids)
        for s in stored["sample_results"]))
    labels = _labels()
    pairs = [(labels[s["sample_id"]], m.score if m.applicable else None)
             for s, m in zip(stored["sample_results"], scored, strict=True)]
    for s, m in zip(stored["sample_results"], scored, strict=True):
        if m.score < 1.0:
            print(f"{s['sample_id']}: {m.reasoning}")
    summary = summarise(pairs)
    OUT.write_text(json.dumps({"report": str(report), "rescored": True,
                               "wrong_ids": [s["sample_id"] for s, m in
                                             zip(stored["sample_results"], scored, strict=True)
                                             if m.score < 1.0],
                               **summary}, indent=1) + "\n")
    _print(summary, str(report))
    return 0


def _summarise(report: Path) -> int:
    summary = summarise(rows_from_report(json.loads(report.read_text()), _labels()))
    _print(summary, str(report))
    return 0


async def _run() -> int:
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
    settings = get_settings()
    wanted = gate.deploy_models(gate.DEPLOY_SCRIPT.read_text())
    local = {
        "OPENAI_PRIMARY_MODEL": settings.openai.primary_model,
        "OPENAI_FALLBACK_MODEL": settings.openai.fallback_model,
        "OPENAI_EMBEDDING_MODEL": settings.openai.embedding_model,
        "OPENAI_EMBEDDING_DIMENSIONS": str(settings.openai.embedding_dimensions),
        "ROUTER_DOMAIN_NAMESPACE": settings.router.domain_namespace,
        "RETRIEVAL_KEYWORD_STORE": settings.retrieval.keyword_store,
    }
    differ = {k: (local[k], v) for k, v in wanted.items() if local.get(k) != v}
    if differ:
        print(f"Local settings differ from production: {differ}", file=sys.stderr)
        return 1
    dataset, _ = load_dataset(DATASET, None, strict=True)
    metrics = run_eval._build_metrics(settings) + [
        AnswerCorrectMetric(OpenAILLMProvider(settings.openai), gate._key_facts(dataset))]
    runner = EvalRunner(pipeline=run_eval._build_pipeline(settings, gate.NAMESPACE),
                        metrics=metrics, concurrency=4)
    commit = gate._git("rev-parse", "HEAD").strip()
    name = DATASET.stem.replace("drift_", "r1-")
    print(f"{name}: {len(dataset.samples)} questions at {commit[:7]} (≈₹15)…")
    result = await runner.run(dataset, PipelineConfig(name=name,
                                                      description=f"commit={commit[:7]}"))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    paths = save_report(result, output_dir=REPORTS, run_name=f"{name}_{stamp}")
    report = next(p for p in paths if p.suffix == ".json")
    summary = summarise(rows_from_report(json.loads(report.read_text()), _labels()))
    OUT.write_text(json.dumps({"commit": commit, "report": str(report),
                               "models": wanted, **summary}, indent=1) + "\n")
    _print(summary, str(report))
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--summarise", type=Path)
    mode.add_argument("--rescore", type=Path)
    parser.add_argument("--repilot", action="store_true",
                        help="use the D14 re-pilot set (registered: one re-pilot only)")
    args = parser.parse_args()
    if args.repilot:
        DATASET = Path("eval_data/research/drift_repilot.json")
        OUT = Path("eval_data/research/repilot_summary.json")
    if args.summarise:
        sys.exit(_summarise(args.summarise))
    sys.exit(asyncio.run(_rescore(args.rescore) if args.rescore else _run()))
