"""Check the frozen development design without a model or a tokenizer download."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

BUNDLE = (
    Path(__file__).resolve().parents[1] / "provenance/engineering/v27_binding_dev_bank_20261204"
)
sys.path.insert(0, str(BUNDLE))
import intersections  # noqa: E402
import prepare as dev  # noqa: E402
import revisions  # noqa: E402
import scoring  # noqa: E402


def corpus(cal=False):
    return [
        json.loads(line)
        for line in (BUNDLE / ("CALIBRATION.jsonl" if cal else "PRIMARY.jsonl"))
        .read_bytes()
        .splitlines()
    ]


def test_frozen_byte_inventory_and_separate_splits():
    receipt = json.loads((BUNDLE / "PREFLIGHT.json").read_bytes())
    assert receipt["model_calls"] == receipt["weight_updates"] == 0
    for name, digest in receipt["data_sha256"].items():
        assert hashlib.sha256((BUNDLE / name).read_bytes()).hexdigest() == digest
    primary, calib = corpus(), corpus(True)
    for rows, expected in [(primary, 16), (calib, 4)]:
        dev.lexicon_and_factors(rows, expected)
        for r in rows:
            solver = {"intersections": intersections, "revisions": revisions}[r["family"]].solve
            assert solver(r["record"], r["question"]) == r["gold"]
            assert r["target_ids"] == receipt["primary"]["single_code_plus_eos"][r["gold"]]
    for k in ["group_id", "record", "question"]:
        assert {r[k] for r in primary}.isdisjoint(r[k] for r in calib)


def test_malformed_records_have_no_answer_key():
    r = revisions.make_rows()[0]
    with pytest.raises(ValueError):
        revisions.solve(r["record"].replace("revision 3:", "revision 1:"), r["question"])
    r = intersections.make_rows()[0]
    with pytest.raises(ValueError):
        intersections.solve(r["record"].replace("current pass:", "spare pass:", 1), r["question"])


def test_controls_replay_and_attribute_the_right_failure():
    r = corpus()
    controls = dev.controls(r)
    assert dev.pretty(controls) == (BUNDLE / "CONTROLS.json").read_bytes()
    t = {s: v["total"] for s, v in controls["strategies"].items()}
    assert t["oracle"]["all_layouts"]["joint"] == 16
    for strategy in ("side0", "current_changed", "subject_position"):
        assert t[strategy]["all_layouts"]["joint"] == 0
    assert (t["side0"]["changed_exact"], t["side0"]["stable_exact"]) == (64, 128)
    assert (t["current_changed"]["changed_exact"], t["current_changed"]["captures"]) == (128, 128)
    assert t["subject_position"]["changed_exact"] + t["subject_position"]["stable_exact"] == 128


@pytest.mark.parametrize("damage", ["side", "question", "drop", "collision", "answer"])
def test_faulted_design_rejected(damage):
    r = corpus()
    if damage == "side":
        r[0]["record"] += " black"
    if damage == "question":
        r[0]["question"] += "!"
    if damage == "drop":
        r.pop()
    if damage == "collision":
        r.append(r[0])
    if damage == "answer":
        r[0]["gold"] = "not-the-code"
    with pytest.raises(ValueError):
        dev.lexicon_and_factors(r, 16)


def test_damage_and_observed_losses_differ():
    rows = corpus()
    correct = scoring.synthetic_predictions(rows, "oracle")
    altered = correct.copy()
    groups = sorted({(r["family"], r["group_id"]) for r in rows})
    keys = [next(k for k in correct if k[:2] == g) for g in groups[:4]]
    del altered[keys[0]]
    altered[keys[1]] = {"text": correct[keys[1]]["text"], "stop": "cap"}
    altered[keys[2]] = {"text": correct[keys[2]]["text"] + ".", "stop": "eos"}
    altered[keys[3]] = {"status": "unreadable"}
    total = scoring.score(rows, altered)["total"]
    assert total["all_layouts"] == {
        "joint": 12,
        "changed_both": 12,
        "stable_both": 16,
        "groups": 16,
    }
    assert total["rows"] == sum(total["status_counts"].values()) == 256
    for name in ("missing", "invalid", "cap", "unparsed_eos"):
        assert total["status_counts"][name] == 1
    pair = scoring.compare(rows, correct, altered, read_route="workspace")
    assert pair["total"]["all_layouts"]["joint"] == {
        "kept": 12,
        "lost": 2,
        "gained": 0,
        "unobserved": 2,
        "neither": 0,
    }
    with pytest.raises(ValueError):
        scoring.index_predictions([rows[0], rows[0]])
    with pytest.raises(ValueError):
        scoring.score(rows, {("revisions", "alien", 0, "stable", 0, 0): None})
