"""Progressive pinned-pool accounting, failure before clipping and exact replay."""

from types import SimpleNamespace

import pytest
import test_distillation_owner as base
import test_v27_x2_host as legacy
import torch
import v27_x2_host as host

from latent_workspace import execution as ex
from latent_workspace.optimizer_state import restore_rng, rng_state, tree_hash

SIZES = [10, 8, 4, 16, 6]
BUDGET = 16


class Pool:
    """A reusable idle pool with unrelated live pinned memory and size rounding."""

    def __init__(self):
        self.live = 12
        self.pinned = 12
        self.free = 0
        for size in SIZES:
            self.live += self.rounded(size)
            self.pinned += 2 * self.rounded(size)

    def rounded(self, n):
        return 1 << (n - 1).bit_length()

    def synchronize(self):
        pass

    def snapshot(self):
        return dict(
            available=2000,
            swap_free=0,
            gpu_live=11,
            gpu_reserved=12,
            pinned={
                "allocated_bytes.current": self.pinned,
                "active_bytes.current": self.live,
                "num_host_free": self.free,
            },
        )

    def empty(self):
        self.pinned = self.live
        self.free += 1


def run(root, monkeypatch):
    pool = Pool()
    monkeypatch.setattr(host, "CudaPool", lambda _: pool)
    cb = host.step_boundary(SimpleNamespace(type="cuda"), root, 1, 400, group_bytes=BUDGET)
    bank = sum(SIZES)
    cb("after_take", 2 * bank)
    for size in SIZES:
        pool.live -= pool.rounded(size)
        cb.converted(size)
    cb("after_conversion", 0)
    assert cb.index == 2 and pool.pinned == pool.live == 12
    update = dict(
        transfer=dict(
            peak_cpu_accumulator_bytes=bank,
            peak_cpu_staging_bytes=bank,
            live_cpu_buffer_bytes=2 * bank,
            consumed_parameter_count=len(SIZES),
        )
    )
    return update


def test_pinned_groups_and_target(tmp_path, monkeypatch):
    update = run(tmp_path, monkeypatch)
    stats = host.inspect(tmp_path, 1, update, 400, group_bytes=BUDGET)
    assert stats["released"] == [52, 52] and stats["min_available"] == 2000
    middle = sorted(tmp_path.glob("*_during_conversion_*"))
    assert [ex.read(x)["bf16_bytes"] for x in middle] == [[10, 8], [4, 16]]
    assert [ex.read(x)["expansion_bytes"] for x in middle] == [52, 12]
    with pytest.raises(ValueError, match="Unexpected conversion"):
        host.inspect(tmp_path, 1, update, 400)


@pytest.mark.parametrize(
    "damage",
    [
        "missing",
        "shift",
        "gpu",
        "short",
        "active",
        "extra",
        "budget",
        "count",
        "late",
        "reserve",
        "remaining",
    ],
)
def test_require_all_intermediate_evidence(tmp_path, monkeypatch, damage):
    update = run(tmp_path, monkeypatch)
    first, second = sorted(tmp_path.glob("*_during_conversion_*"))
    read = ex.read

    def inject(path):
        entry = read(path)
        if path == first:
            after = entry["after"]
            if damage == "shift":
                entry["group_index"] = 1
            if damage == "gpu":
                after["gpu_live"] = 10
            if damage == "short":
                after["pinned"]["allocated_bytes.current"] += 8
            if damage == "active":
                after["pinned"]["active_bytes.current"] += 8
            if damage == "late":
                entry["bf16_bytes"] = [16, 2]
            if damage == "reserve":
                after["available"] = 451
            if damage == "remaining":
                after["pinned"]["active_bytes.current"] = 25
        return entry

    if damage == "missing":
        monkeypatch.setattr(type(tmp_path), "glob", lambda *_: iter([second]))
    if damage == "extra":
        ex.write_new(tmp_path / "HOST_RETURN_1_during_conversion_0002.json", read(first))
    if damage == "count":
        update["transfer"]["consumed_parameter_count"] -= 1
    monkeypatch.setattr(ex, "read", inject)
    with pytest.raises(ValueError):
        host.inspect(tmp_path, 1, update, 400, group_bytes=1 if damage == "budget" else BUDGET)


