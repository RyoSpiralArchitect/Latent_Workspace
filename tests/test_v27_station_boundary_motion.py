"""Post-plan movements must be paired, signed, strict and replayable."""

import json
import os
from pathlib import Path

import pytest
import v27_station_boundary_motion as m


def test_crossed_not_pooled():
    x = m.summarize([(2, 1, -2, -1), (-1, 3, 3, 2), (1, -1, 0, 4)])
    assert x["first"] == {"+-": 1, "-+": 1, "+=": 1}
    assert x["second"] == {"+-": 1, "++": 1, "-+": 1}
    assert x["first_larger_than_sibling_both_rows"] == {"+-": 1}
    assert x["first_above_minus_below"] == {"+": 2, "-": 1}
    with pytest.raises(ValueError, match="duplicate site"):
        list(m.positions([dict(log="a", entity=1, site="00")] * 2, "workspace"))


def test_motion_from_closed_compact_output(tmp_path):
    path = Path(os.environ["V27_TOKENIZER"])
    result = m.products(path, None)
    assert set(result) == {"MOTION.json"}
    assert result["MOTION.json"] == (m.pub.PLAN / "MOTION.json").read_bytes()
    w = json.loads(result["MOTION.json"])["routes"]["workspace"]
    assert w["matched"]["G/all"]["first"]["+-"] == 136
    assert w["lower_first_bare"]["neighbor_only"] == 20
    assert w["budgets"]["all"]["outside"]["change"] == {"+": 1018, "-": 6}
    incomplete = tmp_path / "empty"
    incomplete.touch()
    with pytest.raises(ValueError, match="pulse hash"):
        m.named_masses([], path, incomplete)
