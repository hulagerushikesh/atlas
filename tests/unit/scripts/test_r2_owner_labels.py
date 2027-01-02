"""Tests for scripts/r2_owner_labels.py: the draw, the sheet parser and the agreement maths."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r2_analysis as a  # noqa: E402
import r2_owner_labels as o  # noqa: E402


def _scored(writer: str, qid: str, correct: bool = True, contradicted: bool = False) -> a.Scored:
    return a.Scored(qid, writer, 0.5, 0.5, correct, False, contradicted)


def test_allocate_is_proportional_and_sums_to_total() -> None:
    assert o.allocate({"changed": 95, "unchanged": 11}, 20) == {"changed": 18, "unchanged": 2}
    assert sum(o.allocate({"x": 1, "y": 1, "z": 1}, 2).values()) == 2
    with pytest.raises(a.AnalysisError):
        o.allocate({"x": 3}, 4)


def test_draw_is_fixed_by_the_seed_and_stratified() -> None:
    scored = [_scored(w, f"dt-{i:03d}") for w in a.WRITERS for i in range(30)]
    drift = {f"dt-{i:03d}": ("changed" if i < 24 else "unchanged") for i in range(30)}
    first = o.draw(scored, drift, per_writer=5)
    assert first == o.draw(scored, drift, per_writer=5)
    assert [it.number for it in first] == list(range(1, 16))
    for w in a.WRITERS:
        mine = [it for it in first if it.writer == w]
        assert len(mine) == 5
        assert sum(it.drift == "changed" for it in mine) == 4


def test_judge_label_maps_the_three_verdicts() -> None:
    assert o.judge_label(_scored("qwen", "q")) == "correct"
    assert o.judge_label(_scored("qwen", "q", correct=False)) == "incomplete"
    assert o.judge_label(_scored("qwen", "q", correct=False, contradicted=True)) == "wrong"


def test_parse_sheet_reads_labels_and_refuses_unknown_words() -> None:
    text = "## 1. dt-001\n\n**Your label:** Correct\n\n## 2. dt-002\n\n**Your label:** \n" \
           "## 3. dt-003\n**Your label:** contradicted\n"
    assert o.parse_sheet(text) == {1: "correct", 2: "", 3: "wrong"}
    with pytest.raises(a.AnalysisError):
        o.parse_sheet("## 1. dt-001\n**Your label:** maybe\n")


def test_kappa_and_ac1_on_known_tables() -> None:
    x = ["c"] * 8 + ["n"] * 2
    assert o.cohen_kappa(x, x) == 1.0
    y = ["c"] * 7 + ["n"] + ["c", "n"]
    # po 0.8, pe = 0.8*0.8 + 0.2*0.2 = 0.68 -> kappa 0.375
    assert o.cohen_kappa(x, y) == pytest.approx(0.375)
    # AC1: pi_c = 0.8, pe = 2*0.8*0.2 = 0.32 -> (0.8-0.32)/0.68
    assert o.gwet_ac1(x, y, ("c", "n")) == pytest.approx(0.48 / 0.68)


def test_agreement_refuses_blank_items_and_reports_acceptance() -> None:
    key = {"items": [{"item": i, "writer": "gemini", "id": f"dt-{i}", "drift": "changed",
                      "judge": "correct"} for i in range(1, 21)]}
    with pytest.raises(a.AnalysisError):
        o.render_agreement(key, {1: "correct"})
    owner = {i: "correct" for i in range(1, 21)}
    owner[20] = "wrong"
    out = o.render_agreement(key, owner)
    assert "**19 of 20**" in out and "Judge accepted" in out
    owner[19] = owner[18] = "incomplete"
    assert "Judge accepted" in o.render_agreement(key, owner)  # 17 of 20 = 85% exactly
    owner[17] = "incomplete"
    assert "Judge not accepted" in o.render_agreement(key, owner)


def test_claude_rater_is_reference_only_and_checked_against_the_key(tmp_path: Path) -> None:
    import json

    key = {"items": [{"item": i, "writer": "qwen", "id": f"dt-{i}", "drift": "changed",
                      "judge": "correct"} for i in (1, 2)]}
    path = tmp_path / "labels.json"
    path.write_text(json.dumps([{"item": 1, "id": "dt-1", "label": "correct", "why": ""},
                                {"item": 2, "id": "dt-2", "label": "wrong", "why": ""}]))
    labels = o.read_claude(path, key)
    assert labels == {1: "correct", 2: "wrong"}
    out = o.render_agreement(key, labels, "claude")
    assert "for reference only" in out and "Claude: correct" in out
    assert "Judge accepted" not in out
    path.write_text(json.dumps([{"item": 1, "id": "dt-9", "label": "correct", "why": ""}]))
    with pytest.raises(a.AnalysisError):
        o.read_claude(path, key)
    path.write_text(json.dumps([{"item": 1, "id": "dt-1", "label": "maybe", "why": ""}]))
    with pytest.raises(a.AnalysisError):
        o.read_claude(path, key)
