"""Offline checks for the post-hoc paired recount."""

import importlib.util
import json
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "booth_stability", Path(__file__).with_name("stability.py")
)
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


def test_sealed_panel():
    rendered = s.render()
    assert rendered.encode() == (s.HERE / "SUMMARY.json").read_bytes()
    panel = json.loads(rendered)
    assert panel["all"]["units"]["joint"]["bare"] == {
        "both": 105,
        "gain": 11,
        "loss": 1,
        "n": 256,
        "neither": 139,
    }
    fixed = panel["both_edited_bare"]
    assert fixed["units"]["joint"]["bare"]["gain"] == 10
    assert fixed["units"]["joint"]["first"]["gain"] == 5
    assert fixed["strict_first_maxima_joint"]["first"]["gain"] == 2
    assert fixed["question_pairs"]["other"]["W"]["n"] == 396
    assert len(panel["joint_transitions"]) == 12


def test_one_edit_uses_visitor_not_slot():
    u = s.UNITS[0]
    rows = {(u, q, b): {"target": "x"} for q in s.QUESTIONS for b in (0, 1)}
    with pytest.raises(ValueError, match="single word"):
        s.split(rows, u)
    rows[u, (1, 0), 1]["target"] = "y"
    assert s.split(rows, u) == {"edited": [(1, 0)], "neighbor": [(1, 1)], "other": [(0, 0), (0, 1)]}
    rows[u, (0, 1), 0]["target"] = "z"
    with pytest.raises(ValueError, match="single word"):
        s.split(rows, u)


def test_stable_wrong_is_not_a_success():
    a = dict(text="Cloud", token_ids=[4], bare=False, first=False, margin=-3.0, ties=1)
    b = dict(a, text="Cloud.", margin=-0.2, ties=2)
    counts = s.stability([(a, b)])
    assert counts["bare_pair"] == counts["first_pair"] == counts["different_id"] == 0
    assert counts["same_wrong_id"] == counts["different_text"] == counts["ties_either"] == 1
    assert counts["mean_abs_margin_change"] == 2.8


@pytest.mark.parametrize("fault", ["missing", "duplicate", "mismatch"])
def test_bad_panel(monkeypatch, fault):
    read = s.checked

    def altered(path, digest):
        data = read(path, digest)
        if path.name != "W_DECISIONS.jsonl":
            return data
        lines = data.splitlines()
        index = next(
            i for i, line in enumerate(lines) if b'"composed"' in line and b'"workspace"' in line
        )
        row = lines.pop(index)
        if fault == "duplicate":
            lines.extend([row, row])
        if fault == "mismatch":
            lines.append(json.dumps({**json.loads(row), "key": "other"}).encode())
        return b"\n".join(lines)

    monkeypatch.setattr(s, "checked", altered)
    with pytest.raises(
        ValueError,
        match={"missing": "incomplete", "duplicate": "duplicate", "mismatch": "mismatched"}[fault],
    ):
        s.load()
