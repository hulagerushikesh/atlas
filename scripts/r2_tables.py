#!/usr/bin/env python3
"""
r2_tables.py — one per-question table for the preprint's test-set runs (amendment A2).

    python scripts/r2_tables.py           # rebuild eval_data/research/r2/tables/*
    python scripts/r2_tables.py --check   # exit 1 if the committed tables are stale

Reads every stored test-set run and writes one row per question × writer × mode ×
fixes × condition, with the frozen question's labels beside that run's answer
status and stored scores. The analysis reads this table, never the raw files.

Inputs:
    eval_data/reports/r2-*.json               Gemini runs written by run_eval.py
    eval_data/research/r2/test__*.jsonl       local writers, retrieval (r2_study local)
    eval_data/research/r2/test-closed__*.jsonl local writers, closed-book (r2_study closed)

Free and offline: no model is called and nothing is re-judged. A value the
stored files do not hold is left empty and the summary says why, never guessed.
Every check runs before anything is written, so a failed run leaves the
committed table as it was.
"""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "src"))
sys.path.insert(0, str(_HERE))

import r2_study as study  # noqa: E402

from atlas.evaluation.dataset import dataset_fingerprint  # noqa: E402
from atlas.interfaces.evaluator import EvalDataset  # noqa: E402
from atlas.orchestration.generator import is_out_of_scope_message, is_refusal  # noqa: E402

REPORTS = Path("eval_data/reports")
TABLES = study.OUT_DIR / "tables"
CSV_PATH = TABLES / "per_question.csv"
SUMMARY_PATH = TABLES / "summary.md"
DATASET_NAME = "drift_test_v1"
GEMINI_MODEL = "gemini-3.1-flash-lite"  # the live pipeline's chat model (deploy_gcp.sh)

# Step A ran before run_eval.py recorded `keyword_store=` and `fixes=` in the
# description, and it ran with the in-memory keyword store (wrong index), so it
# is exploratory. Its fixes were off (docs/research/step-a-results.md). This one
# file, by name, gets those values; any other report missing `fixes=` stops.
STEP_A_EXCEPTION = {"r2-stepA_20261230-134516.json": {"fixes": "none", "keyword_store": "memory"}}

QUESTION_COLS = ["id", "category", "drift", "hard_kind", "multi_page", "design_fact_overlap",
                 "human_edited", "n_key_facts"]
RUN_COLS = ["writer", "writer_digest", "mode", "fixes", "keyword_store", "condition",
            "run_name", "source_file", "run_time"]
METRICS = ["faithfulness", "coverage", "answer_correctness", "answer_correct",
           "context_recall", "context_precision", "answer_relevance"]
COUNT_COLS = ["facts_present", "facts_missing", "facts_contradicted", "facts_total",
              "claims_total", "claims_unsupported", "key_facts_missing", "key_facts_contradicted"]
COLUMNS = QUESTION_COLS + RUN_COLS + ["status"] + METRICS + COUNT_COLS + ["a2_label", "a2_note"]
KEY = ("id", "writer", "mode", "fixes", "condition")

_TS = re.compile(r"_(\d{4})(\d{2})(\d{2})-(\d{2})(\d{2})(\d{2})\.json$")
_FACTS = re.compile(r"^(\d+)/(\d+) reference facts present, (\d+) missing, (\d+) contradicted\.")
_CLAIMS = re.compile(r"^Score [0-9.]+ over (\d+) claims\.( All claims supported\.$| Unsupported: )",
                     re.DOTALL)
_ALL_KEY = re.compile(r"^All (\d+) key facts stated\.$")
_FIX_TAG = re.compile(r"__fix(\w+)\.jsonl$")
# Stored reasoning that holds no counts on purpose (out-of-scope and refused rows).
_NO_COUNTS = ("Out-of-scope row:", "Pipeline refused", "Out of scope:", "Refused a question")


class TableError(Exception):
    """A stored input the table cannot be built from; the message names the file."""


