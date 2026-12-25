"""No-model fixtures. They exercise the input seal and decisions, never admit a run."""

import copy
import json
import os
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
import v27_booth_endpoints as measure
import v27_booth_panel as panel
import v27_ft_readiness as readiness

BASE = (0,) * len(panel.AXES)
IDX = BASE, ("composed", 0, 0), "workspace"


@pytest.fixture(scope="module")
def path():
    return Path(os.environ["V27_TOKENIZER"])


@pytest.fixture(scope="module")
def grid(path):
    return panel.material(path)


@pytest.fixture(scope="module")
def tok(path):
    return panel.tokenizer(path)


def test_offline_contract(path, monkeypatch):
    monkeypatch.setenv("CUDA_VISIBLE_DEVICES", "")
    report = readiness.build(path)
    readiness.verify(report)
    assert report["status"] == "HOLD_NO_DISPATCH" and not report["authorization"]
    assert not any(report["actions"].values())
    assert report["learner"]["capacity"]["subtotal_gib"] == 177.75
    assert report["learner"]["per_arm"]["X"] == 512
    assert report["prior"]["joint"] == 1 and report["prior"]["groups"] == 4
    for keys, bad in (
        (("authorization",), 0),
        (("learner", "material"), "x1"),
        (("learner", "backbone", "cut"), 8),
        (("learner", "coefficients", "preservation"), 0.0),
        (("learner", "per_arm", "C"), 20860 + 512),
        (("prior", "decision"), "PASS"),
        (("development", "forced_tokens"), 1),
        (("development", "views", "inline", "labels_sha256"), "0" * 64),
    ):
        altered = copy.deepcopy(report)
        update = altered
        for k in keys[:-1]:
            update = update[k]
        update[keys[-1]] = bad
        with pytest.raises(ValueError, match="contract drift"):
            readiness.verify(altered)
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES")
    with pytest.raises(ValueError, match="isolation"):
        readiness.build(path)


def test_reference_and_manifest_drift(tmp_path, monkeypatch):
    lock = tmp_path / "lock"
    lock.write_bytes(readiness.LOCK.read_bytes() + b" ")
    monkeypatch.setattr(readiness, "LOCK", lock)
    with pytest.raises(ValueError, match="unexpected"):
        readiness.verify(json.loads(lock.read_bytes()))


def test_link_and_bystander_controls(grid):
    tasks, labels = grid
    assert panel.solve(next(panel.displays())[1], "Which booth is assigned to Alice?") == "J"
    assert labels[IDX]["answer"] == "rain"
    for axis, wanted in (
        ("link", "book"),
        ("tag", "book"),
        ("edit", "bird"),
        ("title", "Rain"),
        ("slot", "gold"),
        ("other_slot", "rain"),
        ("name_order", "rain"),
        ("fact_order", "rain"),
    ):
        a = panel.flip(BASE, axis), IDX[1], IDX[2]
        assert labels[a]["answer"] == wanted
        assert tasks[a]["query_ids"] == tasks[IDX]["query_ids"]
        assert tasks[a]["memory_ids"] != tasks[IDX]["memory_ids"]
    counts = Counter(
        (name, place, moves)
        for axis, name, place, moves, *_ in panel.edges(tasks, labels, "inline")
        if axis == "edit" and name == "composed"
    )
    assert counts == {
        ("composed", "edited", True): 256,
        ("composed", "sibling", False): 256,
        ("composed", "bystander", False): 512,
    }


def test_no_hidden_answer_or_omitted_question(grid):
    tasks, labels = grid
    altered = dict(tasks)
    altered[IDX] = dict(tasks[IDX], answer="rain")
    with pytest.raises(ValueError, match="native alignment"):
        panel.audit(altered, labels)
    altered.pop(IDX)
    with pytest.raises(ValueError, match="complete input"):
        panel.audit(altered, labels)
    wrong = dict(labels)
    key = panel.flip(BASE, "edit"), IDX[1], IDX[2]
    wrong[key] = dict(labels[key], answer="rain")
    with pytest.raises(ValueError, match="fixed-question"):
        list(panel.edges(tasks, wrong, "workspace"))


def test_exchange_names_or_contents_only():
    all_logs = {k: text for k, text, _ in panel.displays()}
    base = all_logs[BASE]
    names = panel.partner(BASE, "names_only")
    words = panel.partner(BASE, "contents_only")
    assert all_logs[names] == base.replace("Alice", "%").replace("David", "Alice").replace(
        "%", "David"
    )
    assert all_logs[words] == (
        base.replace("rain, gold", "%")
        .replace("book, star", "rain, gold")
        .replace("%", "book, star")
    )
    assert panel.partner(names, "names_only") == panel.partner(words, "contents_only") == BASE


def fixture(tok, labels, ids, *, z=None, idx=IDX, supplied=()):
    if z is None:
        z = np.full(32768, -12.0)
        z[ids[0]] = 4
    return measure.score(
        tok, labels, idx, key=labels[idx]["key"], token_ids=ids, first_logits=z, supplied=supplied
    )


