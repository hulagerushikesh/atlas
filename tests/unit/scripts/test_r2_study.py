"""The preprint study harness (amendment A2): frozen test set, pinned writers, passages."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r2_study as study  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def test_committed_test_set_matches_its_frozen_hash() -> None:
    data = (ROOT / study.TEST_SET).read_bytes()
    assert study.frozen_ok(data, (ROOT / study.TEST_HASH).read_text())


def test_any_edit_breaks_the_freeze() -> None:
    data = (ROOT / study.TEST_SET).read_bytes()
    record = (ROOT / study.TEST_HASH).read_text()
    assert not study.frozen_ok(data.replace(b"DuckDB", b"duckdb", 1), record)


def test_test_set_has_the_registered_mix() -> None:
    samples = json.loads((ROOT / study.TEST_SET).read_text())["samples"]
    kinds = [s["metadata"]["hard_kind"] for s in samples]
    assert len(samples) == 120
    assert kinds.count("false_premise") == 18
    assert kinds.count("multi_page") == 30
    assert kinds.count("unanswerable") == 12
    assert sum(1 for s in samples if s["metadata"].get("owner_review")) == 30
    assert not any(s["metadata"]["human_edited"] for s in samples)


def test_only_pinned_installed_writers_may_answer() -> None:
    pinned = study.WRITERS["qwen2.5:3b"]
    ok = {"models": [{"name": "qwen2.5:3b", "digest": pinned}]}
    assert study.digest_problems(ok, "qwen2.5:3b") == []
    assert "not one of the writers" in study.digest_problems(ok, "mistral:7b")[0]
    assert "not installed" in study.digest_problems({"models": []}, "qwen2.5:3b")[0]
    other = {"models": [{"name": "qwen2.5:3b", "digest": "0" * 64}]}
    assert "not the pinned" in study.digest_problems(other, "qwen2.5:3b")[0]


def test_plan_rows_keeps_live_passage_order_and_out_of_scope() -> None:
    from atlas.orchestration.generator import OUT_OF_SCOPE_MSG

    samples = [{"id": "a", "question": "q1"}, {"id": "b", "question": "q2"}]
    report = {"sample_results": [
        {"question": "q1", "retrieved_chunk_ids": ["c2", "c1"], "generated_answer": "x [1]"},
        {"question": "q2", "retrieved_chunk_ids": [], "generated_answer": OUT_OF_SCOPE_MSG},
    ]}
    rows = study.plan_rows(samples, report)
    assert rows[0]["chunk_ids"] == ["c2", "c1"] and rows[0]["out_of_scope"] is False
    assert rows[1]["out_of_scope"] is True


def test_design_reports_cover_every_design_question() -> None:
    for dataset, report in study.DESIGN:
        samples = json.loads((ROOT / dataset).read_text())["samples"]
        rows = study.plan_rows(samples, json.loads((ROOT / report).read_text()))
        assert len(rows) == 40
        assert sum(1 for r in rows if r["chunk_ids"]) >= 30


def test_todo_resumes_and_limits() -> None:
    rows = [{"id": i} for i in "abcd"]
    assert [r["id"] for r in study.todo(rows, {"a"}, None)] == ["b", "c", "d"]
    assert [r["id"] for r in study.todo(rows, {"a"}, 2)] == ["b", "c"]


def test_out_path_is_one_file_per_set_and_writer() -> None:
    assert study.out_path("design", "llama3.2:latest").name == "design__llama3.2_latest.jsonl"


def test_fixed_runs_get_their_own_file() -> None:
    assert study.out_path("design", "qwen2.5:3b", "12").name == "design__qwen2.5_3b__fix12.jsonl"
    assert study.out_path("design", "qwen2.5:3b", "none") == study.out_path("design", "qwen2.5:3b")


def test_closed_book_rows_are_the_97_changed_test_questions() -> None:
    samples = json.loads((ROOT / study.TEST_SET).read_text())["samples"]
    rows = study.changed_test_rows(samples)
    assert len(rows) == 97
    assert set(rows[0]) == {"id", "question"}


def test_test_plan_rows_cover_each_frozen_question_once() -> None:
    samples = json.loads((ROOT / study.TEST_SET).read_text())["samples"]
    reports = {p.name: json.loads((ROOT / p).read_text()) for p in study.TEST_REPORTS}
    rows = study.test_plan_rows(samples, reports)
    assert [r["id"] for r in rows] == [s["id"] for s in samples]
    assert {r["passages_from"] for r in rows} == set(reports)
    with pytest.raises(ValueError, match="exactly once"):
        study.test_plan_rows(samples, dict(list(reports.items())[:2]))


def test_gemini_closed_book_stops_before_the_approved_amount() -> None:
    assert study.GEMINI_BUDGET_INR == 3.0
    assert not study.over_budget(0.0)
    assert not study.over_budget(2.90)
    assert study.over_budget(2.96)
    assert study.over_budget(3.0)


def test_step_a_batch_is_every_third_frozen_question() -> None:
    import run_eval

    ids = run_eval.only_ids((ROOT / "eval_data/research/drift_test_stepA.ids").read_text())
    samples = json.loads((ROOT / study.TEST_SET).read_text())["samples"]
    assert len(ids) == 40 and ids <= {s["id"] for s in samples}
    assert all(int(i[3:]) % 3 == 1 for i in ids)


def test_only_ids_ignores_comments_and_blanks() -> None:
    import run_eval

    assert run_eval.only_ids("# head\na\n\nb  # note\n") == {"a", "b"}


def test_research_runs_refuse_settings_that_differ_from_the_live_site() -> None:
    import release_gate as gate
    import run_eval

    from atlas.config import Settings

    wanted = gate.deploy_models(gate.DEPLOY_SCRIPT.read_text())
    settings = Settings()
    differ = run_eval.live_settings_differ(
        settings.model_copy(update={"retrieval": settings.retrieval.model_copy(
            update={"keyword_store": "memory"})}), wanted)
    assert differ["RETRIEVAL_KEYWORD_STORE"] == ("memory", "qdrant")


def test_eval_reports_name_fixes_like_the_study_script() -> None:
    import run_eval

    from atlas.config import GeneratorConfig

    names = {run_eval.fixes_name(GeneratorConfig(answer_supported_part=a, strict_details=b))
             for a in (False, True) for b in (False, True)}
    assert names == set(study.FIXES)
