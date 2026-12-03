"""Check the reviewed five-world construction and census on exposed examples, offline."""

import json
import sys
from pathlib import Path

BUNDLE = (
    Path(__file__).resolve().parents[1]
    / "provenance/engineering/v27_binding_evidence_audit_20261204"
)
sys.path.insert(0, str(BUNDLE))
import audit  # noqa: E402
import balance  # noqa: E402


def test_frozen_audit_and_all_shortcuts():
    observed = audit.build()
    assert json.loads((BUNDLE / "AUDIT.json").read_bytes()) == observed
    for split, (rows, groups) in {"CALIBRATION": (32, 2), "PRIMARY": (128, 8)}.items():
        for s in observed["frozen_inputs"][split].values():
            assert s["rows"] == s["exact"] == rows
            assert s["groups"] == s["joint_all_layouts"] == groups


def test_fifth_world_changes_only_target_gold_and_preserves_word_bag():
    cube = audit.witnesses()["intersections"]["cells"]
    anchor = [r for r in cube if (r["a"], r["b"]) == (1, 0)]
    for r in anchor:
        before = r["record"]
        after = before.replace(
            "Vale's current pass: red, black.", "Vale's current pass: blue, black."
        ).replace("Vale's spare pass: blue, black.", "Vale's spare pass: red, black.")
        assert before != after and balance.bag(before) == balance.bag(after)
        assert set(before.splitlines()) - set(after.splitlines()) == {
            "Vale's current pass: red, black.",
            "Vale's spare pass: blue, black.",
        }
        q = r["question"]
        expected = ("red", "blue") if r["subject"] == "Vale" else ("black", "black")
        assert (
            tuple(audit.SOLVE["intersections"](record, q) for record in (before, after)) == expected
        )
    assert len(anchor) == 2


def test_planned_call_budget_not_completed_call_count():
    # Two groups per family; four revision / five intersection worlds per group.
    per_route = 2 * (4 * (2 + 4) + 5 * (2 + 8))
    assert per_route == 148
    assert 64 + 64 + 2 * per_route == 424
    assert 6 * (per_route + 256) == 2424
