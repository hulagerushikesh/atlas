#!/usr/bin/env python3
"""
r2_study.py — the January preprint study (amendment A2 in docs/research/r0-analysis-plan.md).

    python scripts/r2_study.py check                                  # free: test set still frozen?
    python scripts/r2_study.py local --set design --model qwen2.5:3b  # free: a local writer answers
    python scripts/r2_study.py local --set design --model gemma3:4b --limit 10
    python scripts/r2_study.py local --set design --model qwen2.5:3b --fixes 12
    python scripts/r2_study.py local --set test --model qwen2.5:3b   # free: live passages
    python scripts/r2_study.py closed --model qwen2.5:3b             # free: closed-book, test set
    python scripts/r2_study.py closed --model gemini             # paid ≈₹2, stops before ₹3
    python scripts/r2_study.py local --set test --model gemini --fixes 12 --budget 18  # paid

A local writer answers each question from exactly the passages Atlas's live
pipeline gave Gemini for the same question (stored, in order, in that run's
report), using Atlas's own generator prompt. Only the writer changes, as A2
requires. The passage texts come from the local keyword index, so a run makes
no network call and costs nothing.

Needs a local Ollama server started with a context window that fits the
passages (the default may silently cut long prompts):

    OLLAMA_CONTEXT_LENGTH=8192 ollama serve

Answers are appended one per line as they finish, so a stopped run resumes
where it left off. Every writer is checked against the digest pinned in A2
before it answers anything.
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import sys
import time
import urllib.request
from pathlib import Path
from typing import Any

sys.path.insert(0, "src")
sys.path.insert(0, str(Path(__file__).parent))

RESEARCH = Path("eval_data/research")
TEST_SET = RESEARCH / "drift_test.json"
TEST_HASH = RESEARCH / "drift_test.sha256"
OUT_DIR = RESEARCH / "r2"
INDEX = Path("data/index/duckdb/bm25_index.json")
OLLAMA = "http://localhost:11434"
CONTEXT_TOKENS = 8192

# Design set: the 80 pilot questions and the live run that answered them.
DESIGN = (
    (RESEARCH / "drift_pilot.json", Path("eval_data/reports/r1-pilot_20261218-205422.json")),
    (RESEARCH / "drift_repilot.json", Path("eval_data/reports/r1-repilot_20261218-211825.json")),
)

# Test set: the three live runs (fixes off, keyword_store=qdrant) that answered all
# 120 frozen questions on 30 Dec 2026. Local writers get exactly their passages.
TEST_REPORTS = (
    Path("eval_data/reports/r2-stepA-live_20261230-144304.json"),
    Path("eval_data/reports/r2-stepB1_20261230-150918.json"),
    Path("eval_data/reports/r2-stepB2_20261230-151919.json"),
)

# Pinned on 2026-12-25 (docs/research/plan-preprint-jan-2027.md, section 3).
WRITERS = {
    "llama3.2:latest": "a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72",
    "qwen2.5:3b": "357c53fb659c5076de1d65ccb0b397446227b71a42be9d1603d46168015c9e4b",
    "gemma3:4b": "68ceab7e468a31c988b44d5a4984a0e21f58c4f7158c6ce29c1804babac38df7",
}


# ── pure decisions (tested) ───────────────────────────────────────────────────


def frozen_ok(data: bytes, record: str) -> bool:
    """True when the test set's bytes still match the committed SHA-256."""
    return hashlib.sha256(data).hexdigest() == record.split()[0]


def digest_problems(tags: dict[str, Any], model: str) -> list[str]:
    """Why *model* may not answer: unknown, not installed, or not the pinned build."""
    if model not in WRITERS:
        return [f"{model} is not one of the writers pinned in A2: {sorted(WRITERS)}"]
    installed = {m["name"]: m["digest"] for m in tags.get("models", [])}
    if model not in installed:
        return [f"{model} is not installed in Ollama (ollama pull {model})"]
    if installed[model] != WRITERS[model]:
        return [f"{model} is digest {installed[model][:12]}, not the pinned {WRITERS[model][:12]}"]
    return []


