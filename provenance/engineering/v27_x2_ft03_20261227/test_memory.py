"""Offline alignment fixtures: FT01 bytes + simulated new measurements, never a live result."""

import gzip
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_local as replay  # noqa: E402


def test_real_header_projection_with_simulated_pool(tmp_path, monkeypatch):
    """Run the actual callback on metadata, not on allocated 7B gradients."""
    import projection

    monkeypatch.syspath_prepend(str(replay.ROOT / "tests"))
    import test_v27_x2_efficiency as fixture

    plan = replay.read(replay.ROOT / replay.gate.PLAN)
    forecast = projection.predict()
    assert forecast == replay.read(HERE / "PROJECTION.json")
    assert forecast["type"] == "PROJECTION_NOT_TELEMETRY"
    sizes = replay.read(HERE / "HEADER_SIZES.json")["parameter_bytes"]
    snapshot = fixture.Pool.snapshot
    floor = plan["resources"]["host_abort_available_gib"] * replay.GIB
    create = fixture.host.step_boundary

    def boundary(device, output, step, toy_floor, *, group_bytes):
        assert toy_floor == 400
        return create(device, output, step, floor, group_bytes=group_bytes)

    def available(pool):
        return snapshot(pool) | {"available": 112 * replay.GIB}

    monkeypatch.setattr(fixture.Pool, "snapshot", available)
    monkeypatch.setattr(fixture, "SIZES", sizes)
    monkeypatch.setattr(fixture, "BUDGET", forecast["group_target"])
    monkeypatch.setattr(fixture.host, "step_boundary", boundary)
    result = fixture.run(tmp_path, monkeypatch)
    stats, files = replay.release_files(tmp_path, 1, result, plan)
    assert stats["conversion_groups"] == forecast["group_count"] == 14
    assert len(files) == 15 and set(tmp_path.iterdir()) == files
    records = {a["group_index"]: a for a in map(replay.read, files) if "group_index" in a}
    for i, group in enumerate(forecast["groups"]):
        item = records[i]
        assert item["bf16_bytes"] == sizes[group["start_inclusive"] : group["end_exclusive"]]
        for key in ("before", "after"):
            bank = item[key]["pinned"]["allocated_bytes.current"] - 12  # unrelated live bytes
            assert bank + group["fp32_bytes"] == group[key + "_drain"]


@pytest.mark.parametrize("case", ["ok", "missing", "extra", "wrong-index", "wrong-budget"])
def test_complete_conversion_inventory(tmp_path, monkeypatch, case):
    """Keep the original grouped-return fixture; scale bytes, not the live policy."""
    monkeypatch.syspath_prepend(str(replay.ROOT / "tests"))
    import test_v27_x2_efficiency as fixture

    plan = replay.read(replay.ROOT / replay.gate.PLAN)
    replay.gate.validate(plan)
    unit = replay.GIB // fixture.BUDGET
    snapshot = fixture.Pool.snapshot

    def available(pool):
        return snapshot(pool) | {"available": 112 * replay.GIB}

    monkeypatch.setattr(fixture.Pool, "snapshot", available)
    monkeypatch.setattr(fixture, "SIZES", [n * unit for n in fixture.SIZES])
    monkeypatch.setattr(fixture, "BUDGET", replay.GIB)
    factory = fixture.host.step_boundary

    def boundary(device, output, step, floor, *, group_bytes):
        assert floor == 400  # floor hard-coded in the toy fixture
        real_floor = plan["resources"]["host_abort_available_gib"] * replay.GIB
        return factory(device, output, step, real_floor, group_bytes=group_bytes)

    monkeypatch.setattr(fixture.host, "step_boundary", boundary)
    update = fixture.run(tmp_path, monkeypatch)
    host = replay.ft.host
    if case == "missing":
        host.filename(tmp_path, 1, "during_conversion_0001").unlink()
    if case == "extra":
        replay.ex.write_new(host.filename(tmp_path, 1, "during_conversion_0003"), {})
    if case == "wrong-index":
        path = host.filename(tmp_path, 1, "after_conversion")
        path.write_text(json.dumps(replay.read(path) | {"group_index": 1}))
    if case == "wrong-budget":
        plan["recovery"]["conversion_group_bytes"] //= 2
    if case != "ok":
        with pytest.raises(ValueError):
            replay.release_files(tmp_path, 1, update, plan)
        return
    stats, wanted = replay.release_files(tmp_path, 1, update, plan)
    assert stats["conversion_groups"] == 3
    assert set(tmp_path.iterdir()) == wanted and len(wanted) == 4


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
