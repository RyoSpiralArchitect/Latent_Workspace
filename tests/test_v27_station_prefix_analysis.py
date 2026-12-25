"""CPU-only prefix tests. Constructed bits and perfect labels are not observations."""

import os
from itertools import product
from pathlib import Path

import analyze_v27_station_prefix as a
import pytest


def test_physical_orientation_does_not_follow_time():
    for b in a.BITS:
        for first in (False, True):
            pos = a.inputs.position(b, first)
            assert a.inputs.position(pos, first) == b
            assert pos[1] == str(int(first == bool(int(b[1]))))
    assert a.inputs.position("01", False) == "10"


def test_all_sixteen_squares_and_inverse_controls():
    for pattern in product((False, True), repeat=4):
        data = dict(zip(a.BITS, pattern, strict=True))
        effects = a.effects(data)
        assert effects["D"] == (effects["old"] + effects["fresh"]) / 2
        assert effects["N"] == (effects["old"] - effects["fresh"]) / 2
    for bits, label, d, n in (
        ("1010", "D_only", -1, 0),
        ("1100", "N_only", 0, -1),
        ("1001", "mixed", 0, 0),
        ("1111", "all", 0, 0),
        ("0000", "none", 0, 0),
    ):
        data = {b: v == "1" for b, v in zip(a.BITS, bits, strict=True)}
        assert a.category(data) == label
        assert a.effects(data)["D"] == d and a.effects(data)["N"] == n
    with pytest.raises(ValueError):
        a.effects({"00": 1, "11": 1})


def test_oracle_all_corners_and_missingness():
    path = Path(os.environ["V27_TOKENIZER"])
    units, labels, tasks = a.inputs.squares(path)
    assert len(units) == 512 and len(labels) == 2048 and len(tasks) == 1024
    assert all(x["kind"] == "direct" for x in labels.values())
    obs = {}
    for k, lab in labels.items():
        word = lab["answer"]
        obs[k] = dict(
            key=k,
            desired=word,
            first=True,
            bare=True,
            literal=True,
            cap=False,
            first_id=lab["answer_id"],
            token_ids=[lab["answer_id"], 2],
            text=word,
            ties=1,
        )
    rows = a.data(units, labels, obs)
    assert all(len(a.strata(rows)[site]) == 64 for site in a.BITS)
    for r in rows:
        for rt in a.ROUTES:
            for val in r[rt].values():
                val.update(p_target=0.9, p_neighbor=0.05, neighbor=r["words"]["N"], F=2, G=2)
    s = a.summarize(rows)
    assert s["stable"]["inline"]["all"]["line"]["bare"] == 64
    assert s["stable"]["workspace"]["all"]["edited"]["bare"] == 16
    assert s["stable"]["workspace"]["all"]["stable"]["bare"] == 48
    assert s["contrasts"]["00"]["bare"]["workspace"]["effects"]["D"] == 0
    assert s["ordinal"]["workspace"]["0"]["10"]["both"] == 64
    obs.pop(next(iter(tasks)))
    with pytest.raises(ValueError, match="key identity"):
        a.data(units, labels, obs)