@dataclass
class Build:
    rows: list[dict[str, str]] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)   # one summary line per input file
    missing: list[str] = field(default_factory=list)   # empty columns and why
    ignored: list[str] = field(default_factory=list)
    parse_misses: Counter[str] = field(default_factory=Counter)
    # r2_judge reports: answer file name -> the sha256 it scored.
    judged: dict[str, str] = field(default_factory=dict)
    # KEY of every row an r2_judge report scored: it replaces the answer file's row.
    replayed: set[tuple[str, ...]] = field(default_factory=set)


# ── pure pieces (tested) ──────────────────────────────────────────────────────


def fmt(value: Any) -> str:
    """One CSV cell: booleans lower-case, floats as stored, missing as empty."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        return repr(value)
    return str(value)


def status_of(answer: str) -> str:
    """The pipeline's own rules, in the order is_non_answer applies them."""
    if is_out_of_scope_message(answer):
        return "out_of_scope"
    return "refused" if is_refusal(answer) else "answered"


def parse_description(text: str) -> dict[str, str]:
    """`chat=x embed=y …` → {'chat': 'x', …}; tokens without '=' are skipped."""
    out = {}
    for token in text.split():
        key, sep, value = token.partition("=")
        if sep:
            out[key] = value
    return out


def run_time(file_name: str) -> str:
    m = _TS.search(file_name)
    if not m:
        raise TableError(f"{file_name}: no _YYYYMMDD-HHMMSS run time in the file name")
    y, mo, d, h, mi, s = m.groups()
    return f"{y}-{mo}-{d} {h}:{mi}:{s}"


def answer_correctness_counts(reasoning: str) -> dict[str, int] | None:
    m = _FACTS.match(reasoning)
    if not m:
        return None
    present, total, missing, contradicted = (int(g) for g in m.groups())
    return {"facts_present": present, "facts_total": total,
            "facts_missing": missing, "facts_contradicted": contradicted}


def faithfulness_counts(reasoning: str) -> dict[str, int] | None:
    """claims_total, and claims_unsupported when the stored list parses.
    None when the reasoning is not the judge's pattern at all."""
    m = _CLAIMS.match(reasoning)
    if not m:
        return None
    out = {"claims_total": int(m.group(1))}
    if m.group(2).startswith(" All"):
        out["claims_unsupported"] = 0
        return out
    try:
        listed = ast.literal_eval(reasoning[m.end():])
    except (ValueError, SyntaxError):
        return out
    if isinstance(listed, list):
        out["claims_unsupported"] = len(listed)
    return out


def key_fact_counts(reasoning: str, facts: list[str]) -> dict[str, int] | None:
    """Counts from answer_correct's reasoning, matched fact by fact in order
    (`<fact> (missing)` / `<fact> (contradicted)` joined by '; '), because a
    fact may itself contain '; '. None when the reasoning does not parse."""
    if _ALL_KEY.match(reasoning):
        return {"key_facts_missing": 0, "key_facts_contradicted": 0}
    prefix = "Not stated: "
    if not reasoning.startswith(prefix):
        return None
    rest = reasoning[len(prefix):]
    counts = {"missing": 0, "contradicted": 0}
    for fact in facts:
        for verdict in ("missing", "contradicted"):
            part = f"{fact} ({verdict})"
            if rest == part or rest.startswith(part + "; "):
                counts[verdict] += 1
                rest = rest[len(part) + 2:] if rest != part else ""
                break
        if not rest:
            break
    if rest or not counts["missing"] + counts["contradicted"]:
        return None
    return {"key_facts_missing": counts["missing"],
            "key_facts_contradicted": counts["contradicted"]}


def a2_label(row: dict[str, str], metric: dict[str, Any] | None, has_metric: bool,
             local: bool) -> tuple[str, str]:
    """(label, note) under A2, from answer_correct only (never answer_correctness)."""
    if local:
        return "", "not scored yet"
    if not has_metric:
        return "", "no answer_correct in this report"
    if row["category"] == "out_of_scope":
        return "", "not applicable: out of scope"
    if metric is None or not metric.get("applicable", True):
        return "", "answer_correct not applicable"
    if row["status"] != "answered":
        return "", "refused"
    if row["key_facts_contradicted"] not in ("", "0"):
        return "", "contradicted: needs closed-book comparison"
    if float(metric["score"]) == 1.0:
        return "correct", ""
    if row["key_facts_missing"] not in ("", "0"):
        return "incomplete", ""
    return "", "answer_correct reasoning not parsed"


