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
COUNTERS = ("allocated_bytes.current", "active_bytes.current", "num_host_free")
need = ex.require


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
        phase in PHASES
        and type(expansion) is int
        and (expansion > 0 if phase == "after_take" else expansion == 0)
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

    def __call__(self, phase, expansion):
        need(
            self.index < len(PHASES) and PHASES[self.index] == phase,
            "Unexpected ownership boundary",
        )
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
        )
        self.record(entry)
        returned = validate(entry, phase, expansion, self.floor)
        if self.bf16:
            if phase == "after_take":
                self.bank = expansion // 2
                need(
                    after["pinned"]["active_bytes.current"] >= self.bank,
                    "Accumulator must remain live",
                )
            need(returned >= self.bank, "Incomplete pinned-bank return")
        self.index += 1


def filename(output, step, phase):
    return output / f"HOST_RETURN_{step}_{phase}.json"


def step_boundary(device, output, step, floor):
    if device.type == "cpu":
        return None
    need(device.type == "cuda", "Expected native CUDA")

    def record(data):
        ex.write_new(filename(output, step, data["phase"]), data)

    return ReturnIdle(CudaPool(device), floor, record, bf16=True)


def inspect(output, step, update, floor):
    """Reconstruct both releases from independent, ordered ledger entries."""
    transfer = update["transfer"]
    bank = transfer["peak_cpu_accumulator_bytes"]
    need(
        bank > 0
        and transfer["peak_cpu_staging_bytes"] == bank
        and transfer["live_cpu_buffer_bytes"] == 2 * bank,
        "Two native banks",
    )
    entries = [ex.read(filename(output, step, k)) for k in PHASES]
    released = [
        validate(entry, phase, cost, floor)
        for entry, phase, cost in zip(entries, PHASES, (2 * bank, 0), strict=True)
    ]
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
