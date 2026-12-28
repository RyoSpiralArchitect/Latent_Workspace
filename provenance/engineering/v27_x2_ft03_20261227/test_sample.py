"""Dry checks must neither lower a floor nor run any stage."""

import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sample as dry  # noqa: E402


@pytest.mark.parametrize("stage", dry.STAGES)
@pytest.mark.parametrize("bad", ["none", "host", "disk", "gpu", "busy"])
def test_one_unit_short(stage, bad):
    disk = (119 if stage == "training" else 123.75) * dry.GIB
    result = dry.bounds(
        stage,
        100 * dry.GIB - int(bad == "host"),
        int(disk) - int(bad == "disk"),
        31 * 1024 - int(bad == "gpu"),
        [1] if bad == "busy" else [],
    )
    assert sum(result.values()) == int(bad != "none")
    if bad != "none":
        assert next(k for k, v in result.items() if v).startswith(bad)


def test_no_extra_stage():
    with pytest.raises(ValueError):
        dry.bounds("retry", 120 * dry.GIB, 140 * dry.GIB, 32512, [])