def question_cols(sample: dict[str, Any]) -> dict[str, str]:
    meta = sample["metadata"]
    facts = meta.get("key_facts")
    return {"id": sample["id"], "category": fmt(meta.get("category")),
            "drift": fmt(meta.get("drift")), "hard_kind": fmt(meta.get("hard_kind")),
            "multi_page": fmt(meta.get("multi_page")),
            "design_fact_overlap": fmt(meta.get("design_fact_overlap")),
            "human_edited": fmt(meta.get("human_edited")),
            "n_key_facts": "" if facts is None else str(len(facts))}


def _check_question(frozen: dict[str, dict[str, Any]], name: str, qid: str,
                    question: str) -> None:
    if qid not in frozen:
        raise TableError(f"{name}: {qid} is not in the frozen test set")
    if frozen[qid]["question"] != question:
        raise TableError(f"{name}: {qid} question text differs from the frozen test set")


def report_rows(report: dict[str, Any], name: str, frozen: dict[str, dict[str, Any]],
                build: Build) -> list[dict[str, str]]:
    """Rows for one run_eval.py report. *name* is the repo-relative path."""
    file_name = Path(name).name
    if report.get("dataset_name") != DATASET_NAME:
        raise TableError(f"{name}: dataset_name is {report.get('dataset_name')!r}, "
                         f"not {DATASET_NAME}")
    samples = report["sample_results"]
    for s in samples:
        _check_question(frozen, name, s["sample_id"], s["question"])
    subset = EvalDataset.model_validate({"name": DATASET_NAME, "samples": [
        frozen[i] for i in sorted({s["sample_id"] for s in samples})]})
    if dataset_fingerprint(subset) != report.get("dataset_fingerprint"):
        raise TableError(f"{name}: dataset fingerprint does not match the frozen test set "
                         "restricted to this report's ids")

    config = report["pipeline_config"]
    desc = parse_description(config.get("description", ""))
    if "chat" not in desc:
        raise TableError(f"{name}: no chat= in pipeline_config.description (writer unknown)")
    if "fixes" in desc:
        fixes, keyword_store = desc["fixes"], desc.get("keyword_store")
    elif file_name in STEP_A_EXCEPTION:
        fixes = STEP_A_EXCEPTION[file_name]["fixes"]
        keyword_store = STEP_A_EXCEPTION[file_name]["keyword_store"]
    else:
        raise TableError(f"{name}: no fixes= in pipeline_config.description")
    if fixes not in study.FIXES:
        raise TableError(f"{name}: fixes={fixes} is not one of {sorted(study.FIXES)}")
    if not keyword_store:
        raise TableError(f"{name}: no keyword_store= in pipeline_config.description")
    if keyword_store not in ("memory", "qdrant"):
        raise TableError(f"{name}: keyword_store={keyword_store} is not memory or qdrant")
    overrides = config.get("overrides") or {}
    for key, on in zip(("generator.answer_supported_part", "generator.strict_details"),
                       study.FIXES[fixes], strict=True):
        if key in overrides and bool(overrides[key]) != on:
            raise TableError(f"{name}: override {key}={overrides[key]} disagrees with "
                             f"fixes={fixes}")
    condition = ("exploratory: keyword_store=memory" if keyword_store == "memory" else "final")
    digest = ""
    if desc.get("writer") == "local":
        # An r2_judge report: a local writer's saved answers, scored by the judges.
        digest = desc.get("digest", "")
        # The serving model has no digest; it is replayed only with fixes on (step C).
        served = desc["chat"] == GEMINI_MODEL and digest == "none" and fixes != "none"
        if not served and digest != study.WRITERS.get(desc["chat"]):
            raise TableError(f"{name}: digest is not the A2 pin for {desc['chat']}")
        digest = "" if served else digest
        answers, sha = desc.get("answers", ""), desc.get("answers_sha", "")
        if answers != study.out_path("test", desc["chat"], fixes).name or not sha:
            raise TableError(f"{name}: answers={answers} is not the writer's answer file")
        if build.judged.setdefault(answers, sha) != sha:
            raise TableError(f"{name}: scored a different version of {answers}")
    run = {"writer": desc["chat"], "writer_digest": digest, "mode": "retrieval", "fixes": fixes,
           "keyword_store": keyword_store, "condition": condition,
           "run_name": fmt(config.get("name")), "source_file": name,
           "run_time": run_time(file_name)}

    present = {m["metric_name"] for s in samples for m in s["metrics"]}
    rows = []
    for s in samples:
        sample = frozen[s["sample_id"]]
        row = {c: "" for c in COLUMNS}
        row.update(question_cols(sample))
        row.update(run)
        row["status"] = status_of(s["generated_answer"])
        by_name = {m["metric_name"]: m for m in s["metrics"]}
        for metric in METRICS:
            m = by_name.get(metric)
            if m is not None and m.get("applicable", True):
                row[metric] = fmt(m["score"])
        _fill_counts(row, by_name, sample, build, name)
        row["a2_label"], row["a2_note"] = a2_label(
            row, by_name.get("answer_correct"), "answer_correct" in present, local=False)
        rows.append(row)
    if desc.get("writer") == "local":
        build.replayed |= {tuple(r[k] for k in KEY) for r in rows}

    absent = [m for m in METRICS if m not in present]
    if absent:
        why = ", ".join(f"`{m}` (not in this report)" for m in absent)
        if "answer_correct" in absent:
            why += ", `a2_label` (needs answer_correct)"
        build.missing.append(f"- `{name}`: {why}")
    build.sources.append(f"- `{name}`: {len(rows)} rows, run {run['run_time']}, "
                         f"{run['writer']} / {fixes} / keyword_store={keyword_store}")
    return rows


