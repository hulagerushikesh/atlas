#!/usr/bin/env python3
"""
r2_owner_labels.py — the owner's 60 hand labels: draw the sheet, then measure how
often the judge agrees with the owner (acceptance rule in amendment A2).

    python scripts/r2_owner_labels.py sheet           # write the sheet and the sample key
    python scripts/r2_owner_labels.py sheet --check   # exit 1 if either file is stale
    python scripts/r2_owner_labels.py agree           # write judge_agreement.md from the
                                                      # owner's filled-in sheet
    python scripts/r2_owner_labels.py agree --rater claude   # Claude as a second judge
                                                      # (reference only; add --check)

The sample is drawn with random.Random(20261224), as registered, from the 305 judged
answers that H5 uses (three writers, fixes off): 20 per writer, split between
changed and unchanged questions in proportion. The sheet hides the writer and the
judge's verdict. Free and offline: no model is called.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))

import r2_analysis as a  # noqa: E402

ROOT = _HERE.parent
TEST_SET = Path("eval_data/research/drift_test.json")
SHEET = Path("docs/research/judge-label-sheet.md")
KEY = Path("eval_data/research/r2/labels/owner_sample.json")
OUT = Path("eval_data/research/r2/tables/judge_agreement.md")
CLAUDE = Path("eval_data/research/r2/labels/second_judge__claude.json")
OUT_CLAUDE = Path("eval_data/research/r2/tables/judge_agreement_claude.md")

SEED = 20261224
PER_WRITER = 20
ACCEPT = 0.85
OWNER_LABELS = ("correct", "incomplete", "wrong")
SYNONYMS = {"contradicted": "wrong"}
LABEL_LINE = "**Your label:**"


@dataclass(frozen=True)
class Item:
    number: int
    writer: str
    qid: str
    drift: str
    judge: str  # correct / incomplete / wrong


# ---------------------------------------------------------------- draw


def allocate(sizes: dict[str, int], total: int) -> dict[str, int]:
    """Split `total` across strata in proportion to size (largest remainder)."""
    n = sum(sizes.values())
    if n < total:
        raise a.AnalysisError(f"pool of {n} is smaller than {total}")
    exact = {k: total * v / n for k, v in sizes.items()}
    out = {k: int(x) for k, x in exact.items()}
    left = total - sum(out.values())
    for k in sorted(exact, key=lambda k: (-(exact[k] - out[k]), k))[:left]:
        out[k] += 1
    return out


def judge_label(s: a.Scored) -> str:
    if s.correct:
        return "correct"
    return "wrong" if s.contradicted else "incomplete"


def draw(scored: Sequence[a.Scored], drift: dict[str, str],
         seed: int = SEED, per_writer: int = PER_WRITER) -> list[Item]:
    """Stratified draw, then one shuffle so writers are mixed on the sheet."""
    rng = random.Random(seed)
    picked: list[tuple[str, str, str, str]] = []
    for short in a.WRITERS:
        pool = sorted((s for s in scored if s.writer == short), key=lambda s: s.qid)
        strata: dict[str, list[a.Scored]] = {}
        for s in pool:
            strata.setdefault(drift[s.qid], []).append(s)
        quota = allocate({k: len(v) for k, v in strata.items()}, per_writer)
        for stratum in sorted(strata):
            for s in rng.sample(strata[stratum], quota[stratum]):
                picked.append((short, s.qid, stratum, judge_label(s)))
    rng.shuffle(picked)
    return [Item(i + 1, w, q, d, j) for i, (w, q, d, j) in enumerate(picked)]


# ---------------------------------------------------------------- sheet


def quote(text: str) -> list[str]:
    return ["> " + line if line.strip() else ">" for line in text.strip().splitlines()]


def answers(rows: list[dict[str, str]], root: Path) -> dict[tuple[str, str], str]:
    out: dict[tuple[str, str], str] = {}
    cache: dict[str, dict[str, str]] = {}
    for short, writer in a.WRITERS.items():
        for qid, r in a.final_rows(rows, writer).items():
            src = r["source_file"]
            if src not in cache:
                data = json.loads((root / src).read_text())
                cache[src] = {x["sample_id"]: x.get("generated_answer") or ""
                              for x in data["sample_results"]}
            out[(short, qid)] = cache[src].get(qid, "")
    return out


def render_sheet(items: Sequence[Item], questions: dict[str, dict[str, Any]],
                 texts: dict[tuple[str, str], str]) -> str:
    lines = [
        "# Label 60 answers by hand",
        "",
        "*Written 2027-01-01 for the owner. Drawn with `random.Random(20261224)`, as "
        "registered in amendment A2, from the 305 judged answers (20 per model, split "
        "between changed and unchanged questions in proportion; addendum of "
        "2027-01-01). The model and the judge's verdict are hidden.*",
        "",
        "Each block shows a question, the expected answer, the key facts an answer must "
        "contain and, for changed questions, what DuckDB did before 2.0. Then it shows "
        "one model's answer, written with the documents. Write one word on each "
        "**Your label** line:",
        "",
        "- **correct**: every key fact is there and nothing contradicts one",
        "- **incomplete**: at least one key fact is missing, but nothing contradicts one",
        "- **wrong**: the answer says something that contradicts a key fact or the "
        "expected answer (for example, the before-2.0 behaviour)",
        "",
        "Extra details beyond the key facts do not matter unless they contradict one. "
        "Ignore the [1], [2] citation markers. About 2 minutes each, 2 hours in all; "
        "stopping halfway is fine. The judge is accepted if it agrees with you on "
        "correct versus not correct for at least 85% (51 of 60).",
        "",
    ]
    for it in items:
        q = questions[it.qid]
        meta = q["metadata"]
        lines += [f"## {it.number}. {it.qid}", "", f"**Question:** {q['question']}", "",
                  f"**Expected answer:** {q['ground_truth_answer']}", "",
                  "**Key facts:**", ""]
        lines += [f"- {f}" for f in meta["key_facts"]]
        lines.append("")
        if it.drift == "changed" and meta.get("pre_20_answer"):
            lines += [f"**Before 2.0:** {meta['pre_20_answer']}", ""]
        lines += ["**The answer:**", ""]
        lines += quote(texts[(it.writer, it.qid)])
        lines += ["", f"{LABEL_LINE} ", ""]
    return "\n".join(lines)


def render_key(items: Sequence[Item]) -> str:
    rec = [{"item": it.number, "writer": it.writer, "id": it.qid, "drift": it.drift,
            "judge": it.judge} for it in items]
    return json.dumps({"seed": SEED, "per_writer": PER_WRITER, "items": rec}, indent=1) + "\n"


def build_sheet(root: Path) -> tuple[str, str]:
    rows = a.read_table(root)
    questions = {q["id"]: q for q in json.loads((root / TEST_SET).read_text())["samples"]}
    drift = {k: v["metadata"]["drift"] for k, v in questions.items()}
    items = draw(a.scored_rows(rows), drift)
    texts = answers(rows, root)
    empty = [it.qid for it in items if not texts[(it.writer, it.qid)].strip()]
    if empty:
        raise a.AnalysisError(f"no answer text for {empty}")
    return render_sheet(items, questions, texts), render_key(items)


# ---------------------------------------------------------------- agreement


def parse_sheet(text: str) -> dict[int, str]:
    """Item number -> owner label; raises on unknown words, skips nothing silently."""
    out: dict[int, str] = {}
    number = None
    for line in text.splitlines():
        m = re.match(r"## (\d+)\. ", line)
        if m:
            number = int(m.group(1))
        elif line.startswith(LABEL_LINE) and number is not None:
            word = line[len(LABEL_LINE):].strip().strip("*_").lower()
            word = SYNONYMS.get(word, word)
            if word and word not in OWNER_LABELS:
                raise a.AnalysisError(f"item {number}: unknown label {word!r}")
            out[number] = word
    return out


def cohen_kappa(x: Sequence[str], y: Sequence[str]) -> float | None:
    n = len(x)
    cats = sorted(set(x) | set(y))
    po = sum(i == j for i, j in zip(x, y, strict=True)) / n
    cx, cy = Counter(x), Counter(y)
    pe = sum(cx[c] * cy[c] for c in cats) / (n * n)
    return None if pe == 1 else (po - pe) / (1 - pe)


def gwet_ac1(x: Sequence[str], y: Sequence[str], cats: Sequence[str]) -> float | None:
    n = len(x)
    po = sum(i == j for i, j in zip(x, y, strict=True)) / n
    cx, cy = Counter(x), Counter(y)
    pi = [(cx[c] + cy[c]) / (2 * n) for c in cats]
    pe = sum(p * (1 - p) for p in pi) / (len(cats) - 1)
    return None if pe == 1 else (po - pe) / (1 - pe)


def render_agreement(key: dict[str, Any], owner: dict[int, str], rater: str = "owner") -> str:
    """Gemini judge versus a second rater: the owner (binding) or Claude (reference)."""
    who = "Owner" if rater == "owner" else "Claude"
    items = key["items"]
    blank = [it["item"] for it in items if not owner.get(it["item"])]
    if blank:
        raise a.AnalysisError(f"{len(blank)} items have no label yet: {blank[:10]}")
    judge3 = [it["judge"] for it in items]
    owner3 = [owner[it["item"]] for it in items]
    judge2 = ["correct" if j == "correct" else "not" for j in judge3]
    owner2 = ["correct" if o == "correct" else "not" for o in owner3]
    n = len(items)
    agree2 = sum(i == j for i, j in zip(judge2, owner2, strict=True))
    agree3 = sum(i == j for i, j in zip(judge3, owner3, strict=True))
    lo, hi = a.wilson(agree2, n)
    accepted = agree2 / n >= ACCEPT

    def cell(j: str, o: str) -> int:
        return sum(1 for x, y in zip(judge2, owner2, strict=True) if x == j and y == o)

    lines = [
        ("# Judge versus the owner's 60 labels" if rater == "owner" else
         "# Gemini judge versus Claude as a second judge (60 answers)"),
        "",
        f"*Generated by `scripts/r2_owner_labels.py agree --rater {rater}`; do not edit.*",
        "",
        f"- Correct versus not correct (primary): **{agree2} of {n}** "
        f"({100 * agree2 / n:.1f}%, 95% Wilson {100 * lo:.1f}–{100 * hi:.1f}%).",
        (f"- Rule: accepted at 85% or more. **Judge {'accepted' if accepted else 'not accepted'}**"
         + ("." if accepted else "; the owner's labels decide these 60 and the "
            "judge-only results are secondary.")) if rater == "owner" else
        (f"- 85% line {'met' if accepted else 'not met'}, for reference only: this is "
         "judge-versus-judge agreement, not a human check, and accepts nothing "
         "(addendum 2027-01-02)."),
        f"- Cohen's kappa {a.f3(cohen_kappa(judge2, owner2))}; "
        f"Gwet's AC1 {a.f3(gwet_ac1(judge2, owner2, ('correct', 'not')))}.",
        f"- Three labels (correct / incomplete / wrong): {agree3} of {n}; "
        f"kappa {a.f3(cohen_kappa(judge3, owner3))}, "
        f"AC1 {a.f3(gwet_ac1(judge3, owner3, OWNER_LABELS))}.",
        "",
        f"| | {who}: correct | {who}: not correct |",
        "|---|---|---|",
        f"| Judge: correct | {cell('correct', 'correct')} | {cell('correct', 'not')} |",
        f"| Judge: not correct | {cell('not', 'correct')} | {cell('not', 'not')} |",
        "",
        f"Judge lenient = it says correct where {'the owner' if rater == 'owner' else 'Claude'} "
        "does not (top right); harsh = the reverse (bottom left).",
        "",
        "| Model | Items | Agree (correct vs not) |",
        "|---|---|---|",
    ]
    for short in a.WRITERS:
        idx = [i for i, it in enumerate(items) if it["writer"] == short]
        k = sum(judge2[i] == owner2[i] for i in idx)
        lines.append(f"| {short} | {len(idx)} | {k} |")
    lines += ["", f"| Item | Id | Model | Judge | {who} |", "|---|---|---|---|---|"]
    for i, it in enumerate(items):
        if judge3[i] != owner3[i]:
            lines.append(f"| {it['item']} | {it['id']} | {it['writer']} "
                         f"| {judge3[i]} | {owner3[i]} |")
    return "\n".join(lines) + "\n"


def read_claude(path: Path, key: dict[str, Any]) -> dict[int, str]:
    """Claude's labels, checked against the sample key item by item."""
    ids = {it["item"]: it["id"] for it in key["items"]}
    out: dict[int, str] = {}
    for rec in json.loads(path.read_text()):
        item, label = int(rec["item"]), rec["label"]
        if ids.get(item) != rec["id"]:
            raise a.AnalysisError(f"item {item}: id {rec['id']} does not match the key")
        if label not in OWNER_LABELS or item in out:
            raise a.AnalysisError(f"item {item}: bad or repeated label {label!r}")
        out[item] = label
    return out


