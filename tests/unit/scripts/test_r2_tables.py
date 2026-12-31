"""Per-question tables for the preprint's test-set runs (scripts/r2_tables.py)."""

from __future__ import annotations

import csv
import io
import json
import shutil
import socket
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r2_study as study  # noqa: E402
import r2_tables as tables  # noqa: E402

from atlas.evaluation.dataset import dataset_fingerprint  # noqa: E402
from atlas.interfaces.evaluator import EvalDataset  # noqa: E402
from atlas.orchestration.generator import OUT_OF_SCOPE_MSG  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
STEP_A = "r2-stepA_20261230-134516.json"
STEP_A_IDS = ROOT / "eval_data/research/drift_test_stepA.ids"
FROZEN = {s["id"]: s for s in json.loads((ROOT / study.TEST_SET).read_text())["samples"]}
NEW_DESC = ("chat=gemini-3.1-flash-lite embed=gemini-embedding-001@1536 namespace=duckdb "
            "keyword_store=qdrant fixes=none")


# ── fixtures ────────────────────────────────────────────────────────────────


def _root(tmp_path: Path, step_a: bool = True) -> Path:
    """A repo-shaped folder holding the frozen test set and, optionally, step A."""
    for rel in (study.TEST_SET, study.TEST_HASH):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    (tmp_path / tables.REPORTS).mkdir(parents=True, exist_ok=True)
    (tmp_path / study.OUT_DIR).mkdir(parents=True, exist_ok=True)
    if step_a:
        shutil.copy(ROOT / tables.REPORTS / STEP_A, tmp_path / tables.REPORTS / STEP_A)
    return tmp_path


def _metric(name: str, score: float, reasoning: str = "", applicable: bool = True
            ) -> dict[str, Any]:
    return {"metric_name": name, "score": score, "reasoning": reasoning, "applicable": applicable}


def _report(ids: list[str], description: str = NEW_DESC, answer: str = "An answer [1].",
            metrics: list[dict[str, Any]] | None = None, **config: Any) -> dict[str, Any]:
    subset = EvalDataset.model_validate({"name": "drift_test_v1",
                                         "samples": [FROZEN[i] for i in sorted(set(ids))]})
    return {
        "pipeline_config": {"name": "fixture", "description": description,
                            "overrides": config.get("overrides", {})},
        "dataset_name": "drift_test_v1",
        "dataset_fingerprint": dataset_fingerprint(subset),
        "sample_results": [
            {"sample_id": i, "question": FROZEN[i]["question"], "generated_answer": answer,
             "retrieved_chunk_ids": ["c1"],
             "metrics": metrics if metrics is not None else [_metric("faithfulness", 1.0)]}
            for i in ids],
    }


def _put(root: Path, name: str, report: dict[str, Any]) -> None:
    (root / tables.REPORTS / name).write_text(json.dumps(report))


def _local(root: Path, name: str, rows: list[dict[str, Any]]) -> None:
    (root / study.OUT_DIR / name).write_text("".join(json.dumps(r) + "\n" for r in rows))


def _local_row(qid: str, model: str = "qwen2.5:3b", **extra: Any) -> dict[str, Any]:
    return {"id": qid, "question": FROZEN[qid]["question"], "model": model,
            "digest": study.WRITERS[model], "answer": "An answer [1].",
            "at": "2027-01-02 10:00:00",
            "passages_from": study.TEST_REPORTS[0].name, **extra}


def _rows(root: Path) -> list[dict[str, str]]:
    text = (root / tables.CSV_PATH).read_text()
    return list(csv.DictReader(io.StringIO(text)))


def _built(root: Path) -> list[dict[str, str]]:
    assert tables.main([], root) == 0
    return _rows(root)


def _step_a_ids() -> set[str]:
    import run_eval

    return run_eval.only_ids(STEP_A_IDS.read_text())


# ── today's data (AC1, AC3–AC8) ─────────────────────────────────────────────


def test_builds_offline_with_sockets_blocked(tmp_path: Path,
                                             monkeypatch: pytest.MonkeyPatch) -> None:
    root = _root(tmp_path)

    def no_network(*a: Any, **k: Any) -> None:
        raise AssertionError("network used")

    monkeypatch.setattr(socket, "socket", no_network)
    assert tables.main([], root) == 0


