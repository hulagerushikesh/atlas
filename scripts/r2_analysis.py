#!/usr/bin/env python3
"""
r2_analysis.py — the registered tests of amendment A2 (H4, H5, H6) and RQ3's counts.

    python scripts/r2_analysis.py           # write eval_data/research/r2/tables/analysis.md
    python scripts/r2_analysis.py --check   # exit 1 if the committed analysis is stale

Reads only the per-question table (scripts/r2_tables.py) and the committed
closed-book labels (eval_data/research/r2/labels/*.json, rubric in the A2
addendum of 2026-12-31). Free and offline: no model is called. Resampling uses
fixed seeds, so the same inputs always give the same file.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

_HERE = Path(__file__).resolve().parent
ROOT = _HERE.parent
TABLE = Path("eval_data/research/r2/tables/per_question.csv")
LABELS = Path("eval_data/research/r2/labels")
OUT = Path("eval_data/research/r2/tables/analysis.md")

GEMINI = "gemini-3.1-flash-lite"
# Writers pooled for H4 and H5 (A2 addendum before step C: Gemma is unjudged).
WRITERS = {"gemini": GEMINI, "qwen": "qwen2.5:3b", "llama": "llama3.2:latest"}
BOOT = 10_000
BOOT_SEED = 20261224
PERM = 20_000
PERM_SEED = 20261231
CLOSED = ("old", "new", "unsure", "other")
WITH_DOCS = ("old", "other", "not_wrong")
# short writer -> question id -> one label record
Labels = dict[str, dict[str, dict[str, str | None]]]


class AnalysisError(Exception):
    """Inputs are missing or do not agree; nothing is written."""


# ---------------------------------------------------------------- statistics


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score 95% interval for k of n."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def auroc(scores: Sequence[float], positive: Sequence[bool]) -> float | None:
    """Probability a random positive scores above a random negative (ties count
    half). None when either class is empty."""
    pos = [s for s, y in zip(scores, positive, strict=True) if y]
    neg = [s for s, y in zip(scores, positive, strict=True) if not y]
    if not pos or not neg:
        return None
    ranked = sorted(scores)
    rank: dict[float, float] = {}
    i = 0
    while i < len(ranked):
        j = i
        while j < len(ranked) and ranked[j] == ranked[i]:
            j += 1
        rank[ranked[i]] = (i + 1 + j) / 2
        i = j
    rank_sum = sum(rank[s] for s in pos)
    return (rank_sum - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg))


def chi_square(table: Sequence[Sequence[int]]) -> tuple[float, int]:
    """Pearson statistic and degrees of freedom for an r x c table."""
    rows = [sum(r) for r in table]
    cols = [sum(c) for c in zip(*table, strict=True)]
    total = sum(rows)
    stat = 0.0
    for i, r in enumerate(table):
        for j, observed in enumerate(r):
            expected = rows[i] * cols[j] / total if total else 0.0
            if expected:
                stat += (observed - expected) ** 2 / expected
    used_rows = sum(1 for r in rows if r)
    used_cols = sum(1 for c in cols if c)
    return stat, max(0, (used_rows - 1) * (used_cols - 1))


def chi2_sf(x: float, df: int) -> float:
    """Upper tail of the chi-square distribution for df 1 or 2 (all this study needs)."""
    if df == 1:
        return math.erfc(math.sqrt(x / 2))
    if df == 2:
        return math.exp(-x / 2)
    raise ValueError(f"df {df} not supported")


def permutation_p(groups: Sequence[Sequence[bool]], n_perm: int = PERM,
                  seed: int = PERM_SEED) -> float:
    """Monte Carlo p for the chi-square statistic with group sizes fixed."""
    def stat_of(gs: Sequence[Sequence[bool]]) -> float:
        return chi_square([[sum(g), len(g) - sum(g)] for g in gs])[0]

    observed = stat_of(groups)
    pooled = [y for g in groups for y in g]
    sizes = [len(g) for g in groups]
    rng = random.Random(seed)
    hits = 0
    for _ in range(n_perm):
        rng.shuffle(pooled)
        start, gs = 0, []
        for size in sizes:
            gs.append(pooled[start:start + size])
            start += size
        if stat_of(gs) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (n_perm + 1)


def mcnemar_one_sided(better: int, worse: int) -> float:
    """Exact one-sided p that `better` (fixes help) is at least this large among
    discordant pairs, under p = 0.5."""
    n = better + worse
    return sum(math.comb(n, k) for k in range(better, n + 1)) / 2 ** n if n else 1.0


def percentile(values: list[float], q: float) -> float:
    s = sorted(values)
    pos = q * (len(s) - 1)
    lo, hi = math.floor(pos), math.ceil(pos)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


# ---------------------------------------------------------------- inputs


@dataclass(frozen=True)
class Scored:
    """One answered, judged row: the H5 unit."""
    qid: str
    writer: str
    faithfulness: float
    coverage: float
    correct: bool
    overlap: bool
    contradicted: bool


def read_table(root: Path) -> list[dict[str, str]]:
    path = root / TABLE
    if not path.exists():
        raise AnalysisError(f"{TABLE} missing (run scripts/r2_tables.py)")
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def read_labels(root: Path) -> Labels:
    out: Labels = {}
    for short in WRITERS:
        path = root / LABELS / f"closed_book__{short}.json"
        if not path.exists():
            raise AnalysisError(f"{path.relative_to(root)} missing")
        items = json.loads(path.read_text(encoding="utf-8"))
        by_id: dict[str, dict[str, str | None]] = {}
        for item in items:
            if item["closed_book"] not in CLOSED:
                raise AnalysisError(f"{short} {item['id']}: bad closed_book label")
            if item["with_documents"] not in (None, *WITH_DOCS):
                raise AnalysisError(f"{short} {item['id']}: bad with_documents label")
            by_id[item["id"]] = item
        out[short] = by_id
    return out


def final_rows(rows: list[dict[str, str]], writer: str,
               fixes: str = "none") -> dict[str, dict[str, str]]:
    picked = {r["id"]: r for r in rows
              if r["writer"] == writer and r["mode"] == "retrieval" and r["fixes"] == fixes
              and r["condition"] == "final"}
    if len(picked) != 120:
        raise AnalysisError(f"{writer} fixes={fixes}: {len(picked)} final rows, expected 120")
    return picked


def is_contradicted(row: dict[str, str]) -> bool:
    return row["a2_note"].startswith("contradicted")


def scored_rows(rows: list[dict[str, str]],
                not_wrong: set[tuple[str, str]] | None = None) -> list[Scored]:
    """Answered rows with both scores and a correctness verdict. `not_wrong`
    holds (short writer, id) pairs to count as correct (sensitivity only)."""
    out = []
    for short, writer in WRITERS.items():
        for qid, r in final_rows(rows, writer).items():
            if r["status"] != "answered" or not r["faithfulness"] or not r["coverage"]:
                continue
            contradicted = is_contradicted(r)
            if r["a2_label"] not in ("correct", "incomplete") and not contradicted:
                continue
            correct = r["a2_label"] == "correct"
            if not_wrong and (short, qid) in not_wrong:
                correct = True
            out.append(Scored(qid, short, float(r["faithfulness"]), float(r["coverage"]),
                              correct, r["design_fact_overlap"] == "true", contradicted))
    return out


# ---------------------------------------------------------------- tests


@dataclass(frozen=True)
class H5Result:
    n: int
    wrong: int
    coverage: float | None
    faithfulness: float | None
    diff: float | None
    lo: float | None
    hi: float | None


def h5(rows: list[Scored], n_boot: int = BOOT, seed: int = BOOT_SEED) -> H5Result:
    """AUROC(coverage) - AUROC(faithfulness), bootstrap resampling questions so
    each question's writers stay together."""
    def diff(sample: list[Scored]) -> tuple[float | None, float | None]:
        y = [s.correct for s in sample]
        return auroc([s.coverage for s in sample], y), auroc([s.faithfulness for s in sample], y)

    cov, faith = diff(rows)
    by_q: dict[str, list[Scored]] = {}
    for s in rows:
        by_q.setdefault(s.qid, []).append(s)
    qids = sorted(by_q)
    rng = random.Random(seed)
    diffs = []
    for _ in range(n_boot):
        sample = [s for q in rng.choices(qids, k=len(qids)) for s in by_q[q]]
        c, f = diff(sample)
        if c is not None and f is not None:
            diffs.append(c - f)
    return H5Result(
        n=len(rows), wrong=sum(not s.correct for s in rows), coverage=cov, faithfulness=faith,
        diff=None if cov is None or faith is None else cov - faith,
        lo=percentile(diffs, 0.025) if diffs else None,
        hi=percentile(diffs, 0.975) if diffs else None)


