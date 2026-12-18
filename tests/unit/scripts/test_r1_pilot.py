"""The R1 pilot's decisions and its question set (analysis plan §3)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r1_pilot as pilot  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def _rows(changed: tuple[int, int], unchanged: tuple[int, int],
          unanswerable: tuple[int, int]) -> list[tuple[str, float | None]]:
    """(wrong, total) per stratum → rows."""
    rows: list[tuple[str, float | None]] = []
    for label, (wrong, n) in (("changed", changed), ("unchanged", unchanged),
                              ("unanswerable", unanswerable)):
        rows += [(label, 0.0)] * wrong + [(label, 1.0)] * (n - wrong)
    return rows


@pytest.mark.parametrize(("wrong", "decision"), [
    (5, "too easy"), (6, "go"), (14, "go"), (15, "too many errors")])
def test_decision_follows_the_registered_band(wrong: int, decision: str) -> None:
    rows = [("changed", 0.0)] * wrong + [("changed", 1.0)] * (40 - wrong)
    assert pilot.summarise(rows)["decision"].startswith(decision)


def test_strata_and_reweighting() -> None:
    s = pilot.summarise(_rows((8, 20), (2, 16), (0, 4)))
    assert s["wrong"] == 10 and s["n"] == 40 and s["error"] == 0.25
    assert s["strata"]["changed"]["error"] == 0.4
    assert s["reweighted_error_exploratory"] == pytest.approx(0.4 * 0.4 + 0.5 * 0.125)


def test_unscored_rows_are_counted_not_scored() -> None:
    s = pilot.summarise([("changed", None), ("changed", 0.0), ("unchanged", 1.0)])
    assert s["n"] == 2 and s["unscored"] == 1 and s["error"] == 0.5


def test_wilson_interval_brackets_the_estimate() -> None:
    lo, hi = pilot.wilson(10, 40)
    assert lo < 0.25 < hi
    assert lo > 0.13
    assert hi < 0.41
    assert pilot.wilson(0, 0) == (0.0, 1.0)


def test_rows_from_report_reads_answer_correct() -> None:
    report = {"sample_results": [
        {"sample_id": "dp-001", "metrics": [{"metric_name": "answer_correct", "score": 0.0}]},
        {"sample_id": "dp-033", "metrics": [{"metric_name": "faithfulness", "score": 1.0}]}]}
    rows = pilot.rows_from_report(report, {"dp-001": "changed", "dp-033": "unanswerable"})
    assert rows == [("changed", 0.0), ("unanswerable", None)]


def test_pilot_set_is_well_formed_and_disjoint_from_the_gate() -> None:
    data = json.loads((ROOT / pilot.DATASET).read_text())
    gate = json.loads((ROOT / "eval_data/duckdb_release.json").read_text())
    samples = data["samples"]
    assert len(samples) == 40
    assert {s["question"] for s in samples}.isdisjoint({s["question"] for s in gate["samples"]})
    corpus = ROOT / data["corpus_root"]
    for s in samples:
        meta = s["metadata"]
        assert meta["drift"] in pilot.TARGET_MIX
        if meta["drift"] == "unanswerable":
            assert meta["out_of_scope"] and not s["relevant_doc_ids"]
        else:
            assert meta["key_facts"] and s["relevant_doc_ids"]
        if meta["drift"] == "changed":
            assert meta["pre_20_answer"] and meta["changelog"]
        if corpus.exists():
            for doc in s["relevant_doc_ids"]:
                assert (corpus / f"{doc}.md").exists(), (s["id"], doc)