def test_todays_table_is_step_a_only(tmp_path: Path) -> None:
    root = _root(tmp_path)
    for f in (ROOT / study.OUT_DIR).glob("design__*.jsonl"):
        shutil.copy(f, root / study.OUT_DIR / f.name)
    rows = _built(root)
    assert len(rows) == 40
    assert {r["id"] for r in rows} == _step_a_ids()
    for r in rows:
        assert (r["writer"], r["mode"], r["fixes"], r["keyword_store"], r["condition"]) == (
            "gemini-3.1-flash-lite", "retrieval", "none", "memory",
            "exploratory: keyword_store=memory")
        assert r["run_time"] == "2026-12-30 13:45:16"
    summary = (root / tables.SUMMARY_PATH).read_text()
    assert "40 of 120 covered" in summary
    for f in ("design__gemma3_4b", "design__llama3.2_latest", "design__qwen2.5_3b",
              "design__qwen2.5_3b__fix12"):
        assert f"`eval_data/research/r2/{f}.jsonl`: not a test-set file" in summary


def test_todays_statuses(tmp_path: Path) -> None:
    rows = _built(_root(tmp_path))
    counts: dict[str, int] = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    assert counts == {"answered": 36, "out_of_scope": 3, "refused": 1}


def test_question_columns_equal_the_frozen_set(tmp_path: Path) -> None:
    for r in _built(_root(tmp_path)):
        meta = FROZEN[r["id"]]["metadata"]
        for col in ("category", "drift", "hard_kind"):
            assert r[col] == meta[col]
        for col in ("multi_page", "design_fact_overlap", "human_edited"):
            assert r[col] == ("true" if meta[col] else "false")
        facts = meta.get("key_facts")
        assert r["n_key_facts"] == ("" if facts is None else str(len(facts)))


def test_column_means_equal_the_reports_aggregates(tmp_path: Path) -> None:
    rows = _built(_root(tmp_path))
    aggregate = json.loads((ROOT / tables.REPORTS / STEP_A).read_text())["aggregate_scores"]
    for metric, value in aggregate.items():
        cells = [float(r[metric]) for r in rows if r[metric] != ""]
        assert round(sum(cells) / len(cells), 4) == value, metric


def test_counts_from_todays_reasoning(tmp_path: Path) -> None:
    rows = _built(_root(tmp_path))
    with_facts = [r for r in rows if r["facts_total"] != ""]
    assert len(with_facts) == 35
    assert sum(int(r["facts_contradicted"]) for r in with_facts) == 1
    assert sum(int(r["claims_unsupported"]) for r in rows if r["claims_unsupported"]) == 3


def test_no_a2_label_today(tmp_path: Path) -> None:
    root = _root(tmp_path)
    rows = _built(root)
    assert all(r["answer_correct"] == "" and r["a2_label"] == "" for r in rows)
    assert {r["a2_note"] for r in rows} == {"no answer_correct in this report"}
    summary = (root / tables.SUMMARY_PATH).read_text()
    assert "`answer_correct` (not in this report), `a2_label`" in summary


# ── byte-identical and --check (AC2) ────────────────────────────────────────


def test_two_builds_are_byte_identical(tmp_path: Path) -> None:
    root = _root(tmp_path)
    assert tables.main([], root) == 0
    first = {p: (root / p).read_bytes() for p in (tables.CSV_PATH, tables.SUMMARY_PATH)}
    assert tables.main([], root) == 0
    assert first == {p: (root / p).read_bytes() for p in first}
    assert b"\r" not in first[tables.CSV_PATH]


def test_check_passes_after_build_and_fails_after_one_byte(tmp_path: Path) -> None:
    root = _root(tmp_path)
    assert tables.main(["--check"], root) == 1  # nothing built yet
    assert tables.main([], root) == 0
    assert tables.main(["--check"], root) == 0
    path = root / tables.CSV_PATH
    data = bytearray(path.read_bytes())
    data[-2] = ord("X") if data[-2] != ord("X") else ord("Y")
    path.write_bytes(bytes(data))
    assert tables.main(["--check"], root) == 1


# ── counts and labels (AC7, AC8) ────────────────────────────────────────────


def test_unexpected_reasoning_leaves_counts_empty() -> None:
    assert tables.answer_correctness_counts("Something else entirely.") is None
    assert tables.faithfulness_counts("Judge listed no claims.") is None
    assert tables.key_fact_counts("Out of scope: refused.", ["a"]) is None
    assert tables.key_fact_counts("Not stated: b (missing)", ["a"]) is None