def test_plan_policy_is_explicit():
    plan = dict(schema="ltws-v27-x2-ft-02", recovery={})
    assert host.conversion_budget(plan) == 0
    plan["recovery"]["conversion_group_bytes"] = ex.GIB
    with pytest.raises(ValueError):
        host.conversion_budget(plan)
    plan["schema"] = "future"
    assert host.conversion_budget(plan) == ex.GIB
    plan["recovery"].clear()
    with pytest.raises(ValueError):
        host.conversion_budget(plan)


def test_failed_group_never_calls_optimizer(tmp_path):
    owner = base.setup(tmp_path, dtype=torch.bfloat16).owner
    legacy.collect(owner)
    before = tree_hash(owner.masters)

    class Reject:
        def __call__(self, phase, expansion):
            assert phase == "after_take" and expansion > 0

        def converted(self, size):
            assert 0 < size and any(p.grad is not None for p in owner.masters.values())
            raise RuntimeError("stop conversion")

    with pytest.raises(RuntimeError, match="stop conversion"):
        owner.step(host_boundary=Reject())
    assert owner.failed and not owner.optimizer.state and owner.completed_steps == 0
    assert tree_hash(owner.masters) == before
    assert all(m.grad is None for m in owner.masters.values())


def test_two_updates_identical_with_grouped_returns(tmp_path):
    device = torch.device(base.device())
    cuda = device.type == "cuda"
    extra = torch.arange(32, pin_memory=True) if cuda else None
    classic = base.setup(tmp_path, dtype=torch.bfloat16).owner
    initial = rng_state()
    expected = []
    for _ in range(2):
        receipts = legacy.collect(classic)
        expected.append((receipts, classic.step(), tree_hash(classic.payload())))
    changed = base.setup(tmp_path, dtype=torch.bfloat16).owner
    restore_rng(initial)
    for i, (receipts, step, digest) in enumerate(expected, 1):
        assert legacy.collect(changed) == receipts
        target = max(1, step["transfer"]["peak_cpu_accumulator_bytes"] // 4)
        hook = host.step_boundary(device, tmp_path, i, 0, group_bytes=target)
        assert changed.step(host_boundary=hook) == step
        assert tree_hash(changed.payload()) == digest
        if cuda:
            assert hook.groups > 1 and hook.index == 2
            stats = host.inspect(tmp_path, i, step, 0, group_bytes=target)
            assert min(stats["released"]) >= stats["bank_bytes"]
            assert extra.is_pinned() and torch.equal(extra, torch.arange(32))
        else:
            assert hook is None and not list(tmp_path.glob("HOST_RETURN_*.json"))


@pytest.mark.parametrize("arm", ["I", "W"])
def test_x2_grouped_checks_resume_and_science(monkeypatch, tmp_path, arm):
    """Reuse the complete X2 fixture; force multiple releases in a tiny bank."""
    import test_v27_x2_ft as original

    ft = original.ft
    update = ft.update
    observed = []
    floor = 24 * ex.GIB
    group = 256 << 10

    def instrumented(owner, ctx, guard, output, step, *, checking):
        record = update(
            owner, ctx, guard, output, step, checking=checking, host_floor=floor, group_bytes=group
        )
        if base.device() == "cuda":
            assert list(output.glob(f"HOST_RETURN_{step}_during_conversion_*.json"))
            replay = host.inspect(output, step, record["update"], floor, group_bytes=group)
            assert replay["min_available"] >= floor
        else:
            assert not list(output.glob("HOST_RETURN_*.json"))
        observed.append((step, checking))
        return record

    monkeypatch.setattr(ft, "update", instrumented)
    plan = ex.read(ft.old.ROOT / original.audit.PLAN)
    original.test_exact_meter_file_resume_and_fresh_start(plan, monkeypatch, tmp_path, arm)
    assert observed == [(1, True), (2, True), (2, True), (1, False), (2, False)]
