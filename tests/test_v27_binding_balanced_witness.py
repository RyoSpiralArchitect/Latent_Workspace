"""Exposed design controls, not measured replies or qualification tests for a model."""

import sys
from pathlib import Path

import pytest

BUNDLE = (
    Path(__file__).resolve().parents[1]
    / "provenance/engineering/v27_binding_evidence_audit_20261204"
)
sys.path.insert(0, str(BUNDLE))
import balance  # noqa: E402


def test_wordbag_rule_and_projection_ceilings():
    report = balance.build()
    assert report["original_name_count_rule"] == {"exact": 8, "rows": 8}
    for name, pair in report["pairs"].items():
        assert pair["rows"] == 4
        assert pair["question_plus_bag_plus_projection_max_exact"] == 3
        assert pair["full_lexical_bag_equal"]
        assert len({balance.bag(r) for r in pair["records"]}) == 1
        if name != "version_numbers_only":
            assert pair["shortcut_exact"]["published_name_and_color_count"] == 0


def test_corrupt_bag_and_visible_fact_cannot_be_reported_as_a_collision():
    family, records, expected, proj = balance.fixtures()["current_assignment"]
    extra = records[1] + " red"
    # Perturb a non-hidden line while preserving the entire bag.
    changed_visible = records[1].replace("red, green", "green, red", 1)
    assert balance.bag(changed_visible) == balance.bag(records[0])
    for damaged in (extra, changed_visible):
        with pytest.raises(ValueError, match="does not collide"):
            balance.pair_result(family, (records[0], damaged), expected, proj)
