"""X2-FT02: return idle host blocks without touching the active gradient bank.

All release records are resource evidence, not optimizer inputs or state.
Only the pinned CUDA owner uses the pool. CPU and receipt replay do not
query an accelerator or require one to be present.
"""

from __future__ import annotations

import math
import time
from pathlib import Path

from latent_workspace import execution as ex

PHASES = ("after_take", "after_conversion")
DURING = "during_conversion"
GROUP_BYTES = 1 << 30
COUNTERS = ("allocated_bytes.current", "active_bytes.current", "num_host_free")
need = ex.require


def conversion_budget(plan):
    """FT02 is closed. A future source seal must explicitly pin the new policy."""
    if plan["schema"] == "ltws-v27-x2-ft-02":
        need("conversion_group_bytes" not in plan["recovery"], "Unmodified FT02 policy")
        return 0
    target = plan["recovery"].get("conversion_group_bytes")
    need(type(target) is int and target == GROUP_BYTES, "Pin the host conversion budget")
    return target


def host():
    fields = {}
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith(("MemAvailable:", "SwapFree:")):
            key, value, unit = line.split()
            need(unit == "kB" and key not in fields, "Host counter format")
            fields[key] = int(value) * 1024
    return dict(available=fields["MemAvailable:"], swap_free=fields["SwapFree:"])


class CudaPool:
    def __init__(self, device):
        import torch

        self.device = device
        self.cuda = torch.cuda
        self.empty = torch.accelerator.memory.empty_host_cache
        self.stats = torch.cuda.memory.host_memory_stats
        need(callable(self.empty) and callable(self.stats), "Host allocator API")

    def synchronize(self):
        self.cuda.synchronize(self.device)

    def snapshot(self):
        stats = self.stats()
        return dict(
            **host(),
            pinned={k: stats[k] for k in COUNTERS},
            gpu_live=self.cuda.memory_allocated(self.device),
            gpu_reserved=self.cuda.memory_reserved(self.device),
        )


def validate(record, phase, expansion, floor):
    need(
        phase in (*PHASES, DURING)
        and type(expansion) is int
        and (expansion == 0 if phase == "after_conversion" else expansion > 0)
        and type(floor) is int
        and floor >= 0
        and record["phase"] == phase
        and record["expansion_bytes"] == expansion
        and record["host_floor_bytes"] == floor
        and math.isfinite(record["seconds"])
        and record["seconds"] >= 0,
        "Host return boundary",
    )
    a, b = record["before"], record["after"]
    for item in (a, b):
        fields = item["pinned"]
        sizes = [item[k] for k in ("gpu_live", "gpu_reserved", "available", "swap_free")]
        need(
            set(fields) == set(COUNTERS)
            and all(type(x) is int and x >= 0 for x in [*fields.values(), *sizes])
            and fields["active_bytes.current"] <= fields["allocated_bytes.current"]
            and item["gpu_live"] <= item["gpu_reserved"],
            "Allocator snapshot",
        )
        need(item["available"] >= floor, "Host floor across release")
    before, after = a["pinned"], b["pinned"]
    need(
        a["gpu_live"] == b["gpu_live"]
        and before["allocated_bytes.current"] >= after["allocated_bytes.current"]
        and before["active_bytes.current"] >= after["active_bytes.current"]
        and after["num_host_free"] >= before["num_host_free"],
        "Idle host release only",
    )
    need(b["available"] >= floor + expansion, "Reserve host floor plus FP32 gradients")
    return before["allocated_bytes.current"] - after["allocated_bytes.current"]


class ReturnIdle:
    def __init__(self, pool, floor, record, *, bf16=False):
        self.pool, self.floor, self.record = pool, floor, record
        self.bf16 = bf16
        self.bank = 0
        self.index = 0

    def _drain(self, phase, expansion, **metadata):
        start = time.monotonic()
        self.pool.synchronize()
        before = self.pool.snapshot()
        self.pool.empty()
        after = self.pool.snapshot()
        entry = dict(
            phase=phase,
            expansion_bytes=expansion,
            host_floor_bytes=self.floor,
            before=before,
            after=after,
            seconds=time.monotonic() - start,
            **metadata,
        )
        self.record(entry)
        return entry, validate(entry, phase, expansion, self.floor)

    def __call__(self, phase, expansion):
        need(
            self.index < len(PHASES) and PHASES[self.index] == phase,
            "Unexpected ownership boundary",
        )
        entry, returned = self._drain(phase, expansion)
        if self.bf16:
            if phase == "after_take":
                self.bank = expansion // 2
                need(
                    entry["after"]["pinned"]["active_bytes.current"] >= self.bank,
                    "Accumulator must remain live",
                )
            need(returned >= self.bank, "Incomplete pinned-bank return")
        self.index += 1
        return entry


