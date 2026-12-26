"""Read-only finite checks on synthetic gradient slabs; no model or optimizer."""

from __future__ import annotations

import itertools
import json
import statistics
import sys
import time
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(Path(__file__).resolve().parent)]

import torch  # noqa: E402
from measure_cuda import admit_cuda, check  # noqa: E402

from latent_workspace.native_audit import gradients_finite  # noqa: E402
from latent_workspace.optimizer_state import require  # noqa: E402

MIB = 1 << 20


def classic(named):
    return all(p.grad is not None and bool(torch.isfinite(p.grad).all()) for _, p in named)


def batched(named):
    return all(p.grad is not None for _, p in named) and bool(
        torch.stack([torch.isfinite(p.grad).all() for _, p in named]).all()
    )


@torch.no_grad()
def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    admission = admit_cuda()
    methods = dict(classic=classic, batched=batched, bounded=gradients_finite)
    # One real max size, scaled bulk tensors. Same count as the historical shape histogram.
    sizes = [256 * MIB, 8 * MIB] + [8192] * 65 + [MIB // 4] * 64 + [MIB] * 64 + [7 * MIB // 2] * 96
    named = [
        (str(i), SimpleNamespace(grad=torch.ones(n // 2, device="cuda", dtype=torch.bfloat16)))
        for i, n in enumerate(sizes)
    ]
    require(len(named) == 291, "Tensor count")
    for i in (0, 2, len(named) - 1):
        item = named[i][1].grad
        for bad in (float("nan"), float("inf"), -float("inf")):
            item[-1] = bad
            require(not any(method(named) for method in methods.values()), "Missed nonfinite")
        item[-1] = 1

    samples = []
    for order in (list(methods), *itertools.permutations(methods)):
        for mode in order:
            torch.cuda.synchronize()
            live = torch.cuda.memory_allocated()
            torch.cuda.reset_peak_memory_stats()
            start = time.perf_counter()
            valid = methods[mode](named)
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            require(valid, "False rejection")
            samples.append(
                dict(
                    mode=mode,
                    seconds=elapsed,
                    extra_peak_bytes=torch.cuda.max_memory_allocated() - live,
                    peak_reserved=torch.cuda.max_memory_reserved(),
                )
            )
    check()
    require(max(s["peak_reserved"] for s in samples) <= 4 << 30, "GPU cap")
    print(
        json.dumps(
            dict(
                scope="One 256 MiB BF16 slab and 290 small tensors, not a full model",
                torch=torch.__version__,
                admission=admission,
                bytes=sum(sizes),
                count=len(named),
                bad_controls=9,
                warmups=3,
                samples=samples,
                median={
                    mode: {
                        k: statistics.median(s[k] for s in samples[3:] if s["mode"] == mode)
                        for k in ("seconds", "extra_peak_bytes")
                    }
                    for mode in methods
                },
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
