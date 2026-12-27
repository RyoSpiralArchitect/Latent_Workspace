"""Descriptive timing only: fixed FT01 example and malformed synthetic variants."""

import gzip
import json
import runpy
from pathlib import Path

import pytest

profile = runpy.run_path(str(Path(__file__).with_name("elapsed.py")))


@pytest.fixture()
def pair():
    with gzip.open(profile["OLD"]) as f:
        archive = json.load(f)
    return tuple(
        json.loads(archive["raw/canary_I/" + name]) for name in ("step1.json", "TIMING_1.json")
    )


def test_known_breakdown(pair):
    info = profile["parts"](*pair, True)
    assert info["n"] == 69
    assert info["rows_s"] == pytest.approx(188.641303)
    assert info["hash_interval_s"] == pytest.approx(506.955111)
    assert info["update_s"] == pytest.approx(104.898759)
    assert info["timed_s"] == pytest.approx(800.495172)
    assert info["legacy_s"] + info["x_s"] == pytest.approx(info["rows_s"])


def test_missing_hash_is_not_a_check(pair):
    for row in pair[1]["rows"]:
        row["hash_seconds"] = 0
    with pytest.raises(ValueError, match="hash_seconds"):
        profile["parts"](*pair, True)
    clean = profile["parts"](*pair, False)
    assert clean["timed_s"] == clean["excluding_hash_interval_s"]


@pytest.mark.parametrize("error", ["permuted", "wrong_step", "not_finite", "trailer"])
def test_mixed_or_impossible_timings(pair, error):
    step, timing = pair
    if error == "permuted":
        timing["rows"].reverse()
    elif error == "wrong_step":
        timing["step"] += 1
    elif error == "not_finite":
        timing["step_seconds"] = float("nan")
    else:
        step["rows"][-1]["role"] = timing["rows"][-1]["role"] = "ce"
    with pytest.raises(ValueError):
        profile["parts"](step, timing, False)
