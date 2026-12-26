"""Offline alignment fixtures: FT01 bytes + simulated new measurements, never a live result."""

import gzip
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_local as replay  # noqa: E402


@pytest.mark.parametrize("case", ["ok", "byte", "prefix", "phase", "absent"])
def test_compare_identical_step_at_identical_boundary(tmp_path, case):
    plan = replay.read(replay.ROOT / replay.gate.PLAN)
    replay.gate.validate(plan)
    cfg = replay.ft.recipe(plan)
    pin = plan["recovery"]
    with gzip.open(replay.ROOT / pin["archive"], "rt", encoding="utf-8") as f:
        prior = json.load(f)
    d = tmp_path / "canary_I"
    d.mkdir()
    for name in pin["reference"]:
        data = prior["raw/canary_I/" + name].encode()
        if case == "byte" and name == "step1.json":
            data += b" "
        (d / name).write_bytes(data)
    records = [json.loads(s) for s in prior["raw/canary_I/HOST_RESOURCES.jsonl"].splitlines()]
    records[-1]["available_bytes"] += 27 * replay.GIB
    if case == "prefix":
        del records[4]
    if case != "absent":
        records.append(
            dict(
                phase="saved" if case == "phase" else "before_snapshot:checkpoint_write",
                available_bytes=65 * replay.GIB,
            )
        )
    (d / "HOST_RESOURCES.jsonl").write_text("".join(json.dumps(z) + "\n" for z in records))
    for phase in replay.ft.host.PHASES:
        replay.ex.write_new(replay.ft.host.filename(d, 1, phase), {"fixture_only": True})
    if case != "ok":
        with pytest.raises(ValueError):
            replay.inline_memory_comparison(tmp_path, plan, cfg)
        return
    report = replay.inline_memory_comparison(tmp_path, plan, cfg)
    assert report["rows"] == 69 and report["snapshot_required"] == 56 * replay.GIB
    assert report["step_complete_delta"] == 27 * replay.GIB
    assert report["next_snapshot_sample"] == 65 * replay.GIB
    assert report["prior_complete_available"] == 43721969664
