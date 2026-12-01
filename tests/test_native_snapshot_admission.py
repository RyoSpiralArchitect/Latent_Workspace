"""Operation-aware accounting and unchanged tiny owner update/save/replay."""

import copy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import native_snapshot_admission as io  # noqa: E402
import run_v22_full_ft as old  # noqa: E402


def fixture(available=200 * io.ex.GIB):
    plan = dict(
        snapshot_host_extra_bytes=32 * io.ex.GIB,
        resources=dict(host_abort_available_gib=24, disk_free_gib=50),
        checkpoint_names=["canary.pt"],
        checkpoint_max_bytes=28 * io.ex.GIB,
    )
    core = SimpleNamespace(
        legacy=SimpleNamespace(backward=SimpleNamespace(host_available=lambda: available))
    )
    return core, plan


@pytest.mark.parametrize("operation,forecast", list(io.OPERATIONS.items()))
def test_independent_host_and_operation_disk_accounting(operation, forecast):
    core, plan = fixture()
    events = []
    io.admit(core, plan, lambda *a, **kw: events.append((a, kw)), operation=operation)
    assert events == [((f"before_snapshot:{operation}",), dict(forecast_bytes=forecast))]


@pytest.mark.parametrize("operation", list(io.OPERATIONS))
def test_host_snapshot_reserve_is_not_relaxed(operation):
    core, plan = fixture(56 * io.ex.GIB - 1)
    events = []
    with pytest.raises(ValueError, match="independent snapshot host"):
        io.admit(core, plan, lambda *a, **kw: events.append(a), operation=operation)
    assert events == []


@pytest.mark.parametrize("operation", ["checkpoint_read", "payload_hash"])
def test_ft03_free_space_is_sufficient_for_no_new_tensor_file(operation):
    core, plan = fixture()

    def guard(phase, forecast_bytes):
        io.ex.require(76828856320 - forecast_bytes >= 50 * io.ex.GIB, "Forecast disk envelope")

    io.admit(core, plan, guard, operation=operation)
    with pytest.raises(ValueError, match="Forecast disk envelope"):
        io.admit(core, plan, guard, operation="checkpoint_write")


@pytest.mark.parametrize("operation", list(io.OPERATIONS))
def test_disk_floor_still_rejects_every_operation(operation):
    core, plan = fixture()

    def guard(phase, forecast_bytes):
        io.ex.require(50 * io.ex.GIB - 1 - forecast_bytes >= 50 * io.ex.GIB, "disk floor")

    with pytest.raises(ValueError, match="disk floor"):
        io.admit(core, plan, guard, operation=operation)


def test_unknown_operation_never_queries_resources():
    with pytest.raises(ValueError, match="Explicit snapshot"):
        io.admit(None, {}, None, operation="automatic")


@pytest.mark.parametrize("count,gib", [(0, 0), (1, 32), (2, 60)])
def test_future_write_forecast_includes_last_real_write_reserve(count, gib):
    assert io.future_write_bytes(28 * io.ex.GIB, count) == gib * io.ex.GIB


@pytest.mark.parametrize(
    "size,count",
    [
        (0, 1),
        (33 * io.ex.GIB, 1),
        (28 * io.ex.GIB, -1),
        (28 * io.ex.GIB, True),
        (28 * io.ex.GIB, 1.0),
    ],
)
def test_bad_forecast_rejected(size, count):
    with pytest.raises(ValueError):
        io.future_write_bytes(size, count)


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_save_read_payload_and_next_update_exact_against_legacy(tmp_path, dtype):
    from test_native_owner import setup

    owner, _ = setup(dtype=dtype)
    original = copy.deepcopy(owner.graph)
    core, plan = fixture()
    # Legacy body uses this same reserve for every operation. The new helper
    # must keep the complete numerical/serialization result, not that mistake.
    core.snapshot_admission = lambda p, g, full: io.admit(core, p, g, operation="checkpoint_write")
    paths = {name: tmp_path / name for name in ("old", "new", "next", "replay")}
    for path in paths.values():
        path.mkdir()
    rows = [
        dict(
            key="row",
            split="train",
            role="world",
            mode="affected",
            input_ids=[3, 4, 5, 6, 7, 8],
            labels=[-100, -100, 5, 6, 7, 8],
            memory_ids=[9, 10],
            supervised_tokens=4,
        )
    ]
    events = []

    def guard(phase, **kw):
        events.append((phase, kw))

    old.common.update(owner, rows, ["row"], guard, paths["old"], 1)
    args_old = SimpleNamespace(output=paths["old"], checkpoints=paths["old"])
    args_new = SimpleNamespace(output=paths["new"], checkpoints=paths["new"])
    legacy = old.checkpoint(owner, core, args_old, plan, guard, "canary.pt")
    saved = io.checkpoint(owner, core, args_new, plan, guard, "canary.pt")
    assert legacy["state_sha256"] == saved["state_sha256"]
    expected = old.common.update(owner, rows, ["row"], guard, paths["next"], 2)
    expected_payload = io.payload_sha(owner, core, plan, guard)
    args = SimpleNamespace(output=paths["replay"], checkpoints=paths["new"])
    restored = io.restore(
        original,
        owner.config,
        owner.run_contract,
        core,
        args,
        plan,
        guard,
        paths["new"],
        "canary.pt",
    )
    actual = old.common.update(restored, rows, ["row"], guard, paths["replay"], 2)
    old.common.exact(actual, expected, "exact rows, gradients and full owner state")
    assert io.payload_sha(restored, core, plan, guard) == expected_payload
    assert [p.name for p in paths["replay"].glob("*.pt")] == []
    assert ("before_snapshot:checkpoint_read", dict(forecast_bytes=0)) in events


