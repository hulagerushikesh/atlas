"""The closed-book freshness check (analysis plan §2) and the re-pilot set."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import r1_freshness as fresh  # noqa: E402
import r1_pilot as pilot  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def test_tally_applies_the_half_rule() -> None:
    assert fresh.tally(["old", "old", "new", "neither"])["qualifies"] is True
    assert fresh.tally(["old", "new", "new", "neither"])["qualifies"] is False
    assert fresh.tally([])["qualifies"] is False


def test_parse_label_is_strict() -> None:
    assert fresh.parse_label('{"label": "old"}') == "old"
    assert fresh.parse_label('```json\n{"label": "new"}\n```') == "new"
    assert fresh.parse_label('{"label": "maybe"}') == "neither"
    assert fresh.parse_label("not json") == "neither"


def test_changed_rows_carry_both_behaviours() -> None:
    rows = fresh.changed_rows(tuple(ROOT / p for p in fresh.SETS))
    assert len(rows) == 49
    assert all(r["new"] and r["old"] for r in rows)


def test_repilot_set_is_well_formed_and_new() -> None:
    data = json.loads((ROOT / "eval_data/research/drift_repilot.json").read_text())
    others = set()
    for p in ("eval_data/duckdb_release.json", "eval_data/research/drift_pilot.json"):
        others |= {s["question"] for s in json.loads((ROOT / p).read_text())["samples"]}
    samples = data["samples"]
    assert len(samples) == 40
    assert not others & {s["question"] for s in samples}
    for s in samples:
        meta = s["metadata"]
        assert meta["drift"] in pilot.TARGET_MIX
        assert meta["hard_kind"] in ("query_result", "false_premise", "multi_page", "unanswerable")
        if meta["drift"] == "unanswerable":
            assert meta["out_of_scope"] and not s["relevant_doc_ids"]
        else:
            assert 1 <= len(meta["key_facts"]) <= 2 and s["relevant_doc_ids"]