def test_unparseable_unsupported_list_keeps_the_claim_total() -> None:
    assert tables.faithfulness_counts("Score 0.50 over 2 claims. Unsupported: ['x'") == {
        "claims_total": 2}
    assert tables.faithfulness_counts("Score 0.50 over 2 claims. Unsupported: ['x; y']") == {
        "claims_total": 2, "claims_unsupported": 1}


def test_key_fact_with_semicolon_is_matched_whole() -> None:
    facts = ["it returns 1; not 2", "it is fast"]
    counts = tables.key_fact_counts("Not stated: it returns 1; not 2 (missing); "
                                    "it is fast (contradicted)", facts)
    assert counts == {"key_facts_missing": 1, "key_facts_contradicted": 1}


def _labelled(tmp_path: Path, qid: str, metric: dict[str, Any],
              answer: str = "An answer [1].") -> dict[str, str]:
    root = _root(tmp_path, step_a=False)
    _put(root, "r2-b1_20270102-100000.json", _report([qid], answer=answer, metrics=[metric]))
    (row,) = _built(root)
    return row


def _answerable(n_facts: int = 1) -> str:
    return next(i for i, s in FROZEN.items() if s["metadata"]["category"] != "out_of_scope"
                and len(s["metadata"].get("key_facts") or []) == n_facts)


def test_label_correct(tmp_path: Path) -> None:
    row = _labelled(tmp_path, _answerable(), _metric("answer_correct", 1.0,
                                                     "All 1 key facts stated."))
    assert (row["a2_label"], row["a2_note"], row["answer_correct"]) == ("correct", "", "1.0")
    assert (row["key_facts_missing"], row["key_facts_contradicted"]) == ("0", "0")


def test_label_incomplete(tmp_path: Path) -> None:
    qid = _answerable(2)
    f1, f2 = FROZEN[qid]["metadata"]["key_facts"]
    row = _labelled(tmp_path, qid, _metric("answer_correct", 0.0, f"Not stated: {f2} (missing)"))
    assert (row["a2_label"], row["key_facts_missing"]) == ("incomplete", "1")


def test_label_contradicted_needs_closed_book(tmp_path: Path) -> None:
    qid = _answerable(1)
    (f,) = FROZEN[qid]["metadata"]["key_facts"]
    row = _labelled(tmp_path, qid, _metric("answer_correct", 0.0,
                                           f"Not stated: {f} (contradicted)"))
    assert (row["a2_label"], row["a2_note"]) == ("", "contradicted: needs closed-book comparison")


def test_label_refused(tmp_path: Path) -> None:
    row = _labelled(tmp_path, _answerable(), _metric(
        "answer_correct", 0.0, "Refused a question the documents answer."),
        answer=OUT_OF_SCOPE_MSG)
    assert (row["status"], row["a2_label"], row["a2_note"]) == ("out_of_scope", "", "refused")


def test_label_out_of_scope_question(tmp_path: Path) -> None:
    qid = next(i for i, s in FROZEN.items() if s["metadata"]["category"] == "out_of_scope")
    row = _labelled(tmp_path, qid, _metric("answer_correct", 1.0, "Out of scope: refused."),
                    answer=OUT_OF_SCOPE_MSG)
    assert (row["a2_label"], row["a2_note"]) == ("", "not applicable: out of scope")
    assert row["answer_correct"] == "1.0"


def test_label_metric_not_applicable(tmp_path: Path) -> None:
    row = _labelled(tmp_path, _answerable(), _metric(
        "answer_correct", 0.0, "Judge returned 0 verdicts for 1 key facts.", applicable=False))
    assert (row["answer_correct"], row["a2_note"]) == ("", "answer_correct not applicable")


def test_not_applicable_score_is_empty_not_stored_value(tmp_path: Path) -> None:
    row = _labelled(tmp_path, _answerable(), _metric("faithfulness", 1.0, "x", applicable=False))
    assert row["faithfulness"] == "" and row["claims_total"] == ""


# ── more runs, no code change (AC9) ─────────────────────────────────────────


