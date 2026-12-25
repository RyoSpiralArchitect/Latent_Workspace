"""CPU-only sentinels before BOUNDARY01. No observed replies."""

import os
from pathlib import Path

import analyze_v27_station_boundary as a
import pytest

A, B = a.A, a.B


def test_delta_is_late_minus_early_after_moving_the_gap():
    y = {n: {A: 10, B: 10 + v} for n, v in zip(a.BITS, (3, 1, 0, 6), strict=True)}
    assert a.effect(y) == {"00": 3, "01": 1, "10": 0, "11": 6, "N0": -2, "N1": 6, "avg": 2}
    control = {n: {A: 2, B: 3} for n in a.BITS}
    assert a.effect(control)["avg"] == 0
    y["10"].pop(B)
    with pytest.raises(ValueError):
        a.effect(y)


def test_opaque_census_bystanders_and_sibling_cost():
    units, labs, tasks, pairs = a.inp.build(Path(os.environ["V27_TOKENIZER"]))
    assert len(pairs) == 2048 and len(tasks) == 4096 and tasks.keys() == labs.keys()
    assert not any(p["parent"] in tasks for p in pairs)
    by = {(x["route"], *a.px.prior.score.at(x)): x for x in labs.values()}
    obs = {}
    for k, r in labs.items():
        n = by[r["route"], r["record"], "direct", r["entity"], 1 - r["slot"]]
        obs[k] = dict(
            key=k,
            desired=r["answer"],
            text=r["answer"],
            first=True,
            bare=True,
            literal=True,
            cap=False,
            token_ids=[r["answer_id"], 2],
            ties=1,
            p_target=0.9,
            p_neighbor=0.01,
            F=5.0,
            G=4.5,
            neighbor=n["answer"],
        )
    rows = a.align(units, labs, obs)
    s = a.summarize(rows)
    stable = s["stable"]["workspace"]["both"]
    assert stable["edited"]["bare"] == 16 and stable["stable"]["bare"] == 48
    assert stable["line"]["bare"] == 64 and stable["question"]["bare"] == 128
    assert s["sites"]["00"]["effects"]["bare"]["workspace_minus_inline"]["avg"]["mean"] == 0
    row = next(x for x in rows if x["site"] == "00")
    err = row["workspace"]["01"][A]
    err.update(first=False, bare=False, literal=False, F=-2, G=-2, text=err["neighbor"])
    s = a.summarize(rows)
    assert s["sites"]["00"]["effects"]["bare"]["workspace_minus_inline"]["N0"]["mean"] == 1 / 64
    assert s["ordinal"]["0"]["cells"]["workspace"]["01"]["first_repaired_second_kept"] == 1
    assert s["stable"]["workspace"]["both"]["line"]["bare"] == 63
    sibling = next(
        x
        for x in rows
        if x["log"] == row["log"] and x["entity"] == row["entity"] and x["site"] == "01"
    )
    bad = sibling["workspace"]["01"][B]
    bad.update(first=False, bare=False, literal=False, F=-1, G=-1, text=bad["neighbor"])
    s = a.summarize(rows)
    assert s["ordinal"]["0"]["cells"]["workspace"]["01"]["first_repaired_second_kept"] == 0
    assert s["ordinal"]["0"]["cells"]["workspace"]["01"]["two_words_A_then_B"]["0110"] == 1
    with pytest.raises(ValueError, match="disjoint"):
        a.align({A: units[A], B: units[A]}, labs, obs)
    obs.pop(next(iter(obs)))
    with pytest.raises(ValueError, match="entire new census"):
        a.align(units, labs, obs)
