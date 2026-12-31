"""Tests for scripts/r2_analysis.py: the statistics and the input checks."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r2_analysis as a  # noqa: E402


def test_wilson_matches_the_textbook_value() -> None:
    lo, hi = a.wilson(1, 10)
    assert lo == pytest.approx(0.0179, abs=1e-4)
    assert hi == pytest.approx(0.4042, abs=1e-4)
    assert a.wilson(0, 0) == (0.0, 1.0)


def test_auroc_counts_ties_as_half_and_needs_both_classes() -> None:
    assert a.auroc([0.9, 0.1], [True, False]) == 1.0
    assert a.auroc([0.5, 0.5], [True, False]) == 0.5
    assert a.auroc([1.0, 1.0, 0.2], [True, False, False]) == 0.75
    assert a.auroc([0.3, 0.4], [True, True]) is None


def test_mcnemar_one_sided_matches_step_c() -> None:
    # Step C: 1 pair got better, 3 got worse.
    assert a.mcnemar_one_sided(1, 3) == pytest.approx(0.9375)
    assert a.mcnemar_one_sided(4, 0) == pytest.approx(1 / 16)
    assert a.mcnemar_one_sided(0, 0) == 1.0


def test_chi_square_and_its_tail() -> None:
    stat, df = a.chi_square([[10, 90], [30, 70]])
    assert df == 1
    assert stat == pytest.approx(12.5)
    assert a.chi2_sf(stat, 1) == pytest.approx(math.erfc(math.sqrt(6.25)))
    assert a.chi2_sf(4.0, 2) == pytest.approx(math.exp(-2))
    with pytest.raises(ValueError):
        a.chi2_sf(1.0, 3)


def test_permutation_p_is_large_for_equal_groups_and_small_for_split_ones() -> None:
    same = [[True, False] * 10, [True, False] * 10]
    assert a.permutation_p(same, n_perm=500) > 0.9
    split = [[True] * 15 + [False] * 5, [False] * 20]
    assert a.permutation_p(split, n_perm=500) < 0.01


def test_percentile_interpolates() -> None:
    assert a.percentile([0.0, 1.0, 2.0, 3.0, 4.0], 0.5) == 2.0
    assert a.percentile([0.0, 10.0], 0.25) == 2.5


def _row(qid: str, writer: str, **kw: str) -> dict[str, str]:
    base = {"id": qid, "writer": writer, "mode": "retrieval", "fixes": "none",
            "condition": "final", "status": "answered", "drift": "changed",
            "faithfulness": "1.0", "coverage": "1.0", "a2_label": "correct", "a2_note": "",
            "design_fact_overlap": "false", "claims_total": "2", "claims_unsupported": "0"}
    base.update(kw)
    return base


def test_final_rows_refuses_an_incomplete_run() -> None:
    with pytest.raises(a.AnalysisError, match="expected 120"):
        a.final_rows([_row("dt-001", a.GEMINI)], a.GEMINI)


def test_h4_refuses_labels_that_disagree_with_the_judge() -> None:
    rows = []
    for writer in a.WRITERS.values():
        rows += [_row(f"dt-{i:03d}", writer) for i in range(1, 121)]
    labels = {s: {f"dt-{i:03d}": {"closed_book": "old", "with_documents": None}
                  for i in range(1, 121)} for s in a.WRITERS}
    result = a.h4(rows, labels)
    assert result["gemini"].eligible is True
    assert result["gemini"].memory_wrong == []
    labels["qwen"]["dt-005"]["with_documents"] = "old"
    with pytest.raises(a.AnalysisError, match="does not match the judge"):
        a.h4(rows, labels)


def test_scored_rows_can_count_not_wrong_labels_as_correct() -> None:
    rows = []
    for writer in a.WRITERS.values():
        rows += [_row(f"dt-{i:03d}", writer) for i in range(1, 121)]
    rows[0] = _row("dt-001", a.GEMINI, a2_label="",
                   a2_note="contradicted: needs closed-book comparison")
    plain = a.scored_rows(rows)
    assert len(plain) == 360
    assert not [s for s in plain if s.qid == "dt-001" and s.writer == "gemini"][0].correct
    flipped = a.scored_rows(rows, {("gemini", "dt-001")})
    assert [s for s in flipped if s.qid == "dt-001" and s.writer == "gemini"][0].correct
