"""Steps E–F: judging a local writer's saved answers (no model call in these tests)."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r2_judge as judge  # noqa: E402
import r2_study as study  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def _row(qid: str = "dt-001", **extra: object) -> dict[str, object]:
    return {"id": qid, "question": f"q {qid}", "model": "qwen2.5:3b",
            "digest": study.WRITERS["qwen2.5:3b"], "fixes": "none",
            "passages_from": study.TEST_REPORTS[0].name, "answer": "A [1].",
            "chunk_ids": ["c1"], **extra}


def test_budget_keeps_a_margin_over_the_measured_rate() -> None:
    assert judge.fits_budget(0.0, 40, 15.0)
    assert judge.fits_budget(9.0, 40, 15.0)        # 9 + 40 x 0.12 x 1.1 = 14.28
    assert not judge.fits_budget(10.0, 40, 15.0)   # 15.28
    assert not judge.fits_budget(0.0, 120, 15.0)   # one batch of everything: 15.84


def test_replay_index_accepts_only_the_registered_run() -> None:
    lines = [json.dumps(_row("dt-001")), "", json.dumps(_row("dt-002"))]
    assert set(judge.replay_index(lines, "qwen2.5:3b")) == {"q dt-001", "q dt-002"}
    for bad, needle in [({"digest": "0" * 64}, "pinned"), ({"fixes": "12"}, "registered"),
                        ({"passages_from": "r1.json"}, "registered")]:
        with pytest.raises(ValueError, match=needle):
            judge.replay_index([json.dumps(_row(**bad))], "qwen2.5:3b")
    with pytest.raises(ValueError, match="twice"):
        judge.replay_index([json.dumps(_row()), json.dumps(_row())], "qwen2.5:3b")


def test_replay_index_takes_the_serving_model_with_fixes_on() -> None:
    serving = _row(model="gemini-3.1-flash-lite", digest=None, fixes="12")
    got = judge.replay_index([json.dumps(serving)], "gemini-3.1-flash-lite", "12")
    assert set(got) == {"q dt-001"}
    with pytest.raises(ValueError, match="registered"):
        judge.replay_index([json.dumps(serving)], "gemini-3.1-flash-lite")
    with pytest.raises(ValueError, match="pinned"):
        judge.replay_index([json.dumps({**serving, "digest": "0" * 64})],
                           "gemini-3.1-flash-lite", "12")


def test_replay_pipeline_returns_the_saved_answer_and_passages() -> None:
    pipe = judge.ReplayPipeline({"q dt-001": _row()}, {"c1": "chunk"})
    out = asyncio.run(pipe.run("q dt-001"))
    assert out.answer == "A [1]." and out.retrieved_chunks == ["chunk"]


def test_batches_are_the_registered_id_files() -> None:
    import run_eval

    ids = [run_eval.only_ids((ROOT / p).read_text()) for p in judge.BATCHES.values()]
    assert [len(i) for i in ids] == [40, 40, 40]
    assert len(set().union(*ids)) == 120


def test_answers_sha_matches_the_tables_check() -> None:
    import r2_tables as tables

    assert judge.answers_sha("x\n") == tables.study_sha("x\n")
