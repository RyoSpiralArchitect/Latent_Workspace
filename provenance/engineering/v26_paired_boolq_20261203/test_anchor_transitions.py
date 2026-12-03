import runpy
import sys
from pathlib import Path
from types import ModuleType

import pytest
from anchor_transitions import change, cross


def test_anchor_binds_its_sibling_when_another_replay_is_imported(monkeypatch):
    sibling = Path(__file__).resolve().with_name("replay.py")
    other = ModuleType("replay")
    monkeypatch.setitem(sys.modules, "replay", other)
    monkeypatch.setattr(sys, "path", sys.path.copy())
    bound = runpy.run_path(str(sibling.with_name("anchor_transitions.py")))["bound"]
    assert Path(bound.__file__).resolve() == sibling
    assert bound.__name__ != "replay" and sys.modules["replay"] is other


def fixtures():
    # Each example contrasts correct passage, empty workspace, and closed book.
    cases = [
        ("a", (False, False, False), (True, False, False)),
        ("b", (True, False, False), (False, False, False)),
        ("c", (False, False, False), (True, True, True)),
        ("d", (True, True, False), (True, True, False)),
    ]
    banks = ({}, {})
    for i, before, after in cases:
        for bank, row in zip(banks, (before, after), strict=True):
            for (route, cut), flag in zip(
                (("right", 8), ("latent_empty", None), ("closed", None)), row, strict=True
            ):
                bank[i, route, cut] = {
                    "id": i,
                    "label": 0,
                    "correct": flag,
                    "query_tokens": 4,
                    "memory_tokens": 3 if cut else 0,
                }
    return [k[0] for k in cases], *banks


def test_no_passage_anchors_do_not_turn_into_samples():
    ids, x, y = fixtures()
    result = cross(ids, x, y, 8)
    assert change(True, False) == "loss" and change(False, True) == "repair"
    assert sum(row["questions"] for row in result["disjoint_cells"]) == len(ids)
    rows = result["right_transitions"]
    assert rows["repair"]["n"] == 2
    assert rows["repair"]["both_no_passage_anchors_wrong_before_and_after"] == 1
    assert rows["repair"]["same_transition_on_both"] == 1
    assert rows["loss"]["both_no_passage_anchors_wrong_before_and_after"] == rows["loss"]["n"] == 1


def test_mismatched_control_not_accepted():
    ids, x, y = fixtures()
    y["a", "closed", None]["query_tokens"] += 1
    with pytest.raises(ValueError, match="same input"):
        cross(ids, x, y, 8)