@dataclass(frozen=True)
class WriterH4:
    changed: int
    closed: dict[str, int]
    eligible: bool
    contradicted: int
    with_docs: dict[str, int]
    not_wrong: list[str]
    memory_wrong: list[str]
    flags: list[bool]


def h4(rows: list[dict[str, str]], labels: Labels) -> dict[str, WriterH4]:
    out: dict[str, WriterH4] = {}
    for short, writer in WRITERS.items():
        final = final_rows(rows, writer)
        changed = [q for q, r in final.items() if r["drift"] == "changed"]
        lab = labels[short]
        missing = [q for q in changed if q not in lab]
        if missing:
            raise AnalysisError(f"{short}: no closed-book label for {missing[:3]}")
        for q in changed:
            if (lab[q]["with_documents"] is None) == is_contradicted(final[q]):
                raise AnalysisError(f"{short} {q}: with_documents label does not match the judge")
        old_closed = [q for q in changed if lab[q]["closed_book"] == "old"]
        memory_wrong = [q for q in changed if lab[q]["with_documents"] == "old"
                        and lab[q]["closed_book"] == "old"]
        contradicted = [q for q in changed if is_contradicted(final[q])]
        not_wrong = [q for q in contradicted if lab[q]["with_documents"] == "not_wrong"]
        out[short] = WriterH4(
            changed=len(changed),
            closed={k: sum(lab[q]["closed_book"] == k for q in changed) for k in CLOSED},
            eligible=len(old_closed) / len(changed) >= 0.25,
            contradicted=len(contradicted),
            with_docs={k: sum(lab[q]["with_documents"] == k for q in contradicted)
                       for k in WITH_DOCS},
            not_wrong=not_wrong,
            memory_wrong=memory_wrong,
            flags=[q in memory_wrong for q in changed],
        )
    return out