def _fill_counts(row: dict[str, str], by_name: dict[str, dict[str, Any]],
                 sample: dict[str, Any], build: Build, name: str) -> None:
    facts: list[str] = sample["metadata"].get("key_facts") or []
    for metric in ("answer_correctness", "faithfulness", "answer_correct"):
        m = by_name.get(metric)
        if m is None or not m.get("applicable", True):
            continue
        reasoning: str = m.get("reasoning", "")
        counts = (answer_correctness_counts(reasoning) if metric == "answer_correctness"
                  else faithfulness_counts(reasoning) if metric == "faithfulness"
                  else key_fact_counts(reasoning, facts))
        if counts is None:
            # Refusal and out-of-scope rows state no counts by design; anything
            # else is wording this script does not know, so the summary shows it.
            if not reasoning.startswith(_NO_COUNTS):
                build.parse_misses[f"`{name}`: {metric}"] += 1
            continue
        for k, v in counts.items():
            row[k] = str(v)
        if metric == "faithfulness" and "claims_unsupported" not in counts:
            build.parse_misses[f"`{name}`: faithfulness Unsupported list"] += 1


def local_rows(lines: list[str], name: str, frozen: dict[str, dict[str, Any]],
               build: Build) -> list[dict[str, str]]:
    """Rows for one r2_study answer file: status only, scores empty."""
    file_name = Path(name).name
    closed = file_name.startswith("test-closed__")
    parsed = []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            parsed.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise TableError(f"{name}: line {n} is not valid JSON ({e.msg})") from None
    if not closed:
        if any("fixes" not in r for r in parsed):
            raise TableError(f"{name}: a retrieval row has no fixes field")
        if len({r["fixes"] for r in parsed}) > 1:
            raise TableError(f"{name}: rows have different fixes values")
        tag = _FIX_TAG.search(file_name)
        named = tag.group(1) if tag else "none"
        if parsed and parsed[0]["fixes"] != named:
            raise TableError(f"{name}: fixes={parsed[0]['fixes']} disagrees with the file "
                             f"name (fixes={named})")
    rows = []
    for r in parsed:
        _check_question(frozen, name, r["id"], r["question"])
        model = r.get("model")
        # The serving model has no local digest: it is allowed closed-book, or
        # replaying its own passages with fixes on (step C), and only as the model
        # the live pipeline uses (study.GEMINI run).
        served = (model == GEMINI_MODEL and r.get("digest") is None
                  and (closed or r.get("fixes") not in (None, "none")))
        if not served and (model not in study.WRITERS
                           or r.get("digest") != study.WRITERS[model]):
            raise TableError(f"{name}: {r['id']} digest is not the A2 pin for {model}")
        fixes = "n/a" if closed else r["fixes"]
        expected = (study.out_path("test-closed", model) if closed
                    else study.out_path("test", model, fixes)).name
        if expected != file_name:
            raise TableError(f"{name}: row for {model} / fixes={fixes} belongs in {expected}")
        row = {c: "" for c in COLUMNS}
        row.update(question_cols(frozen[r["id"]]))
        # A local retrieval row reuses a live report's passages; that report says
        # which keyword store found them (all of TEST_REPORTS ran on qdrant).
        if not closed:
            source = r.get("passages_from")
            if source not in {p.name for p in study.TEST_REPORTS}:
                raise TableError(f"{name}: {r['id']} passages_from={source} is not one of "
                                 "the live test reports")
            row["keyword_store"] = "qdrant"
        row.update({"writer": model, "writer_digest": r["digest"] or "",
                    "mode": "closed_book" if closed else "retrieval", "fixes": fixes,
                    "condition": "final", "run_name": Path(name).stem, "source_file": name,
                    "run_time": fmt(r.get("at")), "status": status_of(r["answer"])})
        row["a2_label"], row["a2_note"] = a2_label(row, None, False, local=True)
        rows.append(row)
    kind = "serving" if rows and rows[0]["writer"] == GEMINI_MODEL else "local"
    build.sources.append(f"- `{name}`: {len(rows)} rows, {kind} writer, "
                         f"{'closed-book' if closed else 'retrieval'}")
    if rows:
        build.missing.append(f"- `{name}`: every score, count and `a2_label` column "
                             "(local answers are not scored yet)")
    return rows