def _group(entry, previous, index, remaining, target, floor):
    """Account for each converted tensor once. Never use rounding slack twice."""
    parts = entry["bf16_bytes"]
    need(
        type(target) is int
        and target > 0
        and entry["target_bytes"] == target
        and entry["group_index"] == index
        and isinstance(parts, list)
        and parts
        and all(type(n) is int and n > 0 and n % 2 == 0 for n in parts),
        "BF16 conversion group",
    )
    converted = sum(parts)
    remaining -= converted
    need(
        remaining >= 0
        and converted - parts[-1] < target
        and (remaining == 0 or converted >= target),
        "Incomplete or late conversion group",
    )
    phase = DURING if remaining else "after_conversion"
    returned = validate(entry, phase, 2 * remaining, floor)
    a, b = entry["before"]["pinned"], entry["after"]["pinned"]
    prev = previous["after"]["pinned"]
    # No new pinned allocation or intervention between adjacent releases.
    need(
        prev["allocated_bytes.current"] == a["allocated_bytes.current"]
        and prev["num_host_free"] == a["num_host_free"]
        and prev["active_bytes.current"] >= a["active_bytes.current"]
        and prev["active_bytes.current"] - b["active_bytes.current"] >= converted
        and b["active_bytes.current"] >= remaining
        and returned >= converted,
        "Incomplete pinned group return or live-bank drift",
    )
    return remaining, returned


class GroupedReturn(ReturnIdle):
    """Two external ownership boundaries; drain idle blocks during expansion."""

    def __init__(self, pool, floor, record, *, group_bytes):
        super().__init__(pool, floor, record, bf16=True)
        need(type(group_bytes) is int and group_bytes > 0, "Positive conversion budget")
        self.target = group_bytes
        self.parts = []
        self.pending = self.remaining = self.groups = 0

    def __call__(self, phase, expansion):
        if phase == "after_take":
            self.previous = super().__call__(phase, expansion)
            self.remaining = self.bank
            return
        need(
            self.index == 1
            and phase == "after_conversion"
            and expansion == 0
            and self.remaining == self.pending > 0,
            "Incomplete BF16 consumption",
        )
        self._flush(phase)
        self.index += 1

    def converted(self, size):
        need(
            self.index == 1
            and type(size) is int
            and size > 0
            and size % 2 == 0
            and self.pending + size <= self.remaining,
            "Unexpected BF16 conversion",
        )
        self.parts.append(size)
        self.pending += size
        if self.target <= self.pending < self.remaining:
            self._flush(DURING)

    def _flush(self, phase):
        entry, _ = self._drain(
            phase,
            2 * (self.remaining - self.pending),
            group_index=self.groups,
            target_bytes=self.target,
            bf16_bytes=self.parts,
        )
        self.remaining, _ = _group(
            entry, self.previous, self.groups, self.remaining, self.target, self.floor
        )
        self.previous = entry
        self.groups += 1
        self.parts = []
        self.pending = 0


def filename(output, step, phase):
    return output / f"HOST_RETURN_{step}_{phase}.json"


def step_boundary(device, output, step, floor, *, group_bytes=0):
    if device.type == "cpu":
        return None
    need(device.type == "cuda", "Expected native CUDA")

    def record(data):
        phase = data["phase"]
        if phase == DURING:
            phase += f"_{data['group_index']:04d}"
        ex.write_new(filename(output, step, phase), data)

    if group_bytes:
        return GroupedReturn(CudaPool(device), floor, record, group_bytes=group_bytes)
    return ReturnIdle(CudaPool(device), floor, record, bf16=True)


def inspect(output, step, update, floor, *, group_bytes=0):
    """Reconstruct both releases from independent, ordered ledger entries."""
    transfer = update["transfer"]
    bank = transfer["peak_cpu_accumulator_bytes"]
    need(
        bank > 0
        and transfer["peak_cpu_staging_bytes"] == bank
        and transfer["live_cpu_buffer_bytes"] == 2 * bank,
        "Two native banks",
    )
    first, last = [ex.read(filename(output, step, k)) for k in PHASES]
    released = [validate(first, PHASES[0], 2 * bank, floor), 0]
    entries = [first]
    middle = sorted(output.glob(f"HOST_RETURN_{step}_{DURING}_*.json"))
    if group_bytes:
        remaining = bank
        count = 0
        for i, path in enumerate(middle):
            need(path == filename(output, step, f"{DURING}_{i:04d}"), "Missing conversion group")
        for i, entry in enumerate([*(ex.read(path) for path in middle), last]):
            need(entry["phase"] == (DURING if i < len(middle) else PHASES[1]), "Group phase")
            remaining, physical = _group(entry, entries[-1], i, remaining, group_bytes, floor)
            count += len(entry["bf16_bytes"])
            released[1] += physical
            entries.append(entry)
        need(remaining == 0 and count == transfer["consumed_parameter_count"], "Consumption ledger")
    else:
        need(not middle and "group_index" not in last, "Unexpected conversion group")
        released[1] = validate(last, PHASES[1], 0, floor)
        entries.append(last)
    # A physical BF16 bank must survive the staging release. Counters can
    # include other idle blocks; do not equate a logical byte with an OS byte.
    need(
        entries[0]["after"]["pinned"]["active_bytes.current"] >= bank,
        "Accumulator not accounted for",
    )
    need(all(r >= bank for r in released), "Incomplete pinned-bank return")
    return dict(
        step=step,
        bank_bytes=bank,
        released=released,
        min_available=min(e[k]["available"] for e in entries for k in ("before", "after")),
        seconds=sum(e["seconds"] for e in entries),
    )


def reference(root, pins):
    """Compare full old step including every pre-update row; no numerical exclusions."""
    need(set(pins) == {"INITIAL.json", "EXECUTION.json", "step1.json"}, "Reference files")
    for name, digest in pins.items():
        need(ex.digest(root / name) == digest, f"Inline step must reproduce FT01: {name}")