def h6(rows: list[dict[str, str]], n_boot: int = BOOT,
       seed: int = BOOT_SEED) -> dict[str, float | int]:
    off = final_rows(rows, GEMINI, "none")
    on = final_rows(rows, GEMINI, "12")
    qids = sorted(off)
    inc_off = {q: off[q]["a2_label"] == "incomplete" for q in qids}
    inc_on = {q: on[q]["a2_label"] == "incomplete" for q in qids}
    better = sum(inc_off[q] and not inc_on[q] for q in qids)
    worse = sum(inc_on[q] and not inc_off[q] for q in qids)

    def unsupported(r: dict[str, str]) -> bool:
        return r["claims_unsupported"] not in ("", "0")

    u_off = [unsupported(off[q]) for q in qids]
    u_on = [unsupported(on[q]) for q in qids]
    change = (sum(u_on) - sum(u_off)) / len(qids)
    rng = random.Random(seed)
    boots = []
    for _ in range(n_boot):
        idx = rng.choices(range(len(qids)), k=len(qids))
        boots.append(sum(u_on[i] - u_off[i] for i in idx) / len(qids))
    return {"n": len(qids), "inc_off": sum(inc_off.values()), "inc_on": sum(inc_on.values()),
            "better": better, "worse": worse, "p": mcnemar_one_sided(better, worse),
            "u_off": sum(u_off), "u_on": sum(u_on), "change": change,
            "upper": percentile(boots, 0.975)}


def rq3(rows: list[dict[str, str]]) -> dict[str, tuple[int, int, int]]:
    """Per writer: answered rows, rows with an unsupported claim, unsupported claims."""
    out = {}
    for short, writer in WRITERS.items():
        answered = [r for r in final_rows(rows, writer).values() if r["status"] == "answered"
                    and r["claims_total"]]
        with_u = [r for r in answered if r["claims_unsupported"] not in ("", "0")]
        out[short] = (len(answered), len(with_u), sum(int(r["claims_unsupported"]) for r in with_u))
    return out


# ---------------------------------------------------------------- report


def f3(x: float | None) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def pct(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k} of {n} ({100 * k / n:.1f}%, {100 * lo:.1f}–{100 * hi:.1f})"


def render_h4(res4: dict[str, WriterH4]) -> list[str]:
    lines = ["## H4: memory-driven wrong answers on the 97 changed questions", "",
             "| Writer | Closed-book old / new / unsure / other | Eligible (old ≥ 25%) "
             "| Judged contradicted | Of those: old / other / not wrong "
             "| Memory-driven wrong (Wilson) |",
             "|---|---|---|---|---|---|"]
    for short, r in res4.items():
        c, w = r.closed, r.with_docs
        lines.append(f"| {WRITERS[short]} | {c['old']} / {c['new']} / {c['unsure']} / {c['other']} "
                     f"| {'yes' if r.eligible else 'no'} | {r.contradicted} "
                     f"| {w['old']} / {w['other']} / {w['not_wrong']} "
                     f"| {pct(len(r.memory_wrong), r.changed)} |")
    eligible = [s for s, r in res4.items() if r.eligible]
    groups = [res4[s].flags for s in eligible]
    lines.append("")
    if len(groups) >= 2:
        stat, df = chi_square([[sum(g), len(g) - sum(g)] for g in groups])
        p_asym = chi2_sf(stat, df) if df else 1.0
        lines.append(f"Chi-square across eligible writers ({', '.join(eligible)}): "
                     f"{stat:.2f}, df {df}, p = {p_asym:.4f} (asymptotic); "
                     f"permutation p = {permutation_p(groups):.4f} ({PERM:,} shuffles, "
                     f"seed {PERM_SEED}). Expected counts are small, so the permutation p "
                     "is the one to read.")
    else:
        lines.append("Fewer than two eligible writers: no test.")
    lines.append("")
    for short, r in res4.items():
        lines.append(f"- {short} memory-driven wrong: {', '.join(r.memory_wrong) or 'none'}; "
                     f"judged contradicted but labelled not wrong: "
                     f"{', '.join(r.not_wrong) or 'none'}")
    return lines


