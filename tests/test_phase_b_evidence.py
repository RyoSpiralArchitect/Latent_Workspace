"""V26 Phase B evidence: depth-sweep cells into the frozen rule's id-bound blocks."""

import copy
import json
from pathlib import Path

import pytest

from latent_workspace import depth_decision as dd
from latent_workspace import phase_b_evidence as pe

ROOT = Path(__file__).resolve().parents[1]
CRITERION = json.loads((ROOT / "configs/v26/PHASE_B_CRITERION_01.json").read_text())
CUTS = [0, 2, 4, 6, 8, 12, 16]


def boolq_records(n, *, right=lambda i, c: i % 3 != 0, wrong=lambda i, c: i % 2 == 0):
    """Phase A-shaped BoolQ cells for ``n`` items, roles boolq (all cells in item order)."""
    out = []
    for i in range(n):
        label = i % 2
        cells = [
            ("closed", None, i % 4 != 0),
            ("inline", None, True),
            ("latent_empty", None, i % 5 != 0),
        ]
        cells += [("right", c, right(i, c)) for c in CUTS]
        cells += [("wrong", c, wrong(i, c)) for c in CUTS]
        for route, cut, correct in cells:
            predicted = label if correct else 1 - label
            out.append(
                dict(id=f"boolq:{i}", route=route, cut=cut, label=label, predicted=predicted,
                     correct=predicted == label, own_memory_tokens=100)
            )  # fmt: skip
    return out


def squad_records(n):
    out = []
    for i in range(n):
        cells = [("closed", None, 0.1), ("inline", None, 0.9), ("latent_empty", None, 0.05)]
        cells += [("right", c, 0.8 - 0.02 * c) for c in CUTS]
        cells += [("wrong", c, 0.05) for c in CUTS]
        for route, cut, f1 in cells:
            out.append(
                dict(id=f"squad:{i}", route=route, cut=cut, f1=f1, exact=float(f1 > 0.5),
                     contains=float(f1 > 0.3), answer=f"a{i}", own_memory_tokens=150)
            )  # fmt: skip
    return out


def items(task, n, size=3):
    return [dict(id=f"{task}:{i}", group=f"{task}-g{i // size}") for i in range(n)]


def test_frozen_block_aligns_cells_by_id():
    records = boolq_records(6)
    ids = [f"boolq:{i}" for i in (5, 0, 3, 1, 2, 4)]
    block = pe.frozen_block(records, ids, "accuracy", (4, 8))
    assert block["ids"] == ids
    assert set(block) == {"ids", "closed", "inline", "latent_empty", "right@4", "wrong@4",
                          "right@8", "wrong@8"}  # fmt: skip
    assert block["right@4"] == [float(i % 3 != 0) for i in (5, 0, 3, 1, 2, 4)]
    assert all(type(v) is float for v in block["closed"])


def test_arm_block_and_outputs():
    records = boolq_records(4)
    ids = [f"boolq:{i}" for i in range(4)]
    block = pe.arm_block(records, ids, "accuracy", 8)
    assert set(block) == {"ids", "right", "wrong", "latent_empty"}
    out = pe.outputs(records, ids, "boolq", 8)
    assert out["values"] == [
        r["predicted"] for r in records if r["route"] == "right" and r["cut"] == 8
    ]
    squad = squad_records(3)
    sids = [f"squad:{i}" for i in range(3)]
    assert pe.outputs(squad, sids, "squad", 4)["values"] == ["a0", "a1", "a2"]
    assert pe.arm_block(squad, sids, "contains", 4)["right"] == [1.0, 1.0, 1.0]


def test_duplicate_and_missing_cells_are_refused():
    records = boolq_records(3)
    with pytest.raises(ValueError, match="Duplicate cell"):
        pe.index(records + [copy.deepcopy(records[0])])
    ids = [f"boolq:{i}" for i in range(3)]
    gap = [
        r for r in records if not (r["id"] == "boolq:1" and r["route"] == "wrong" and r["cut"] == 8)
    ]
    with pytest.raises(ValueError, match="Missing wrong@8"):
        pe.frozen_block(gap, ids, "accuracy", (4, 8))
    with pytest.raises(ValueError, match="Missing"):
        pe.frozen_block(records, ids + ["boolq:99"], "accuracy", (4,))


def test_scores_keep_their_types():
    records = boolq_records(2)
    records[0]["correct"] = 1
    with pytest.raises(ValueError, match="bool"):
        pe.frozen_block(records, ["boolq:0", "boolq:1"], "accuracy", (4,))
    squad = squad_records(2)
    squad[0]["f1"] = "0.5"
    with pytest.raises(ValueError, match="number"):
        pe.frozen_block(squad, ["squad:0", "squad:1"], "f1", (4,))


def test_clusters_follow_item_order():
    assert pe.clusters(items("squad", 4, size=2)) == [
        "squad-g0",
        "squad-g0",
        "squad-g1",
        "squad-g1",
    ]
    with pytest.raises(ValueError, match="cluster label"):
        pe.clusters([dict(id="x", group="")])


def test_phase_a_power_feeds_the_frozen_rule():
    criterion = copy.deepcopy(CRITERION)
    criterion["bootstrap"]["resamples"] = 300
    n = 120
    records = dict(boolq=boolq_records(n), squad=squad_records(n))
    inputs = dict(boolq=items("boolq", n), squad=items("squad", n))
    out = pe.phase_a_power(records, inputs, 8, criterion)
    assert set(out["half_widths"]) == set(dd.TASKS)
    assert set(out["half_widths"]["boolq"]) == {"endpoint", "content"}
    assert type(out["underpowered"]) is bool
    # Identical cells at cut 4 and cut 8 give zero-width analogues on SQuAD.
    flat = dict(boolq=boolq_records(n, right=lambda i, c: i % 3 != 0), squad=squad_records(n))
    for r in flat["squad"]:
        if r["route"] == "right":
            r["f1"] = 0.7
    widths = pe.phase_a_power(flat, inputs, 8, criterion)["half_widths"]
    assert widths["squad"] == dict(endpoint=0.0, content=0.0)