def check_duplicates(rows: list[dict[str, str]]) -> None:
    seen: dict[tuple[str, ...], str] = {}
    for row in rows:
        key = tuple(row[k] for k in KEY)
        if key in seen:
            where = (row["source_file"] if seen[key] == row["source_file"]
                     else f"{seen[key]} and {row['source_file']}")
            raise TableError(f"{where}: {' × '.join(key)} appears twice")
        seen[key] = row["source_file"]


def render_csv(rows: list[dict[str, str]]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    for row in sorted(rows, key=lambda r: tuple(r[k] for k in KEY)):
        writer.writerow(row)
    return out.getvalue()


def render_summary(build: Build, frozen: dict[str, dict[str, Any]]) -> str:
    n_changed = sum(1 for s in frozen.values() if s["metadata"]["drift"] == "changed")
    groups: dict[tuple[str, ...], list[dict[str, str]]] = {}
    for row in build.rows:
        groups.setdefault(tuple(row[k] for k in KEY[1:]), []).append(row)
    lines = ["# Per-question tables: summary", "",
             "Written by `scripts/r2_tables.py`; do not edit by hand. Rows are in "
             "`per_question.csv`.", "", "## Coverage", "",
             "| writer | mode | fixes | condition | covered | answered | refused | out_of_scope |",
             "|---|---|---|---|---|---|---|---|"]
    if not groups:
        lines.append("| (no test-set runs yet) | | | | | | | |")
    for (writer, mode, fixes, condition), rows in sorted(groups.items()):
        ids = {r["id"] for r in rows}
        covered = f"{len(ids)} of {len(frozen)} covered"
        if mode == "closed_book":
            changed = sum(1 for r in rows if r["drift"] == "changed")
            covered += f" ({changed} of {n_changed} changed)"
        status = Counter(r["status"] for r in rows)
        lines.append(f"| {writer} | {mode} | {fixes} | {condition} | {covered} | "
                     f"{status['answered']} | {status['refused']} | {status['out_of_scope']} |")
    lines += ["", "## Sources", ""] + (sorted(build.sources) or ["- none"])
    lines += ["", "## Empty columns (input does not exist yet)", "",
              "A metric marked not applicable on a row is also empty, never 0.", ""]
    lines += sorted(build.missing) or ["- none"]
    lines += ["", "## Reasoning that did not parse", ""]
    lines += [f"- {k}: {v}" for k, v in sorted(build.parse_misses.items())] or ["- none"]
    lines += ["", "## Ignored files", ""] + (sorted(build.ignored) or ["- none"])
    return "\n".join(lines) + "\n"


# ── files ─────────────────────────────────────────────────────────────────────


def study_sha(text: str) -> str:
    """Same hash r2_judge records as answers_sha."""
    return hashlib.sha256(text.encode()).hexdigest()


def build_tables(root: Path) -> dict[Path, str]:
    """Everything the command writes, keyed by repo-relative path. Raises TableError."""
    data = (root / study.TEST_SET).read_bytes()
    if not study.frozen_ok(data, (root / study.TEST_HASH).read_text()):
        raise TableError(f"{study.TEST_SET}: does not match {study.TEST_HASH}")
    frozen = {s["id"]: s for s in json.loads(data)["samples"]}
    build = Build()
    for path in sorted((root / REPORTS).glob("r2-*.json")):
        name = path.relative_to(root).as_posix()
        try:
            report = json.loads(path.read_text())
        except json.JSONDecodeError as e:
            raise TableError(f"{name}: not valid JSON ({e.msg})") from None
        build.rows += report_rows(report, name, frozen, build)
    # Only the top level: the tables themselves live in a subfolder.
    for path in sorted((root / study.OUT_DIR).glob("*.jsonl")):
        name = path.relative_to(root).as_posix()
        if path.name.startswith(("test__", "test-closed__")):
            build.rows += local_rows(path.read_text().splitlines(), name, frozen, build)
        else:
            build.ignored.append(f"- `{name}`: not a test-set file")
    for answers, sha in build.judged.items():
        local = root / study.OUT_DIR / answers
        if not local.exists() or study_sha(local.read_text()) != sha:
            raise TableError(f"{answers}: changed since it was judged (answers_sha differs)")
    # A judged report carries the same answers with scores; it replaces the
    # unscored rows from the answer file it names.
    build.rows = [r for r in build.rows
                  if not (r["source_file"].startswith(study.OUT_DIR.as_posix())
                          and tuple(r[k] for k in KEY) in build.replayed)]
    check_duplicates(build.rows)
    return {CSV_PATH: render_csv(build.rows), SUMMARY_PATH: render_summary(build, frozen)}


def write_tables(root: Path, files: dict[Path, str]) -> None:
    """Temp file then rename, so a reader never sees half a table."""
    for rel, text in files.items():
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.")
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, target)


def main(argv: list[str] | None = None, root: Path = _HERE.parent) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else "")
    parser.add_argument("--check", action="store_true",
                        help="rebuild in memory; exit 1 if the committed tables differ")
    args = parser.parse_args(argv)
    try:
        files = build_tables(root)
    except TableError as e:
        print(f"r2_tables: {e}", file=sys.stderr)
        return 1
    if args.check:
        stale = [rel for rel, text in files.items()
                 if not (root / rel).exists() or (root / rel).read_bytes() != text.encode()]
        for rel in stale:
            print(f"r2_tables: {rel} is not current (run scripts/r2_tables.py)",
                  file=sys.stderr)
        if not stale:
            print("tables are current")
        return 1 if stale else 0
    write_tables(root, files)
    print(files[SUMMARY_PATH], end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
