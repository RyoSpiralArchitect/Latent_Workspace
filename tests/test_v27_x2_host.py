"""FT02: pinned staging ownership and unchanged numerical receipts."""

import copy
import hashlib
from types import SimpleNamespace

import pytest
import test_distillation_owner as base
import torch
import v27_x2_host as host
import v27_x2_training as ft

from latent_workspace import execution as ex
from latent_workspace.optimizer_state import restore_rng, rng_state, tree_hash


class Pool:
    def __init__(self, available=500):
        self.calls = []
        self.available = available
        self.owned = 120
        self.freed = 0

    def synchronize(self):
        self.calls.append("sync")

    def snapshot(self):
        self.calls.append("read")
        return dict(
            available=self.available,
            swap_free=0,
            gpu_live=5,
            gpu_reserved=6,
            pinned={
                "allocated_bytes.current": self.owned,
                "active_bytes.current": 0,
                "num_host_free": self.freed,
            },
        )

    def empty(self):
        self.calls.append("release")
        self.owned -= 60
        self.freed += 1


def test_both_release_events_guard_before_expansion():
    rows = []
    floor = 400
    pool = Pool()
    callback = host.ReturnIdle(pool, floor, rows.append)
    callback("after_take", 100)
    callback("after_conversion", 0)
    assert len(rows) == 2 and callback.index == 2
    assert pool.calls == ["sync", "read", "release", "read"] * 2
    assert [
        host.validate(x, q, n, floor) for x, q, n in zip(rows, host.PHASES, [100, 0], strict=True)
    ] == [60, 60]
    with pytest.raises(ValueError, match="ownership boundary"):
        callback("after_conversion", 0)


@pytest.mark.parametrize("available", [399, 400, 499])
def test_host_floor_and_full_expansion_are_reserved(available):
    rows = []
    cb = host.ReturnIdle(Pool(available), 400, rows.append)
    with pytest.raises(ValueError, match="Host floor|Reserve host"):
        cb("after_take", 100)
    assert len(rows) == 1 and cb.index == 0


@pytest.mark.parametrize(
    "damage",
    ["allocated", "active", "release", "device", "floor", "time", "expansion", "label", "missing"],
)
def test_replay_refuses_malformed_or_nonidle_returns(damage):
    rows = []
    host.ReturnIdle(Pool(), 400, rows.append)("after_take", 100)
    entry = copy.deepcopy(rows[0])
    b = entry["after"]
    if damage == "allocated":
        b["pinned"]["allocated_bytes.current"] = 130
    if damage == "active":
        b["pinned"]["active_bytes.current"] = 1
    if damage == "release":
        b["pinned"]["num_host_free"] = -1
    if damage == "device":
        b["gpu_live"] = 4
    if damage == "floor":
        b["available"] = 499
    if damage == "time":
        entry["seconds"] = float("nan")
    if damage == "expansion":
        entry["expansion_bytes"] = 0
    if damage == "label":
        entry["phase"] = "after_conversion"
    if damage == "missing":
        del b["pinned"]["active_bytes.current"]
    with pytest.raises(ValueError):
        host.validate(entry, "after_take", 100, 400)


def test_cpu_no_cuda_probe(monkeypatch, tmp_path):
    monkeypatch.setattr(host, "CudaPool", lambda *_: pytest.fail("CPU touched accelerator"))
    assert host.step_boundary(torch.device("cpu"), tmp_path, 1, 24 * ex.GIB) is None
    with pytest.raises(ValueError):
        host.step_boundary(SimpleNamespace(type="mps"), tmp_path, 1, 24 * ex.GIB)
    assert not list(tmp_path.iterdir())


def collect(owner):
    owner.begin_window(base.declared(base.WINDOW))
    return [
        (owner.accumulate(k, base.tt.batch(base.ROWS[k], base.device())), ft.accumulated(owner))
        for k in base.WINDOW
    ]


def test_real_window_changes_no_update_or_rng(tmp_path):
    # Same test on both devices. CUDA must actually spill, synchronize and
    # release both physical banks. Keep an unrelated live allocation intact.
    device = torch.device(base.device())
    cuda = device.type == "cuda"
    extra = torch.arange(32, pin_memory=True) if cuda else None
    control = base.setup(tmp_path, dtype=torch.bfloat16).owner
    initial = rng_state()
    expected = collect(control)
    step = control.step()
    saved = tree_hash(control.payload())
    changed = base.setup(tmp_path, dtype=torch.bfloat16).owner
    restore_rng(initial)
    observed = collect(changed)
    assert expected == observed
    cb = host.step_boundary(device, tmp_path, 1, 0)
    result = changed.step(host_boundary=cb)
    assert result == step
    assert tree_hash(changed.payload()) == saved
    if cuda:
        assert cb is not None and cb.index == 2
        checks = host.inspect(tmp_path, 1, result, 0)
        assert min(checks["released"]) >= checks["bank_bytes"] > 0
        assert extra.is_pinned() and torch.equal(extra, torch.arange(32))
    else:
        assert cb is None


@pytest.mark.parametrize("fail_at", host.PHASES)
def test_failed_return_poison_before_update(tmp_path, fail_at):
    owner = base.setup(tmp_path, dtype=torch.bfloat16).owner
    collect(owner)
    before = tree_hash(owner.masters)

    def reject(k, n):
        if k == fail_at:
            raise RuntimeError(k)

    with pytest.raises(RuntimeError, match=fail_at):
        owner.step(host_boundary=reject)
    assert owner.failed and owner.completed_steps == 0 and not owner.optimizer.state
    assert all(p.grad is None for p in owner.masters.values())
    assert tree_hash(owner.masters) == before
    with pytest.raises(ValueError, match="fresh restore"):
        owner.step()


def test_incomplete_owner_never_releases(tmp_path):
    owner = base.setup(tmp_path, dtype=torch.bfloat16).owner
    for partial in (False, True):
        if partial:
            owner.begin_window(base.declared(base.WINDOW))
            k = base.WINDOW[0]
            owner.accumulate(k, base.tt.batch(base.ROWS[k], base.device()))
        with pytest.raises(ValueError, match="Incomplete window"):
            owner.step(host_boundary=lambda *_: pytest.fail("Released an active window"))


def test_reference_is_all_bytes(tmp_path):
    pins = {}
    for key in ("INITIAL.json", "EXECUTION.json", "step1.json"):
        ex.write_new(tmp_path / key, dict(value=3))
        pins[key] = hashlib.sha256((tmp_path / key).read_bytes()).hexdigest()
    host.reference(tmp_path, pins)
    with pytest.raises(ValueError, match="Reference files"):
        host.reference(tmp_path, dict())
    with pytest.raises(ValueError, match="Inline step"):
        host.reference(tmp_path, pins | {"step1.json": "0" * 64})