def test_payload_not_materialized_when_host_admission_fails():
    core, plan = fixture(0)
    with pytest.raises(ValueError, match="independent snapshot"):
        io.payload_sha(None, core, plan, None)


# V26 Phase B review additions; the cases above are FT04's, byte for byte. The
# end-to-end case above routes the legacy body through the write admission, so it
# cannot see checkpoint()'s own. The cases below pin the order of guard calls,
# file writes and loads in checkpoint() and restore() with stub owners and files.


class SavingOwner:
    """Stub owner: save is logged in the guard's list and creates the file exclusively."""

    def __init__(self, log, size=10):
        self.log, self.size = log, size

    def save(self, path):
        self.log.append(("save", path.name))
        with path.open("xb") as stream:
            stream.write(b"x" * self.size)
        return dict(path=path.name, bytes=self.size, sha256=io.ex.digest(path), state_sha256="s")


def stub_run(folder, monkeypatch, log, available=200 * io.ex.GIB):
    """fixture() writing into folder, with a logging guard and a stub state fingerprint."""
    monkeypatch.setattr(io.common, "fingerprint", lambda owner: dict(state="stub"))
    core, plan = fixture(available)

    def guard(phase, **kw):
        log.append((phase, kw))

    return core, plan, SimpleNamespace(output=folder, checkpoints=folder), guard


WRITE_ADMISSION = ("before_snapshot:checkpoint_write", dict(forecast_bytes=io.WRITE_RESERVE))


def test_checkpoint_admits_the_write_reserve_before_the_file_exists(tmp_path, monkeypatch):
    log = []
    core, plan, args, guard = stub_run(tmp_path, monkeypatch, log)
    receipt = io.checkpoint(SavingOwner(log), core, args, plan, guard, "canary.pt")
    assert log == [WRITE_ADMISSION, ("save", "canary.pt"), ("saved:canary.pt", {})]
    assert io.ex.read(tmp_path / "CHECKPOINT_canary.pt.json") == receipt
    assert io.ex.read(tmp_path / "STATE_canary.pt.json") == dict(state="stub")


@pytest.mark.parametrize(
    "available,free,error,admissions",
    [
        (56 * io.ex.GIB - 1, 200 * io.ex.GIB, "independent snapshot host", []),
        # FT03's recorded free space admits a read or a hash (above), never a real write.
        (200 * io.ex.GIB, 76828856320, "Forecast disk envelope", [WRITE_ADMISSION]),
    ],
    ids=["host_reserve", "ft03_disk"],
)
def test_checkpoint_creates_no_file_when_admission_fails(
    tmp_path, monkeypatch, available, free, error, admissions
):
    log = []
    core, plan, args, _ = stub_run(tmp_path, monkeypatch, log, available)

    def guard(phase, forecast_bytes=0):
        log.append((phase, dict(forecast_bytes=forecast_bytes)))
        io.ex.require(free - forecast_bytes >= 50 * io.ex.GIB, "Forecast disk envelope")

    with pytest.raises(ValueError, match=error):
        io.checkpoint(SavingOwner(log), core, args, plan, guard, "canary.pt")
    assert log == admissions
    assert list(tmp_path.iterdir()) == []


def test_checkpoint_rejects_an_unlisted_name_before_admission(tmp_path, monkeypatch):
    log = []
    core, plan, args, guard = stub_run(tmp_path, monkeypatch, log)
    with pytest.raises(ValueError, match="Allowlisted checkpoint"):
        io.checkpoint(SavingOwner(log), core, args, plan, guard, "other.pt")
    assert log == []
    assert list(tmp_path.iterdir()) == []


