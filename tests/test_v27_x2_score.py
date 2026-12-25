"""Counterexamples, not model replies: make each site obey a distinct causal toy."""

import json
import math
from copy import deepcopy

import check_v27_x2_recurrence as history
import pytest
import read_v27_x2_addresses as address
import score_v27_x2_path as s

p = s.panel


def make():
    rows = {a["id"]: a for a in map(json.loads, p.panel.INLINE.read_bytes().splitlines())}
    synthetic = []
    for group in p.groups(dict.fromkeys(("inline", "workspace"), rows)):
        route, items = group
        for op in p.operations():
            spec = p.condition(group, op)
            kind, site, d, i, j = op
            a, b = items[i], items[j]
            # R17 and K17 move in tandem, I17 does nothing. A20 only needs earlier context.
            taken = b if (site, d) in (("R", 17), ("K", 17), ("A", 20), ("V", 19)) else a
            loss = (
                route == "workspace"
                and taken["card"] == "current pass"
                and taken["overlap"] == "gold"
            )
            correct = int(not loss)
            w = a["gold"] if correct else a["neighbor"]
            val = -2 if loss else 2
            synthetic.append(
                dict(
                    spec,
                    **{
                        k: a[k]
                        for k in (
                            "card",
                            "line",
                            "gold",
                            "neighbor",
                            "overlap",
                            "owner",
                            "other_slot",
                        )
                    },
                    index=len(synthetic),
                    bare=correct,
                    first_gold=correct,
                    strict=correct,
                    ties=1,
                    text=w,
                    first=p.panel.base.ALTERNATIVES[w],
                    first_word=w,
                    stop_reason="eos",
                    two_tokens=1,
                    label="target" if correct else "neighbor",
                    family=val,
                    binding=val,
                    title=val,
                    binding_bal=val,
                    spelling=0.0,
                    spelling_bal=0.0,
                )
            )
    return synthetic


def test_census():
    rows = make()
    clean, grid = s.pack(rows)
    assert len(clean) == 768 and len(grid) == 176
    physical = address.by_position(grid)
    assert len(list(address.mismatches(physical))) == 64
    cases = list(address.within(physical))
    assert len(cases) == 800
    assert all(
        x["lost_reciprocal"] == 16
        for x in cases
        if x["route"] == "workspace" and x["edge"] == "pass.gold" and x["site"] == "V19"
    )
    assert all(x["slot2_minus_slot1"] == 0 for x in address.effects(physical))
    rows_read = list(address.comparisons(physical))
    assert len(rows_read) == 960
    assert all(x["abs_interaction"] == x["abs_full_minus_kept"] == 0 for x in rows_read)
    key = ("return", "workspace", 1, "pass.gold")
    focal = grid[key]
    assert len(focal) == 8
    for layer in focal.values():
        assert s.contrast(layer, "family", "clean") == (-4, 4, -4)
        assert s.contrast(layer, "family", "R17-R16") == (-4, 4, -4)
        for expr in ("R17-K17", "I17", "I19", "A20-I19-V19", "A20-V19"):
            assert s.contrast(layer, "family", expr) == (0, 0, 0)
        a, b, x, y = layer["V19"]
        assert s.outcomes(a, b, x, y)["lost_reciprocal"] == 1
        assert s.outcomes(a, b, x, b)["lost_reciprocal"] == 0
        assert s.outcomes(a, a, x, a)["f_damage"] == 1
    for g in grid["return", "workspace", 1, "slot:current pass:gold"].values():
        left, right, *_ = g["V19"]
        assert left["other_slot"] == 1 and right["other_slot"] == 2
        assert left["owner"] == right["owner"]
    assert sum(1 for _ in s.pairs(grid)) == 28160
    assert sum(1 for _ in s.behaviors(grid)) == 3520
    assert (
        next(
            z
            for z in s.crossed(grid)
            if z["contrast"] == "pass-permit.W-I"
            and z["metric"] == "family"
            and z["term"] == "V19"
            and z["level"] == "gold"
        )["mean"]
        == -4
    )
    with pytest.raises(ValueError, match="budget"):
        s.pack(rows[:-1])
    rows[2]["family"] += 1
    with pytest.raises(ValueError, match="margin"):
        s.pack(rows)


def test_reject_duplicate_self_even_with_identical_logits_and_reindexed_rows():
    rows = make()
    i, j = [k for k, r in enumerate(rows) if r["kind"] == "self"][:2]
    rows[j] = dict(rows[i], index=j)
    with pytest.raises(ValueError, match="ordered operation"):
        s.pack(rows)


def test_reject_impossible_grade_and_unpinned_replay(tmp_path):
    rows = make()
    next(r for r in rows if r["kind"] == "pass.gold")["bare"] = 100
    with pytest.raises(ValueError, match="binary grades"):
        s.pack(rows)
    report, proof = tmp_path / "report", tmp_path / "proof"
    report.write_text("{}")
    proof.write_text("{}")
    with pytest.raises(ValueError, match="historical replay pins"):
        s.analyze(report, "0" * 64, proof, tmp_path / "out")
    assert not (tmp_path / "out").exists()


def test_case_pooling():
    data = dict(family=1, binding=1, title=-1, spelling=-2, spelling_bal=-1)
    assert s.margin(data) == pytest.approx(math.log((math.exp(1) + math.exp(-1)) / 2))
    assert s.stats([-2, -1, 0, 0, 0, 1, 2, 3])["n_zero"] == 3


def test_recurrence():
    fields = {k: "a" for k in (*history.KEY, *history.VALUES)}
    fields.update(
        kind="clean", index=1, pulse=dict(states=dict.fromkeys(history.COMMON | {"A32"}, "from"))
    )
    now = deepcopy(fields)
    now["index"] = 100
    del now["pulse"]["states"]["A32"]
    history.agree(fields, now)
    for key in history.VALUES:
        with pytest.raises(ValueError, match="changed"):
            history.agree(fields, {**now, key: "changed"})
    now["pulse"]["states"]["A20"] = "different"
    with pytest.raises(ValueError, match="changed state"):
        history.agree(fields, now)