def test_second_report_adds_final_rows(tmp_path: Path) -> None:
    root = _root(tmp_path)
    others = sorted(set(FROZEN) - _step_a_ids())
    _put(root, "r2-stepB_20270102-100000.json", _report(others))
    _put(root, "r2-stepA-qdrant_20270103-100000.json", _report(sorted(_step_a_ids())))
    rows = _built(root)
    final = [r for r in rows if r["condition"] == "final"]
    assert len(others) == 80 and len(final) == 120 and len(rows) == 160
    assert {r["keyword_store"] for r in final} == {"qdrant"}
    assert "120 of 120 covered" in (root / tables.SUMMARY_PATH).read_text()


# ── local writers (AC11) ────────────────────────────────────────────────────


def test_local_rows_carry_status_only(tmp_path: Path) -> None:
    root = _root(tmp_path, step_a=False)
    changed = next(i for i, s in FROZEN.items() if s["metadata"]["drift"] == "changed")
    _local(root, "test__qwen2.5_3b__fix12.jsonl", [_local_row("dt-001", fixes="12")])
    _local(root, "test-closed__qwen2.5_3b.jsonl", [_local_row(changed)])
    rows = _built(root)
    assert [(r["mode"], r["fixes"]) for r in sorted(rows, key=lambda r: r["mode"])] == [
        ("closed_book", "n/a"), ("retrieval", "12")]
    for r in rows:
        assert r["status"] == "answered" and r["a2_note"] == "not scored yet"
        assert r["writer"] == "qwen2.5:3b" and r["writer_digest"] == study.WRITERS["qwen2.5:3b"]
        assert all(r[c] == "" for c in tables.METRICS + tables.COUNT_COLS)
    assert "1 of 120 covered (1 of 97 changed)" in (root / tables.SUMMARY_PATH).read_text()


def test_partial_answer_file_skips_blank_lines(tmp_path: Path) -> None:
    root = _root(tmp_path, step_a=False)
    (root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").write_text(
        json.dumps(_local_row("dt-001", fixes="none")) + "\n\n")
    assert len(_built(root)) == 1


def test_tables_folder_is_not_read_as_input(tmp_path: Path) -> None:
    root = _root(tmp_path)
    _built(root)
    (root / tables.TABLES / "test__junk.jsonl").write_text("not json\n")
    assert tables.main([], root) == 0


# ── stops (AC10) ────────────────────────────────────────────────────────────


def _stops(root: Path, capsys: pytest.CaptureFixture[str], needle: str) -> None:
    before = {p: (root / p).read_bytes() for p in (tables.CSV_PATH, tables.SUMMARY_PATH)
              if (root / p).exists()}
    assert tables.main([], root) == 1
    err = capsys.readouterr().err.strip()
    assert len(err.splitlines()) == 1 and needle in err, err
    after = {p: (root / p).read_bytes() for p in (tables.CSV_PATH, tables.SUMMARY_PATH)
             if (root / p).exists()}
    assert after == before


@pytest.fixture
def built_root(tmp_path: Path) -> Path:
    root = _root(tmp_path)
    assert tables.main([], root) == 0
    return root


def test_stop_on_fingerprint_mismatch(built_root: Path,
                                      capsys: pytest.CaptureFixture[str]) -> None:
    report = _report(["dt-002"])
    report["dataset_fingerprint"] = "0" * 16
    _put(built_root, "r2-x_20270102-100000.json", report)
    _stops(built_root, capsys, "r2-x_20270102-100000.json: dataset fingerprint")


