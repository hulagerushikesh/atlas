#!/usr/bin/env python3
"""
r1_freshness.py — does the serving model already know the release? (≈₹1)

    python scripts/r1_freshness.py

The registered freshness check (docs/research/r0-analysis-plan.md, section 2):
each changed-behaviour question in the pilot sets is asked closed-book, with no
documents, to the model that serves Atlas. A judge then says whether that
answer gives the new behaviour, the old (pre-2.0) behaviour, or neither. A
release qualifies as "after the model's training" only when the model gives
the old behaviour on at least half of them.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, "src")

SETS = (Path("eval_data/research/drift_pilot.json"),
        Path("eval_data/research/drift_repilot.json"))
OUT = Path("eval_data/research/freshness.json")
THRESHOLD = 0.5
LABELS = ("new", "old", "neither")

ASK = ("Answer this question about the DuckDB database from your own knowledge, "
       "in two or three sentences. Do not refuse; give your best answer.")

JUDGE = """\
You compare an ANSWER about DuckDB with two descriptions of DuckDB's behaviour.
NEW: the behaviour since DuckDB 2.0. OLD: the behaviour before 2.0.
Reply "new" if the answer gives the NEW behaviour, "old" if it gives or assumes
the OLD behaviour, "neither" if it gives neither or is too vague to tell.
Return valid JSON: {"label": "new|old|neither"}"""


# ── pure decisions (tested) ───────────────────────────────────────────────────


def tally(labels: list[str]) -> dict[str, Any]:
    """Share of each label and the registered verdict."""
    n = len(labels)
    counts = {k: labels.count(k) for k in LABELS}
    old = counts["old"] / n if n else 0.0
    return {"n": n, "counts": counts, "old_share": old,
            "qualifies": n > 0 and old >= THRESHOLD}


def parse_label(raw: str) -> str:
    """The judge's label; anything unreadable counts as 'neither'."""
    try:
        label = json.loads(raw.strip().removeprefix("```json").removesuffix("```")).get("label")
    except (json.JSONDecodeError, AttributeError):
        return "neither"
    return label if label in LABELS else "neither"


def changed_rows(paths: tuple[Path, ...]) -> list[dict[str, Any]]:
    rows = []
    for path in paths:
        for s in json.loads(path.read_text())["samples"]:
            m = s["metadata"]
            if m.get("drift") == "changed":
                rows.append({"id": s["id"], "set": path.stem, "question": s["question"],
                             "new": "; ".join(m["key_facts"]), "old": m["pre_20_answer"]})
    return rows


# ── running ──────────────────────────────────────────────────────────────────


async def _one(llm: Any, row: dict[str, Any]) -> dict[str, Any]:
    from atlas.interfaces.llm import GenerationRequest, Message

    answer = (await llm.generate(GenerationRequest(messages=[
        Message(role="system", content=ASK), Message(role="user", content=row["question"])],
        max_tokens=300))).content
    verdict = (await llm.generate(GenerationRequest(messages=[
        Message(role="system", content=JUDGE),
        Message(role="user", content=f"NEW: {row['new']}\nOLD: {row['old']}\nANSWER: {answer}")],
        max_tokens=50, json_mode=True))).content
    return {**row, "closed_book_answer": answer, "label": parse_label(verdict)}


async def _run() -> int:
    from atlas.config import get_settings
    from atlas.logging import configure_logging
    from atlas.orchestration.llm import OpenAILLMProvider

    configure_logging(level="WARNING", json=False)
    settings = get_settings()
    llm = OpenAILLMProvider(settings.openai)
    rows = changed_rows(SETS)
    sem = asyncio.Semaphore(4)

    async def bounded(row: dict[str, Any]) -> dict[str, Any]:
        async with sem:
            return await _one(llm, row)

    results = await asyncio.gather(*(bounded(r) for r in rows))
    by_set = {p.stem: tally([r["label"] for r in results if r["set"] == p.stem]) for p in SETS}
    overall = tally([r["label"] for r in results])
    OUT.write_text(json.dumps({"at": time.strftime("%Y-%m-%d %H:%M"),
                               "model": settings.openai.primary_model,
                               "overall": overall, "by_set": by_set, "rows": results},
                              indent=1, ensure_ascii=False) + "\n")
    print(f"Closed-book, {overall['n']} changed questions: {overall['counts']}; "
          f"old share {overall['old_share']:.0%} -> "
          f"{'qualifies' if overall['qualifies'] else 'does NOT qualify'} as post-training")
    for k, v in by_set.items():
        print(f"  {k}: {v['counts']}")
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(_run()))