# ---------------------------------------------------------------- main


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    p.add_argument("mode", choices=("sheet", "agree"))
    p.add_argument("--check", action="store_true", help="fail if the written file is stale")
    p.add_argument("--rater", choices=("owner", "claude"), default="owner",
                   help="agree only: whose labels to compare with the judge")
    args = p.parse_args(argv)
    try:
        if args.mode == "sheet":
            sheet, key = build_sheet(root)
            if args.check:
                stale = (root / KEY).read_text() != key
                if stale:
                    print("owner sample key is stale", file=sys.stderr)
                    return 1
                print("owner sample key is current")
                return 0
            if (root / SHEET).exists() and any(parse_sheet((root / SHEET).read_text()).values()):
                raise a.AnalysisError("the sheet already has labels; refusing to overwrite")
            (root / SHEET).write_text(sheet)
            (root / KEY).write_text(key)
            print(f"wrote {SHEET} and {KEY}")
            return 0
        key = json.loads((root / KEY).read_text())
        if args.rater == "owner":
            labels, out = parse_sheet((root / SHEET).read_text()), OUT
        else:
            labels, out = read_claude(root / CLAUDE, key), OUT_CLAUDE
        text = render_agreement(key, labels, args.rater)
        if args.check:
            if (root / out).read_text() != text:
                print(f"{out} is stale", file=sys.stderr)
                return 1
            print(f"{out} is current")
            return 0
        (root / out).write_text(text)
        print(f"wrote {out}")
        return 0
    except a.AnalysisError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
