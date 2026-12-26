"""Bounded CUDA transport fixture. No pretrained model or optimizer update."""

from __future__ import annotations

import json
import os
import shutil
import statistics
import subprocess
import sys
import time
from itertools import permutations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import torch  # noqa: E402
import v27_x2_host as host  # noqa: E402

from latent_workspace.native_audit import AuditedCPUWindow  # noqa: E402
from latent_workspace.native_owner import convert_gradients  # noqa: E402
from latent_workspace.offload import CompleteCPUWindow  # noqa: E402
from latent_workspace.optimizer_state import require, tree_hash  # noqa: E402

MIB = 1 << 20
GIB = 1 << 30
SIZES = [32, 28, 8, 2, 28, 8, 2, 28, 32]
FLOOR = 24 * GIB
TARGET = 16 * MIB


def check():
    require(shutil.disk_usage(ROOT).free >= 50 * GIB, "Disk floor")
    require(host.host()["available"] >= FLOOR + 4 * GIB, "Fixture host budget")
    listing = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True
    ).splitlines()
    require(all(int(pid) == os.getpid() for pid in listing), "Foreign CUDA process")


def admit_cuda():
    """Check the GPU lease before creating this process's CUDA context."""
    require(not torch.cuda.is_initialized(), "Unexpected CUDA context")
    check()
    rows = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], text=True
    ).splitlines()
    require(len(rows) == 1 and int(rows[0]) * MIB >= 31 * GIB, "Idle CUDA only")
    free, total = torch.cuda.mem_get_info()
    check()
    require(free >= 4 * GIB + 3 * GIB // 4, "Fixture cap and device floor")
    torch.cuda.set_per_process_memory_fraction(4 * GIB / total)
    return dict(before_free_mib=int(rows[0]), context_free_bytes=free)


@torch.no_grad()
def sample(named, masters, mode):
    check()
    torch.cuda.synchronize()
    torch.accelerator.memory.empty_host_cache()
    baseline = torch.cuda.memory.host_memory_stats()["allocated_bytes.current"]
    started = time.monotonic()
    kind = AuditedCPUWindow if mode == "bounded" else CompleteCPUWindow
    window = kind(named, require_cuda=True, merge_device="cpu")
    for row in range(3):
        for j, (_, param) in enumerate(named):
            param.grad = torch.full_like(param, ((-1) ** row) * (j + 1) / (row + 1))
        window.spill()
    torch.cuda.synchronize()
    consumed = time.monotonic()
    bank, transfer = window.take(3)
    taken = time.monotonic()
    events = []
    pool = host.CudaPool(torch.device("cuda:0"))
    if mode in ("grouped", "bounded"):
        callback = host.GroupedReturn(pool, FLOOR, events.append, group_bytes=TARGET)
    else:
        callback = host.ReturnIdle(pool, FLOOR, events.append, bf16=True)
    convert_gradients(masters, bank, host_boundary=callback)
    finished = time.monotonic()
    require(not bank and callback.index == 2, "Both release boundaries")
    require(events[-1]["after"]["pinned"]["allocated_bytes.current"] == baseline, "Idle pool drift")
    logical = transfer["peak_cpu_accumulator_bytes"]
    require(logical == sum(SIZES) * MIB == transfer["peak_cpu_staging_bytes"], "Two banks")
    # No pinned allocation between drains. Right before each release the
    # current group has all its FP32 gradients and its BF16 cache still owned.
    band = [
        e["before"]["pinned"]["allocated_bytes.current"]
        - baseline
        + 2 * logical
        - e["expansion_bytes"]
        for e in events
    ]
    encoded = tree_hash({n: v.grad for n, v in masters.items()})
    for p in masters.values():
        p.grad = None
    return dict(
        mode=mode,
        grad_sha256=encoded,
        transfer=transfer,
        unrelated_pinned=baseline,
        pinned_allocated_plus_logical_fp32=max(band),
        spill_seconds=consumed - started,
        take_seconds=taken - consumed,
        convert_return_seconds=finished - taken,
        take_convert_return_seconds=finished - consumed,
        total_seconds=finished - started,
        events=events,
    )


def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    admission = admit_cuda()
    sentinel = torch.arange(8, pin_memory=True)
    native = [
        (f"p{i}", torch.nn.Parameter(torch.empty(n << 19, dtype=torch.bfloat16, device="cuda")))
        for i, n in enumerate(SIZES)
    ]
    masters = {
        name: torch.nn.Parameter(torch.zeros_like(p, device="cpu", dtype=torch.float32))
        for name, p in native
    }
    modes = ("classic", "grouped", "bounded")
    samples = [sample(native, masters, m) for order in (modes, *permutations(modes)) for m in order]
    require(torch.equal(sentinel, torch.arange(8)), "Unrelated allocation changed")
    require(
        len({s["grad_sha256"] for s in samples}) == 1
        and all(s["transfer"] == samples[0]["transfer"] for s in samples),
        "Transfer or gradient drift",
    )
    check()
    print(
        json.dumps(
            dict(
                scope=(
                    "Synthetic CUDA transport, no model update; excludes masters, "
                    "process RSS and optimizer scratch"
                ),
                torch=torch.__version__,
                admission=admission,
                device=torch.cuda.get_device_name(),
                native_mib=SIZES,
                cap_bytes=4 * GIB,
                peak_gpu_reserved=torch.cuda.max_memory_reserved(),
                target_bytes=TARGET,
                samples=samples,
                warmups=len(modes),
                sentinel_unchanged=True,
                median={
                    m: {
                        k: statistics.median(s[k] for s in samples[len(modes) :] if s["mode"] == m)
                        for k in (
                            "pinned_allocated_plus_logical_fp32",
                            "spill_seconds",
                            "take_seconds",
                            "convert_return_seconds",
                            "take_convert_return_seconds",
                            "total_seconds",
                        )
                    }
                    for m in modes
                },
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