def plan_rows(samples: list[dict[str, Any]], report: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per question: its passages, in the order the live run gave them,
    and whether the live run sent it out of scope before retrieval."""
    from atlas.orchestration.generator import OUT_OF_SCOPE_MSG

    by_question = {s["question"]: s for s in report["sample_results"]}
    rows = []
    for s in samples:
        live = by_question.get(s["question"])
        if live is None:
            raise ValueError(f"{s['id']} has no answer in the live report")
        ids = live["retrieved_chunk_ids"]
        rows.append({"id": s["id"], "question": s["question"], "chunk_ids": ids,
                     "out_of_scope": not ids and live["generated_answer"] == OUT_OF_SCOPE_MSG})
    return rows


def test_plan_rows(samples: list[dict[str, Any]],
                   reports: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Each frozen question once, with the passages of the live report that
    answered it and that report's file name in ``passages_from``."""
    by_id = {s["id"]: s for s in samples}
    rows: list[dict[str, Any]] = []
    for name, report in reports.items():
        ids = {r["sample_id"] for r in report["sample_results"]}
        subset = [by_id[i] for i in sorted(ids)]
        rows += [{**r, "passages_from": name} for r in plan_rows(subset, report)]
    seen = [r["id"] for r in rows]
    if sorted(seen) != sorted(by_id) or len(seen) != len(set(seen)):
        raise ValueError("live reports do not cover each frozen question exactly once")
    order = {s["id"]: n for n, s in enumerate(samples)}
    return sorted(rows, key=lambda r: order[r["id"]])


def todo(rows: list[dict[str, Any]], done_ids: set[str], limit: int | None) -> list[dict[str, Any]]:
    """Rows still to answer, in order, at most *limit* of them."""
    left = [r for r in rows if r["id"] not in done_ids]
    return left if limit is None else left[:limit]


FIXES = {"none": (False, False), "1": (True, False), "2": (False, True), "12": (True, True)}


def out_path(set_name: str, model: str, fixes: str = "none") -> Path:
    tag = "" if fixes == "none" else f"__fix{fixes}"
    return OUT_DIR / f"{set_name}__{model.replace(':', '_').replace('/', '_')}{tag}.jsonl"


# The serving model, closed-book: paid, so it stops itself before the approved
# amount (30 Dec 2026, ₹3) and never falls back to a second model.
GEMINI = "gemini"
GEMINI_BUDGET_INR = 3.0


def over_budget(spent_inr: float, budget_inr: float = GEMINI_BUDGET_INR,
                next_call_inr: float = 0.05) -> bool:
    """True when one more call could take spending past the budget."""
    return spent_inr + next_call_inr > budget_inr


def changed_test_rows(samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The test questions H4 counts (drift = changed), for the closed-book run."""
    return [{"id": s["id"], "question": s["question"]} for s in samples
            if s["metadata"]["drift"] == "changed"]


# ── running ──────────────────────────────────────────────────────────────────


def _load_index() -> dict[str, Any]:
    from atlas.interfaces.retriever import RetrievedChunk

    return {e["chunk_id"]: RetrievedChunk(chunk_id=e["chunk_id"], content=e["content"],
                                          score=0.0, metadata=e["metadata"])
            for e in json.loads(INDEX.read_text())}


def _design_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for dataset, report in DESIGN:
        rows += plan_rows(json.loads(dataset.read_text())["samples"],
                          json.loads(report.read_text()))
    return rows


def _check() -> int:
    ok = frozen_ok(TEST_SET.read_bytes(), TEST_HASH.read_text())
    print("test set frozen: hash matches" if ok else "TEST SET CHANGED: hash does not match")
    return 0 if ok else 1


def _done_ids(path: Path) -> set[str]:
    return ({json.loads(line)["id"] for line in path.read_text().splitlines() if line}
            if path.exists() else set())


def _pinned(model: str) -> bool:
    with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=10) as resp:
        problems = digest_problems(json.load(resp), model)
    if problems:
        print("\n".join(problems), file=sys.stderr)
    return not problems


async def _closed(model: str, limit: int | None) -> int:
    """Closed-book: the writer answers each changed test question with no
    documents, with the same instruction r1_freshness gave Gemini. A2 keeps a
    writer in H4 only if this shows at least 25% old behaviour."""
    import r1_freshness as fresh

    from atlas.config import OpenAIConfig
    from atlas.interfaces.llm import GenerationRequest, Message
    from atlas.logging import configure_logging
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    if not frozen_ok(TEST_SET.read_bytes(), TEST_HASH.read_text()):
        print("Test set does not match its frozen hash; refusing to run.", file=sys.stderr)
        return 1
    paid = model == GEMINI
    if paid:
        from atlas.config import get_settings
        from atlas.cost import USD_TO_INR, estimate_usage_cost

        cfg = get_settings().openai
        model = cfg.primary_model
        config = cfg.model_copy(update={"fallback_model": model})
        digest = None
    else:
        if not _pinned(model):
            return 1
        config = OpenAIConfig(api_key="ollama", base_url=f"{OLLAMA}/v1",
                              primary_model=model, fallback_model=model)
        digest = WRITERS[model]
    rows = changed_test_rows(json.loads(TEST_SET.read_text())["samples"])
    path = out_path("test-closed", model)
    path.parent.mkdir(parents=True, exist_ok=True)
    queue = todo(rows, _done_ids(path), limit)
    llm = OpenAILLMProvider(config)
    print(f"{model}: {len(queue)} of {len(rows)} changed test questions, closed-book "
          f"({f'paid, stops before ₹{GEMINI_BUDGET_INR:.0f}' if paid else 'free'})…")
    spent = 0.0
    for n, row in enumerate(queue, 1):
        if paid:
            spent = estimate_usage_cost(llm.usage.by_model) * USD_TO_INR
            if over_budget(spent):
                print(f"Stopped at ₹{spent:.2f}: the next call could pass the budget.")
                break
        t0 = time.perf_counter()
        answer = (await llm.generate(GenerationRequest(messages=[
            Message(role="system", content=fresh.ASK),
            Message(role="user", content=row["question"])],
            max_tokens=300))).content
        seconds = round(time.perf_counter() - t0, 1)
        with path.open("a") as f:
            f.write(json.dumps({"id": row["id"], "question": row["question"], "model": model,
                                "digest": digest, "answer": answer, "seconds": seconds,
                                "at": time.strftime("%Y-%m-%d %H:%M:%S")},
                               ensure_ascii=False) + "\n")
        print(f"  {n}/{len(queue)} {row['id']} {seconds:.0f}s")
    if paid:
        spent = estimate_usage_cost(llm.usage.by_model) * USD_TO_INR
        print(f"Spent ≈₹{spent:.2f} on {llm.model_calls}")
    print(f"Answers: {path}")
    return 0


async def _local(set_name: str, model: str, limit: int | None, fixes: str = "none",
                 budget_inr: float = GEMINI_BUDGET_INR) -> int:
    from atlas.config import OpenAIConfig
    from atlas.logging import configure_logging
    from atlas.orchestration.generator import OUT_OF_SCOPE_MSG, AnswerGenerator
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    # Step C (A2 addendum 2026-12-31): the serving model rewrites its own test
    # answers from the same stored passages with the fixes on. Paid, test set only.
    paid = model == GEMINI
    if paid:
        import release_gate as gate
        import run_eval

        from atlas.config import get_settings
        from atlas.cost import USD_TO_INR, estimate_usage_cost

        if set_name != "test" or fixes == "none":
            print("The serving model replays the test set with fixes on only.", file=sys.stderr)
            return 1
        settings = get_settings()
        differ = run_eval.live_settings_differ(
            settings, gate.deploy_models(gate.DEPLOY_SCRIPT.read_text()))
        if differ:
            print(f"Error: settings differ from the live site: {differ}", file=sys.stderr)
            return 1
        model = settings.openai.primary_model
        config = settings.openai.model_copy(update={"fallback_model": model})
        digest = None
    elif not _pinned(model):
        return 1
    else:
        # The key is never sent anywhere: Ollama ignores it, the client requires one.
        config = OpenAIConfig(api_key="ollama", base_url=f"{OLLAMA}/v1",
                              primary_model=model, fallback_model=model)
        digest = WRITERS[model]
    if set_name == "test":
        if not frozen_ok(TEST_SET.read_bytes(), TEST_HASH.read_text()):
            print("Test set does not match its frozen hash; refusing to run.", file=sys.stderr)
            return 1
        rows = test_plan_rows(json.loads(TEST_SET.read_text())["samples"],
                              {p.name: json.loads(p.read_text()) for p in TEST_REPORTS})
    else:
        rows = _design_rows()

    index = _load_index()
    missing = sorted({c for r in rows for c in r["chunk_ids"] if c not in index})
    if missing:
        print(f"{len(missing)} passages are not in {INDEX}: {missing[:3]}", file=sys.stderr)
        return 1
    path = out_path(set_name, model, fixes)
    path.parent.mkdir(parents=True, exist_ok=True)
    queue = todo(rows, _done_ids(path), limit)
    fix1, fix2 = FIXES[fixes]
    llm = OpenAILLMProvider(config)
    generator = AnswerGenerator(llm, answer_supported_part=fix1, strict_details=fix2)
    print(f"{model} (fixes: {fixes}): {len(queue)} of {len(rows)} {set_name} questions "
          f"({f'paid, stops before ₹{budget_inr:.0f}' if paid else 'free'})…")
    for n, row in enumerate(queue, 1):
        if paid:
            spent = estimate_usage_cost(llm.usage.by_model) * USD_TO_INR
            if over_budget(spent, budget_inr, next_call_inr=0.2):
                print(f"Stopped at ₹{spent:.2f}: the next call could pass the budget.")
                break
        t0 = time.perf_counter()
        if row["out_of_scope"]:
            answer, prompt_tokens, completion_tokens = OUT_OF_SCOPE_MSG, 0, 0
        else:
            result = await generator.generate(row["question"], [index[c] for c in row["chunk_ids"]])
            answer = result.answer
            prompt_tokens, completion_tokens = result.prompt_tokens, result.completion_tokens
        seconds = round(time.perf_counter() - t0, 1)
        if not paid and prompt_tokens >= CONTEXT_TOKENS:
            print(f"{row['id']}: prompt filled the {CONTEXT_TOKENS}-token window; "
                  "passages may have been cut", file=sys.stderr)
        with path.open("a") as f:
            f.write(json.dumps({"id": row["id"], "question": row["question"], "model": model,
                                "digest": digest, "fixes": fixes, "answer": answer,
                                "chunk_ids": row["chunk_ids"],
                                **({"passages_from": row["passages_from"]}
                                   if "passages_from" in row else {}),
                                "prompt_tokens": prompt_tokens,
                                "completion_tokens": completion_tokens, "seconds": seconds,
                                "at": time.strftime("%Y-%m-%d %H:%M:%S")},
                               ensure_ascii=False) + "\n")
        print(f"  {n}/{len(queue)} {row['id']} {seconds:.0f}s, {prompt_tokens} prompt tokens")
    if paid:
        spent = estimate_usage_cost(llm.usage.by_model) * USD_TO_INR
        print(f"Spent ≈₹{spent:.2f} on {llm.model_calls}")
    print(f"Answers: {path}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    local = sub.add_parser("local")
    local.add_argument("--set", default="design", choices=["design", "test"])
    local.add_argument("--model", required=True)
    local.add_argument("--limit", type=int)
    local.add_argument("--fixes", default="none", choices=sorted(FIXES))
    local.add_argument("--budget", type=float, default=GEMINI_BUDGET_INR,
                       help="₹ approved (--model gemini only)")
    closed = sub.add_parser("closed")
    closed.add_argument("--model", required=True)
    closed.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.cmd == "check":
        sys.exit(_check())
    if args.cmd == "closed":
        sys.exit(asyncio.run(_closed(args.model, args.limit)))
    sys.exit(asyncio.run(_local(args.set, args.model, args.limit, args.fixes, args.budget)))
