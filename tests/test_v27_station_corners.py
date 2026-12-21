"""Test the analysis clocks and ordinal algebra independently of any forward."""

import os
from pathlib import Path

import pytest
import v27_station_corners as corner
import v27_station_prefix_split as prefix


def test_positive_cue_can_repeat_one_word():
    a = dict(desired="stone", neighbor="moon", F=-4)
    b = dict(desired="moon", neighbor="stone", F=10)
    assert corner.split(a, b, "F") == dict(bias=7, cue=3, weakest=-4)
    assert corner.split(b, a, "F") == dict(bias=-7, cue=3, weakest=-4)
    with pytest.raises(ValueError):
        corner.split(a, a, "F")


def test_same_corner_from_either_chronology():
    for tr in (True, False):
        for top in (True, False):
            row = dict(train_first_before=tr, upper_before=top)
            for u in (True, False):
                a, b = corner.sort_pair(row, u)
                assert (a < 2) == tr and a % 2 == b % 2 == int(top != u)
                assert a ^ b == 2


def test_metrics_replay():
    root = corner.pub.HERE
    data = (root / "FIRST_METRICS.jsonl").read_bytes()
    assert corner.sha(data) == "8f9718c629d43279ae70560754d226eed58770a701dd60fc5b0c12a3d522e0b5"
    replay = corner.from_metrics(Path(os.environ["V27_TOKENIZER"]), root, data)
    assert replay == (root / "CORNERS.json").read_bytes()


def test_prefix_only_reassigns_the_two_train_destinations():
    ex = (
        "Train 602 stops at platform C.\nTrain 158 stops at platform B.\n"
        "Platform C: stone, moon.\nPlatform B: fish, tree."
    )
    for n in (0, 1):
        for p in (0, 1):
            got = prefix.swap(ex, n, p)
            assert got.splitlines()[2:] == ex.splitlines()[2:]
            assert prefix.st.solve(got, "What is the first word at platform C?") == "stone"
            assert prefix.st.solve(got, "Which platform does train 602 stop at?") == "CB"[n ^ p]
            assert prefix.swap(got, n, p) == ex


def test_prefix_design_has_no_new_observations():
    d = prefix.propose(Path(os.environ["V27_TOKENIZER"]))
    assert d["new_observed"] == d["updates"] == d["model_calls"] == 0
    assert d["planned_new"] == d["already_observed"] == 1024
    assert prefix.panel.prior.pilot.pretty(d) == prefix.PLAN.read_bytes()