def test_stop_on_dataset_name(built_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    report = _report(["dt-002"])
    report["dataset_name"] = "drift_pilot"
    _put(built_root, "r2-x_20270102-100000.json", report)
    _stops(built_root, capsys, "r2-x_20270102-100000.json: dataset_name")


def test_stop_on_unknown_id_or_changed_question(built_root: Path,
                                                capsys: pytest.CaptureFixture[str]) -> None:
    report = _report(["dt-002"])
    report["sample_results"][0]["question"] += "?"
    _put(built_root, "r2-x_20270102-100000.json", report)
    _stops(built_root, capsys, "question text differs")
    (built_root / tables.REPORTS / "r2-x_20270102-100000.json").unlink()
    _local(built_root, "test__qwen2.5_3b.jsonl", [{**_local_row("dt-002", fixes="none"),
                                                    "id": "dp-001"}])
    _stops(built_root, capsys, "dp-001 is not in the frozen test set")


def test_stop_on_duplicate_rows(built_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _put(built_root, "r2-x_20270102-100000.json", _report(["dt-002", "dt-002"]))
    _stops(built_root, capsys, "appears twice")
    (built_root / tables.REPORTS / "r2-x_20270102-100000.json").unlink()
    _put(built_root, "r2-y_20270102-100000.json",
         _report(["dt-001"], description=NEW_DESC.replace("qdrant", "memory")))
    _stops(built_root, capsys, "r2-stepA_20261230-134516.json and")


def test_stop_when_fixes_unknown(built_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _put(built_root, "r2-x_20270102-100000.json",
         _report(["dt-002"], description=NEW_DESC.replace(" fixes=none", "")))
    _stops(built_root, capsys, "r2-x_20270102-100000.json: no fixes=")


def test_stop_when_overrides_disagree(built_root: Path,
                                      capsys: pytest.CaptureFixture[str]) -> None:
    _put(built_root, "r2-x_20270102-100000.json",
         _report(["dt-002"], overrides={"generator.strict_details": True}))
    _stops(built_root, capsys, "disagrees with fixes=none")


def test_stop_on_bad_local_fixes(built_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    name = "test__qwen2.5_3b__fix12.jsonl"
    _local(built_root, name, [_local_row("dt-002")])
    _stops(built_root, capsys, "no fixes field")
    _local(built_root, name, [_local_row("dt-002", fixes="12"), _local_row("dt-003", fixes="1")])
    _stops(built_root, capsys, "different fixes")
    _local(built_root, name, [_local_row("dt-002", fixes="1")])
    _stops(built_root, capsys, "disagrees with the file name")


def test_stop_on_unpinned_digest(built_root: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _local(built_root, "test-closed__qwen2.5_3b.jsonl",
           [{**_local_row("dt-002"), "digest": "0" * 64}])
    _stops(built_root, capsys, "test-closed__qwen2.5_3b.jsonl: dt-002 digest")


def test_serving_model_allowed_closed_book_only(built_root: Path,
                                                capsys: pytest.CaptureFixture[str]) -> None:
    gemini = tables.GEMINI_MODEL
    row = {**_local_row("dt-002"), "model": gemini, "digest": None, "fixes": "none"}
    _local(built_root, f"test__{gemini}.jsonl", [row])
    _stops(built_root, capsys, "digest is not the A2 pin")


def test_stop_on_unknown_passages_source(built_root: Path,
                                         capsys: pytest.CaptureFixture[str]) -> None:
    _local(built_root, "test__qwen2.5_3b.jsonl",
           [_local_row("dt-002", fixes="none", passages_from="r1-pilot.json")])
    _stops(built_root, capsys, "passages_from=r1-pilot.json")


def test_stop_when_test_set_changed(built_root: Path,
                                    capsys: pytest.CaptureFixture[str]) -> None:
    path = built_root / study.TEST_SET
    path.write_bytes(path.read_bytes().replace(b"DuckDB", b"duckdb", 1))
    _stops(built_root, capsys, "does not match")


def test_stop_on_malformed_line_or_name(built_root: Path,
                                        capsys: pytest.CaptureFixture[str]) -> None:
    (built_root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").write_text("{}\n{oops\n")
    _stops(built_root, capsys, "line 2")
    (built_root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").unlink()
    _put(built_root, "r2-x.json", _report(["dt-002"]))
    _stops(built_root, capsys, "r2-x.json: no _YYYYMMDD-HHMMSS")
    (built_root / tables.REPORTS / "r2-x.json").unlink()
    _put(built_root, "r2-y_20270102-100000.json",
         _report(["dt-002"], description="keyword_store=qdrant fixes=none"))
    _stops(built_root, capsys, "no chat=")


def test_failed_first_run_creates_no_tables(tmp_path: Path,
                                            capsys: pytest.CaptureFixture[str]) -> None:
    root = _root(tmp_path, step_a=False)
    _put(root, "r2-x_20270102-100000.json",
         _report(["dt-002"], description=NEW_DESC.replace(" fixes=none", "")))
    _stops(root, capsys, "no fixes=")
    assert not (root / tables.TABLES).exists()


def test_unknown_reasoning_is_a_parse_miss_in_the_summary(tmp_path: Path) -> None:
    root = _root(tmp_path, step_a=False)
    _put(root, "r2-b1_20270102-100000.json", _report(["dt-002"], metrics=[
        _metric("faithfulness", 0.5, "Score 0.50 over 2 claims. Unsupported: ['x'"),
        _metric("answer_correctness", 0.5, "A new wording.")]))
    (row,) = _built(root)
    assert (row["claims_total"], row["claims_unsupported"], row["facts_total"]) == ("2", "", "")
    summary = (root / tables.SUMMARY_PATH).read_text()
    assert "r2-b1_20270102-100000.json`: answer_correctness: 1" in summary
    assert "r2-b1_20270102-100000.json`: faithfulness Unsupported list: 1" in summary


# ── r2_judge reports (a local writer's answers, scored) ──────────────────────


def _judged(root: Path, answers_text: str, sha: str | None = None,
            digest: str | None = None) -> None:
    desc = (f"chat=qwen2.5:3b writer=local digest={digest or study.WRITERS['qwen2.5:3b']} "
            "judge=gemini-3.1-flash-lite keyword_store=qdrant fixes=none "
            f"answers=test__qwen2.5_3b.jsonl answers_sha={sha or tables.study_sha(answers_text)}")
    _put(root, "r2-judge-qwen2.5_3b-stepA_20270102-110000.json", _report(["dt-002"], desc))


def test_judged_report_replaces_the_unscored_local_row(built_root: Path) -> None:
    text = json.dumps(_local_row("dt-002", fixes="none")) + "\n"
    (built_root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").write_text(text)
    _judged(built_root, text)
    assert tables.main([], built_root) == 0
    rows = [r for r in _rows(built_root) if r["writer"] == "qwen2.5:3b" and r["id"] == "dt-002"]
    assert len(rows) == 1
    assert rows[0]["faithfulness"] == "1.0"
    assert rows[0]["writer_digest"] == study.WRITERS["qwen2.5:3b"]
    assert rows[0]["source_file"].startswith("eval_data/reports/")


def test_stop_when_judged_answers_changed(built_root: Path,
                                         capsys: pytest.CaptureFixture[str]) -> None:
    text = json.dumps(_local_row("dt-002", fixes="none")) + "\n"
    (built_root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").write_text(text)
    _judged(built_root, text, sha="0" * 64)
    _stops(built_root, capsys, "changed since it was judged")


def test_stop_when_judged_digest_unpinned(built_root: Path,
                                         capsys: pytest.CaptureFixture[str]) -> None:
    text = json.dumps(_local_row("dt-002", fixes="none")) + "\n"
    (built_root / study.OUT_DIR / "test__qwen2.5_3b.jsonl").write_text(text)
    _judged(built_root, text, digest="0" * 64)
    _stops(built_root, capsys, "digest is not the A2 pin for qwen2.5:3b")


def test_serving_model_replay_with_fixes_is_scored_by_its_judged_report(
        built_root: Path) -> None:
    gemini = tables.GEMINI_MODEL
    row = {**_local_row("dt-002"), "model": gemini, "digest": None, "fixes": "12"}
    name = f"test__{gemini}__fix12.jsonl"
    text = json.dumps(row) + "\n"
    (built_root / study.OUT_DIR / name).write_text(text)
    desc = (f"chat={gemini} writer=local digest=none judge={gemini} keyword_store=qdrant "
            f"fixes=12 answers={name} answers_sha={tables.study_sha(text)}")
    _put(built_root, f"r2-judge-{gemini}-fix12-stepA_20270102-110000.json",
         _report(["dt-002"], desc))
    assert tables.main([], built_root) == 0
    rows = [r for r in _rows(built_root)
            if r["writer"] == gemini and r["id"] == "dt-002" and r["fixes"] == "12"]
    assert len(rows) == 1
    assert rows[0]["faithfulness"] == "1.0" and rows[0]["writer_digest"] == ""
    assert rows[0]["source_file"].startswith("eval_data/reports/")


def test_serving_model_judged_report_needs_fixes_on(built_root: Path,
                                                    capsys: pytest.CaptureFixture[str]) -> None:
    gemini = tables.GEMINI_MODEL
    desc = (f"chat={gemini} writer=local digest=none judge={gemini} keyword_store=qdrant "
            f"fixes=none answers=test__{gemini}.jsonl answers_sha=abc")
    _put(built_root, f"r2-judge-{gemini}-stepA_20270102-110000.json", _report(["dt-002"], desc))
    _stops(built_root, capsys, f"digest is not the A2 pin for {gemini}")