def test_first_choice_is_not_success(grid, tok):
    _, labels = grid
    lower, title = labels[IDX]["answer_ids"]
    exact = fixture(tok, labels, [lower, 2])
    assert exact["text"] == "rain"
    assert all(exact[k] for k in ("first", "bare", "canonical", "exact", "immediate_eos"))
    upper = fixture(tok, labels, [title, 2])
    assert upper["bare"] and not upper["exact"] and upper["requested_case_gap"] < 0
    punctuation = tok.encode(" rain.", add_special_tokens=False).ids
    extra = fixture(tok, labels, punctuation + [2])
    assert extra["first"] and not extra["bare"] and not extra["immediate_eos"]
    cap = fixture(tok, labels, [lower] * 24)
    assert cap["stop"] == "cap" and not cap["bare"]
    with pytest.raises(ValueError, match="supplied"):
        fixture(tok, labels, [lower, 2], supplied=(lower,))
    with pytest.raises(ValueError, match="invalid suffix"):
        fixture(tok, labels, [lower])


def test_relative_win_can_lose_the_vocabulary(grid, tok):
    _, labels = grid
    first = labels[IDX]["answer_ids"][0]
    sibling = labels[BASE, ("composed", 0, 1), "workspace"]["answer_ids"][0]
    z = np.full(32768, -9.0)
    z[[first, sibling, 2]] = [1, 0, 20]
    obs = fixture(tok, labels, [2], z=z)
    assert obs["margin"] > 0 and obs["pair_mass"] < 1e-6
    assert obs["best_vs_outside"] < 0 and obs["origin"] == "outside"
    assert not obs["first"] and not obs["bare"]
    z[first] = 20
    assert fixture(tok, labels, [2], z=z)["ties"] == 2
    with pytest.raises(ValueError, match="greedy"):
        fixture(tok, labels, [first, 2], z=z)
    with pytest.raises(ValueError, match="vocabulary"):
        fixture(tok, labels, [2], z=z[:-1])


def test_spill_and_missingness_cannot_disappear(grid):
    _, labels = grid

    def scores(route, failures=(), missing=(), invalid=()):
        for (k, q, view), row in labels.items():
            if q[0] != "composed" or view != route or (k, q) in missing:
                continue
            yield dict(key=row["key"], bare=(k, q) not in failures, invalid=(k, q) in invalid)

    def table(route="workspace", **status):
        return measure.edit_table(
            labels, scores(route, **status), route=route, kind="composed", endpoint="bare"
        )

    edited = (BASE, ("composed", 0, 0))
    sibling = (BASE, ("composed", 0, 1))
    other = (BASE, ("composed", 1, 1))
    reference = table(failures=[edited])
    collateral = table(failures=[sibling])
    flow = measure.transitions(reference, collateral)
    assert flow["target_repairs_by_protection"] == {("right", "wrong"): 1}
    assert flow["joint"] == {("right", "right"): 255, ("wrong", "wrong"): 1}
    clean = measure.transitions(reference, table())
    assert clean["target_repairs_by_protection"] == {("right", "right"): 1}
    assert clean["both_assignments"] == {("wrong", "right"): 1, ("right", "right"): 127}
    assert clean["protected_repairs_by_swapped_joint"] == {("right", "right"): 1}
    reverse = measure.transitions(table(), reference)
    assert reverse["target_losses_by_protection"] == {("right", "right"): 1}
    assert reverse["protected_losses_by_swapped_joint"] == {("right", "right"): 1}
    assert measure.transitions(collateral, reference)["target_losses_by_protection"] == {
        ("wrong", "right"): 1
    }
    partial = table(missing=[edited], invalid=[other])
    assert partial[BASE]["cells"] == {"missing": 1, "invalid": 1, "right": 6}
    assert measure.transitions(reference, partial)["joint"]["wrong", "unavailable"] == 1
    assert sum(measure.transitions(reference, partial)["joint"].values()) == 256
    assert Counter(measure.assignment_pairs(partial).values()) == {"right": 127, "unavailable": 1}
    with pytest.raises(ValueError, match="same route"):
        measure.transitions(reference, table("inline"))
    partial.pop(BASE)
    with pytest.raises(ValueError, match="denominator"):
        measure.transitions(reference, partial)
    x = next(scores("workspace"))
    with pytest.raises(ValueError, match="duplicate"):
        measure.edit_table(labels, [x, x], route="workspace", kind="composed", endpoint="bare")


@pytest.mark.parametrize("marker", [1, 0, "true", None, []])
def test_invalid_marker_is_boolean_only(grid, marker):
    _, labels = grid
    row = dict(key=labels[IDX]["key"], bare=True, invalid=marker)
    with pytest.raises(ValueError, match="Boolean"):
        measure.edit_table(labels, [row], route="workspace", kind="composed", endpoint="bare")


def test_fixed_control_stratum_and_position_shortcut(grid):
    _, labels = grid
    controls = {r: [] for r in panel.ROUTES}
    for (_, q, route), lab in labels.items():
        if q[0] != "composed":
            controls[route].append(dict(key=lab["key"], bare=True))
    original = measure.control_stratum(labels, controls)
    assert Counter(original.values()) == {"right": 256}
    controls["workspace"][0]["bare"] = False
    assert measure.control_stratum(labels, controls)[BASE] == "wrong"
    controls["inline"].pop(0)
    assert measure.control_stratum(labels, controls)[BASE] == "unavailable"
    assert original[BASE] == "right"
    for route in panel.ROUTES:
        assert measure.position_control(labels, route) == dict(
            joint=128,
            protected_repairs=128,
            both_assignments=0,
            repaired_but_swap_wrong=128,
        )