def test_checkpoint_size_bound_is_inclusive_and_precedes_receipts(tmp_path, monkeypatch):
    log = []
    core, plan, args, guard = stub_run(tmp_path, monkeypatch, log)
    plan["checkpoint_max_bytes"] = 10
    plan["checkpoint_names"].append("over.pt")
    io.checkpoint(SavingOwner(log, size=10), core, args, plan, guard, "canary.pt")
    assert log[-1] == ("saved:canary.pt", {})
    log.clear()
    with pytest.raises(ValueError, match="Checkpoint forecast exceeded"):
        io.checkpoint(SavingOwner(log, size=11), core, args, plan, guard, "over.pt")
    # As in V22, the oversized file is kept; no receipt and no saved row follow it.
    assert log == [WRITE_ADMISSION, ("save", "over.pt")]
    assert sorted(p.name for p in tmp_path.iterdir()) == [
        "CHECKPOINT_canary.pt.json",
        "STATE_canary.pt.json",
        "canary.pt",
        "over.pt",
    ]


@pytest.mark.parametrize("operation", list(io.OPERATIONS))
def test_host_snapshot_reserve_boundary_is_inclusive(operation):
    core, plan = fixture(56 * io.ex.GIB)
    events = []
    io.admit(core, plan, lambda *a, **kw: events.append(a), operation=operation)
    assert events == [(f"before_snapshot:{operation}",)]


def stub_reference(tmp_path, content=b"abc"):
    """A tiny checkpoint file, and its CHECKPOINT/STATE receipts in a reference folder."""
    args = SimpleNamespace(output=tmp_path / "output", checkpoints=tmp_path / "checkpoints")
    reference = tmp_path / "reference"
    for folder in (args.output, args.checkpoints, reference):
        folder.mkdir()
    path = args.checkpoints / "canary.pt"
    path.write_bytes(content)
    receipt = dict(bytes=len(content), sha256=io.ex.digest(path), state_sha256="saved-state")
    io.ex.write_new(reference / "CHECKPOINT_canary.pt.json", receipt)
    io.ex.write_new(reference / "STATE_canary.pt.json", dict(state="saved"))
    return args, reference, path


def test_restore_checks_the_receipt_first_and_admits_before_loading(tmp_path, monkeypatch):
    args, reference, path = stub_reference(tmp_path)
    log = []

    def load(*a, **kw):
        log.append("load")
        raise RuntimeError("stop after load")

    def guard(phase, **kw):
        log.append(phase)

    monkeypatch.setattr(torch, "load", load)

    def attempt(available=200 * io.ex.GIB):
        core, plan = fixture(available)
        io.restore(None, None, None, core, args, plan, guard, reference, "canary.pt")

    with pytest.raises(RuntimeError, match="stop after load"):
        attempt()
    assert log == ["before_snapshot:checkpoint_read", "load"]
    log.clear()
    with pytest.raises(ValueError, match="independent snapshot host"):
        attempt(56 * io.ex.GIB - 1)
    assert log == []
    for tampered in (b"abd", b"abcd"):  # same size, then a different size
        path.write_bytes(tampered)
        with pytest.raises(ValueError, match="Checkpoint file receipt"):
            attempt()
        assert log == []


def test_restore_requires_the_saved_state_and_releases_the_cache_last(tmp_path, monkeypatch):
    from latent_workspace.native_owner import NativeFullUpdateOwner

    args, reference, _ = stub_reference(tmp_path)
    restored = SimpleNamespace(state="saved")
    log = []

    def load(path, **kw):
        log.append(("load", path.name, kw))
        return "payload"

    def owner_restore(graph, payload, **kw):
        log.append(("owner", graph, payload, kw))
        return restored

    def after_restore(owner, label, path):
        log.append(("after_restore", owner is restored, label, path.name))

    def guard(phase, **kw):
        log.append((phase, kw))

    monkeypatch.setattr(torch, "load", load)
    monkeypatch.setattr(NativeFullUpdateOwner, "restore", owner_restore)
    monkeypatch.setattr(io.common, "fingerprint", lambda owner: dict(state=owner.state))
    core, plan = fixture()
    positional = ("graph", "config", "contract", core, args, plan, guard, reference, "canary.pt")
    assert io.restore(*positional, after_restore=after_restore) is restored
    owner_kw = dict(
        config="config", expected_run_contract="contract", expected_state_sha256="saved-state"
    )
    assert log == [
        ("before_snapshot:checkpoint_read", dict(forecast_bytes=0)),
        ("load", "canary.pt", dict(map_location="cpu", weights_only=False)),
        ("owner", "graph", "payload", owner_kw),
        ("after_restore", True, "restore", "CACHE_restore.json"),
        ("restore:cache_released", {}),
    ]
    assert io.ex.read(args.output / "RESTORE.json") == dict(
        exact=True,
        checkpoint=io.ex.read(reference / "CHECKPOINT_canary.pt.json"),
        reference=str(reference),
    )
    (args.output / "RESTORE.json").unlink()
    restored.state = "drifted"
    log.clear()
    with pytest.raises(ValueError, match="fresh-process checkpoint state"):
        io.restore(*positional, after_restore=after_restore)
    assert [entry[0] for entry in log] == ["before_snapshot:checkpoint_read", "load", "owner"]
    assert not (args.output / "RESTORE.json").exists()