def render_h5(rows: list[dict[str, str]], res4: dict[str, WriterH4]) -> list[str]:
    lines = ["## H5: coverage vs faithfulness, AUROC for *correct*", "",
             f"Answered, judged rows; paired bootstrap over questions, {BOOT:,} resamples, "
             f"seed {BOOT_SEED}. Confirmed if the interval of the difference lies above 0.", "",
             "| Set | Rows | Not correct | AUROC coverage | AUROC faithfulness | Difference "
             "| Interval |",
             "|---|---|---|---|---|---|---|"]
    base = scored_rows(rows)
    not_wrong = {(s, q) for s, r in res4.items() for q in r.not_wrong}

    def row5(name: str, sample: list[Scored]) -> str:
        r = h5(sample)
        return (f"| {name} | {r.n} | {r.wrong} | {f3(r.coverage)} | {f3(r.faithfulness)} "
                f"| {f3(r.diff)} | {f3(r.lo)} to {f3(r.hi)} |")

    lines.append(row5("**Pooled (primary)**", base))
    for short in WRITERS:
        lines.append(row5(short, [s for s in base if s.writer == short]))
    lines.append(row5("Pooled, without design-fact overlap", [s for s in base if not s.overlap]))
    corrected = scored_rows(rows, not_wrong)
    lines.append(row5("Pooled, 'not wrong' labels counted correct", corrected))
    # Exploratory (added after the reviewer-2 pass, 2027-01-02): per-writer robustness.
    for short in WRITERS:
        lines.append(row5(f"{short}, 'not wrong' counted correct (exploratory)",
                          [s for s in corrected if s.writer == short]))
    lo = h5(base).lo
    verdict = "confirmed" if lo is not None and lo > 0 else "not confirmed"
    return [*lines, "", f"**H5 {verdict}** on the primary pooled set.", ""]


def render_h6_rq3(rows: list[dict[str, str]]) -> list[str]:
    r6 = h6(rows)
    both = "confirmed" if r6["p"] < 0.05 and r6["upper"] < 0.05 else "not confirmed"
    lines = ["## H6: fixes 1 and 2 on Gemini, 120 paired questions", "",
             f"- Incomplete: {r6['inc_off']} off, {r6['inc_on']} on; better {r6['better']}, "
             f"worse {r6['worse']}; one-sided exact McNemar p = {r6['p']:.4f}.",
             f"- Answers with an unsupported claim: {r6['u_off']} off, {r6['u_on']} on; change "
             f"{100 * r6['change']:+.1f} points, upper end of the 95% interval "
             f"{100 * r6['upper']:+.1f} (must be under +5).",
             f"- **H6 {both}** (both parts must hold).", "",
             "## RQ3 (exploratory): unsupported side details, fixes off", "",
             "| Writer | Answered with claims | With an unsupported claim | Unsupported claims |",
             "|---|---|---|---|"]
    for short, (n, k, total) in rq3(rows).items():
        lines.append(f"| {WRITERS[short]} | {n} | {k} | {total} |")
    return lines


def render(rows: list[dict[str, str]], labels: Labels) -> str:
    res4 = h4(rows, labels)
    lines = ["# A2 analysis: H4, H5, H6 and RQ3", "",
             "Written by `scripts/r2_analysis.py`; do not edit by hand. Inputs: "
             "`per_question.csv` and `eval_data/research/r2/labels/`. Intervals are 95%.", "",
             *render_h4(res4), "", *render_h5(rows, res4), *render_h6_rq3(rows)]
    return "\n".join(lines) + "\n"


def build(root: Path) -> str:
    return render(read_table(root), read_labels(root))


def main(argv: list[str] | None = None, root: Path = ROOT,
         out: Callable[[str], None] = print) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else "")
    parser.add_argument("--check", action="store_true",
                        help="rebuild in memory; exit 1 if the committed analysis differs")
    args = parser.parse_args(argv)
    try:
        text = build(root)
    except AnalysisError as e:
        print(f"r2_analysis: {e}", file=sys.stderr)
        return 1
    target = root / OUT
    if args.check:
        if not target.exists() or target.read_text(encoding="utf-8") != text:
            print(f"r2_analysis: {OUT} is not current (run scripts/r2_analysis.py)",
                  file=sys.stderr)
            return 1
        out("analysis is current")
        return 0
    target.write_text(text, encoding="utf-8")
    out(text.rstrip("\n"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
