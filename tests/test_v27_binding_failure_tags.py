"""No learned outputs: test the arithmetic of conditional wrong-answer tags."""

import json
import sys
from pathlib import Path

import pytest

ENG = Path(__file__).resolve().parents[1] / "provenance/engineering"
sys.path.insert(0, str(ENG / "v27_binding_evidence_audit_20261204"))
import failure_tags as t  # noqa: E402


@pytest.mark.parametrize(
    "pred,other,before,expected",
    [
        ({"text": "red", "stop": "eos"}, "red", "red", "exact"),
        ({"text": "blue", "stop": "eos"}, "blue", "black", "other_subject_current"),
        ({"text": "black", "stop": "eos"}, "blue", "black", "target_pre_edit"),
        (
            {"text": "blue", "stop": "eos"},
            "blue",
            "blue",
            "overlap_other_current_and_target_pre_edit",
        ),
        ({"text": "green", "stop": "eos"}, None, None, "other_wrong_color"),
        ({"text": "unknown", "stop": "eos"}, "blue", None, "non_color_word"),
        ({"text": "blue.", "stop": "eos"}, "blue", None, "off_format"),
        ({"text": "", "stop": "eos"}, "blue", None, "off_format"),
        ({"text": "blue", "stop": "cap"}, "blue", None, "cap"),
        ({"text": "red", "stop": None}, "blue", None, "invalid"),
        ({"stop": "eos"}, None, None, "invalid"),
        (None, None, None, "missing"),
    ],
)
def test_exclusive_literal_categories(pred, other, before, expected):
    assert t.classify(pred, gold="red", other_current=other, pre_edit_target=before) == expected


def test_stable_pre_edit_value_is_exact_not_an_observed_identity_error():
    result = t.classify(
        {"text": "red", "stop": "eos"}, gold="red", other_current="blue", pre_edit_target="red"
    )
    assert result == "exact"
    with pytest.raises(ValueError):
        t.classify(None, gold="red", other_current="unknown", pre_edit_target=None)


def test_constant_blind_answer_can_capture_a_bystander_without_reading():
    rows = [
        json.loads(line)
        for line in (ENG / "v27_binding_dev_bank_20261204/PRIMARY.jsonl").read_bytes().splitlines()
    ]
    # No access to record, query, target, side, role or layout in the prediction rule.
    predictions = {t.scoring.key(row): {"text": "red", "stop": "eos"} for row in rows}
    report = t.describe_binary_bank(rows, predictions)
    primary = t.scoring.score(rows, predictions)["total"]
    capture = sum(
        report["by_family_role"][f]["stable"]["other_subject_current"]
        for f in ("intersections", "revisions")
    )
    assert report["rows"] == sum(report["tags"].values()) == 256
    assert report["tags"]["exact"] == 64
    assert capture == primary["captures"] == 32
    assert primary["all_layouts"]["joint"] == 0
    assert all(r["pre_edit_target"] is None for r in report["cells"] if r["side"] == 0)
    assert report["tags"]["overlap_other_current_and_target_pre_edit"] == 0
