#!/usr/bin/env python3
"""
release_gate.py — the 40-question check a release must pass (E6.3).

    python scripts/release_gate.py              # run it (≈₹15), write the record
    python scripts/release_gate.py --check      # free: may this commit deploy?
    python scripts/release_gate.py --rescore R  # re-judge a stored report (≈₹0.5)

A run sends eval_data/duckdb_release.json through the same pipeline the live
site uses (demo sheet, production models) and passes when:

  * at least 85% of questions are answered correctly (answer_correct: every
    key fact stated, none contradicted; out-of-scope rows refused), and
  * neither answer_correct nor answer_correctness fell against the last
    passing run by more than rerun noise (the comparator's floor plus a
    paired test).

The result goes to eval_data/release_gate.json with the commit it measured.
scripts/deploy_gcp.sh runs --check, which refuses a deploy when that record
failed, or when code that shapes answers, or the models the deploy sets,
changed since the commit it measured. Everything else deploys freely, so the
₹15 is spent only when answers could have changed.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, "src")
sys.path.insert(0, str(Path(__file__).parent))

DATASET = Path("eval_data/duckdb_release.json")
RECORD = Path("eval_data/release_gate.json")
REPORTS = Path("eval_data/reports")
DEPLOY_SCRIPT = Path("scripts/deploy_gcp.sh")
NAMESPACE = "duckdb"
THRESHOLD = 0.85
GATED = ("answer_correct", "answer_correctness")

# What can change an answer. A change anywhere else deploys without a run.
ANSWER_PATHS = (
    "src/atlas/orchestration",
    "src/atlas/retrieval",
    "src/atlas/ingestion",
    "src/atlas/config.py",
    "data/index",
)
# Settings the deploy script fixes for production, compared by value.
MODEL_KEYS = (
    "OPENAI_PRIMARY_MODEL", "OPENAI_FALLBACK_MODEL",
    "OPENAI_EMBEDDING_MODEL", "OPENAI_EMBEDDING_DIMENSIONS", "ROUTER_DOMAIN_NAMESPACE",
    "RETRIEVAL_KEYWORD_STORE",
)


# ── pure decisions (tested) ───────────────────────────────────────────────────


def deploy_models(script_text: str) -> dict[str, str]:
    """The production values of MODEL_KEYS, read from the deploy script."""
    found = {}
    for key in MODEL_KEYS:
        m = re.search(rf"\b{key}=([^,\"\\\s]+)", script_text)
        if m:
            found[key] = m.group(1)
    return found


def verdict(scores: dict[str, float], drops: list[str]) -> list[str]:
    """Why this run fails; empty when it passes."""
    reasons = []
    got = scores.get("answer_correct")
    if got is None:
        reasons.append("answer_correct was not measured")
    elif got < THRESHOLD:
        reasons.append(f"{got:.0%} of questions answered correctly, below {THRESHOLD:.0%}")
    return reasons + drops


def drops_against(baseline: Any, result: Any) -> list[str]:
    """Significant falls in a gated metric against *baseline* (EvalResults)."""
    from atlas.evaluation.comparator import DatasetMismatch, compare

    try:
        comparison = compare(baseline, result)
    except DatasetMismatch as exc:
        return [f"not comparable with the last passing run: {exc}"]
    return [
        f"{d.metric} fell {d.score_a:.3f} → {d.score_b:.3f}, beyond rerun noise"
        for d in comparison.deltas
        if d.metric in GATED and d.is_significant and d.delta < 0
    ]


def check(record: dict[str, Any] | None, changed: list[str], dirty: list[str],
          models_now: dict[str, str]) -> list[str]:
    """Why this commit may not deploy; empty when it may."""
    if record is None:
        return ["no release gate has been run: python scripts/release_gate.py"]
    problems = []
    if not record.get("passed"):
        problems.append("the last release gate failed: " + "; ".join(record.get("reasons", [])))
    if changed:
        problems.append(f"answer code changed since the gate ran at {record['commit'][:7]}: "
                        + ", ".join(changed[:5]))
    if dirty:
        problems.append("uncommitted changes to answer code: " + ", ".join(dirty[:5]))
    moved = {k: v for k, v in models_now.items() if record.get("models", {}).get(k) != v}
    if moved:
        problems.append("the deploy's model settings differ from the gated run: "
                        + ", ".join(f"{k}={v}" for k, v in moved.items()))
    return problems


# ── running ──────────────────────────────────────────────────────────────────


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def _key_facts(dataset: Any) -> dict[str, list[str]]:
    return {s.question: s.metadata["key_facts"]
            for s in dataset.samples if s.metadata.get("key_facts")}


def _load_record() -> dict[str, Any] | None:
    return json.loads(RECORD.read_text()) if RECORD.exists() else None


def _baseline(record: dict[str, Any] | None, fingerprint: str) -> Any:
    from atlas.interfaces.evaluator import EvalResult

    if not record or not record.get("passed") or record.get("dataset_fingerprint") != fingerprint:
        return None
    path = Path(record["report"])
    return EvalResult.model_validate_json(path.read_text()) if path.exists() else None


async def _run() -> int:
    import run_eval

    from atlas.config import get_settings
    from atlas.evaluation.dataset import load_dataset
    from atlas.evaluation.metrics.answer_correct import AnswerCorrectMetric
    from atlas.evaluation.reporter import print_report, save_report
    from atlas.evaluation.runner import EvalRunner
    from atlas.interfaces.evaluator import PipelineConfig
    from atlas.logging import configure_logging
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    dirty = _git("status", "--porcelain", "--", *ANSWER_PATHS).split("\n")
    if any(dirty):
        print("Commit the answer code first; the record names a commit.", file=sys.stderr)
        return 1
    settings = get_settings()
    wanted = deploy_models(DEPLOY_SCRIPT.read_text())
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
        AnswerCorrectMetric(OpenAILLMProvider(settings.openai), _key_facts(dataset))]
    runner = EvalRunner(pipeline=run_eval._build_pipeline(settings, NAMESPACE),
                        metrics=metrics, concurrency=4)
    commit = _git("rev-parse", "HEAD").strip()
    print(f"Release gate: {len(dataset.samples)} questions at {commit[:7]} (≈₹15)…")
    result = await runner.run(dataset, PipelineConfig(name="release-gate",
                                                      description=f"commit={commit[:7]}"))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    paths = save_report(result, output_dir=REPORTS, run_name=f"release-gate_{stamp}")
    print_report(result)

    previous = _load_record()
    baseline = _baseline(previous, result.dataset_fingerprint)
    drops = drops_against(baseline, result) if baseline is not None else []
    reasons = verdict(result.aggregate_scores, drops)
    record = {
        "commit": commit,
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "dataset": result.dataset_name,
        "dataset_fingerprint": result.dataset_fingerprint,
        "report": str(next(p for p in paths if p.suffix == ".json")),
        "baseline_report": previous["report"] if baseline is not None and previous else None,
        "scores": {k: result.aggregate_scores.get(k) for k in GATED},
        "threshold": THRESHOLD,
        "models": wanted,
        "passed": not reasons,
        "reasons": reasons,
    }
    RECORD.write_text(json.dumps(record, indent=1) + "\n")
    print("\nPASSED" if not reasons else "\nFAILED: " + "; ".join(reasons))
    return 0 if not reasons else 1


async def _rescore(report: Path) -> int:
    """answer_correct over the stored answers of *report*; nothing written."""
    from atlas.config import get_settings
    from atlas.evaluation.dataset import load_dataset
    from atlas.evaluation.metrics.answer_correct import AnswerCorrectMetric
    from atlas.interfaces.evaluator import EvalResult
    from atlas.orchestration.llm import OpenAILLMProvider

    dataset, _ = load_dataset(DATASET, None, strict=True)
    rows = {s.id: s for s in dataset.samples}
    metric = AnswerCorrectMetric(OpenAILLMProvider(get_settings().openai), _key_facts(dataset))
    result = EvalResult.model_validate_json(report.read_text())
    scored = await asyncio.gather(*(
        metric.score(question=s.question, ground_truth_answer="",
                     generated_answer=s.generated_answer, retrieved_chunks=[],
                     relevant_doc_ids=rows[s.sample_id].relevant_doc_ids)
        for s in result.sample_results))
    for s, m in zip(result.sample_results, scored, strict=True):
        if m.score < 1.0:
            print(f"{s.sample_id}: {m.reasoning}")
    valid = [m.score for m in scored if m.applicable]
    print(f"\nanswer_correct {sum(valid) / len(valid):.3f} over {len(valid)} rows")
    return 0


def _check() -> int:
    record = _load_record()
    changed = []
    if record is not None:
        try:
            changed = [p for p in _git("diff", "--name-only", record["commit"], "HEAD", "--",
                                       *ANSWER_PATHS).split("\n") if p]
        except subprocess.CalledProcessError:
            # A squash merge drops the measured commit from history. Merge
            # gate records with a merge commit; until then, say what happened.
            print(f"release gate: measured commit {record['commit'][:7]} is not in this "
                  "history; run the gate again", file=sys.stderr)
            return 1
    dirty = [line[3:] for line in _git("status", "--porcelain", "--", *ANSWER_PATHS)
             .split("\n") if line]
    problems = check(record, changed, dirty, deploy_models(DEPLOY_SCRIPT.read_text()))
    for p in problems:
        print(f"release gate: {p}", file=sys.stderr)
    if not problems and record is not None:
        print(f"→ release gate passed at {record['commit'][:7]}: "
              f"{record['scores']['answer_correct']:.0%} answered correctly")
    return 1 if problems else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--rescore", type=Path)
    args = parser.parse_args()
    if args.check:
        sys.exit(_check())
    sys.exit(asyncio.run(_rescore(args.rescore) if args.rescore else _run()))
