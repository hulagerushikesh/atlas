#!/usr/bin/env python3
"""
r2_study.py — the January preprint study (amendment A2 in docs/research/r0-analysis-plan.md).

    python scripts/r2_study.py check                                  # free: test set still frozen?
    python scripts/r2_study.py local --set design --model qwen2.5:3b  # free: a local writer answers
    python scripts/r2_study.py local --set design --model gemma3:4b --limit 10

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


def todo(rows: list[dict[str, Any]], done_ids: set[str], limit: int | None) -> list[dict[str, Any]]:
    """Rows still to answer, in order, at most *limit* of them."""
    left = [r for r in rows if r["id"] not in done_ids]
    return left if limit is None else left[:limit]


def out_path(set_name: str, model: str) -> Path:
    return OUT_DIR / f"{set_name}__{model.replace(':', '_').replace('/', '_')}.jsonl"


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


async def _local(set_name: str, model: str, limit: int | None) -> int:
    from atlas.config import OpenAIConfig
    from atlas.logging import configure_logging
    from atlas.orchestration.generator import OUT_OF_SCOPE_MSG, AnswerGenerator
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    if set_name != "design":
        print("Only the design set can run before the live test-set run exists.", file=sys.stderr)
        return 1
    with urllib.request.urlopen(f"{OLLAMA}/api/tags", timeout=10) as resp:
        problems = digest_problems(json.load(resp), model)
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1

    index = _load_index()
    rows = _design_rows()
    missing = sorted({c for r in rows for c in r["chunk_ids"] if c not in index})
    if missing:
        print(f"{len(missing)} passages are not in {INDEX}: {missing[:3]}", file=sys.stderr)
        return 1
    path = out_path(set_name, model)
    path.parent.mkdir(parents=True, exist_ok=True)
    done = ({json.loads(line)["id"] for line in path.read_text().splitlines() if line}
            if path.exists() else set())
    queue = todo(rows, done, limit)
    # The key is never sent anywhere: Ollama ignores it, the client requires one.
    generator = AnswerGenerator(OpenAILLMProvider(OpenAIConfig(
        api_key="ollama", base_url=f"{OLLAMA}/v1", primary_model=model, fallback_model=model)))
    print(f"{model}: {len(queue)} of {len(rows)} {set_name} questions to answer (free)…")
    for n, row in enumerate(queue, 1):
        t0 = time.perf_counter()
        if row["out_of_scope"]:
            answer, prompt_tokens, completion_tokens = OUT_OF_SCOPE_MSG, 0, 0
        else:
            result = await generator.generate(row["question"], [index[c] for c in row["chunk_ids"]])
            answer = result.answer
            prompt_tokens, completion_tokens = result.prompt_tokens, result.completion_tokens
        seconds = round(time.perf_counter() - t0, 1)
        if prompt_tokens >= CONTEXT_TOKENS:
            print(f"{row['id']}: prompt filled the {CONTEXT_TOKENS}-token window; "
                  "passages may have been cut", file=sys.stderr)
        with path.open("a") as f:
            f.write(json.dumps({"id": row["id"], "question": row["question"], "model": model,
                                "digest": WRITERS[model], "answer": answer,
                                "chunk_ids": row["chunk_ids"], "prompt_tokens": prompt_tokens,
                                "completion_tokens": completion_tokens, "seconds": seconds,
                                "at": time.strftime("%Y-%m-%d %H:%M:%S")},
                               ensure_ascii=False) + "\n")
        print(f"  {n}/{len(queue)} {row['id']} {seconds:.0f}s, {prompt_tokens} prompt tokens")
    print(f"Answers: {path}")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    local = sub.add_parser("local")
    local.add_argument("--set", default="design", choices=["design"])
    local.add_argument("--model", required=True)
    local.add_argument("--limit", type=int)
    args = parser.parse_args()
    if args.cmd == "check":
        sys.exit(_check())
    sys.exit(asyncio.run(_local(args.set, args.model, args.limit)))
