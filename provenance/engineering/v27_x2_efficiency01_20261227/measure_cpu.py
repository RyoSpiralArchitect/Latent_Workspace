"""Small CPU-only paired cost probe. No checkpoint, tokenizer or training."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
if os.environ.get("CUDA_VISIBLE_DEVICES") != "":
    raise RuntimeError("Mask CUDA before importing torch")
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

import run_native_7b_canary as ref  # noqa: E402
import torch  # noqa: E402

from latent_workspace import native_audit as new  # noqa: E402
from latent_workspace import optimizer_state as old  # noqa: E402


def measure(baseline, candidate):
    pair = {"reference": baseline, "candidate": candidate}
    warm = baseline()
    if candidate() != warm:
        raise ValueError("Warm audit mismatch")
    clocks = {k: [] for k in pair}
    for i in range(6):
        for name in list(pair) if i % 2 == 0 else list(reversed(pair)):
            start = time.perf_counter()
            seen = pair[name]()
            clocks[name].append(time.perf_counter() - start)
            if seen != warm:
                raise ValueError("Audit mismatch")
    trace = {}
    for name in pair:
        tracemalloc.start()
        try:
            seen = pair[name]()
            trace[name] = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        if seen != warm:
            raise ValueError("Memory probe mismatch")
    median = {k: statistics.median(v) for k, v in clocks.items()}
    return dict(
        seconds=clocks,
        median_seconds=median,
        ratio=median["reference"] / median["candidate"],
        python_traced_peak_bytes=trace,
        exact=old.tree_hash(warm),
    )


def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.manual_seed(27)
    sizes = [32, 28, 8, 2, 28, 8, 2, 28, 32]
    bank = {
        f"p{i}": torch.arange(n << 19, dtype=torch.int32).remainder_(1009).bfloat16()
        for i, n in enumerate(sizes)
    }
    masters = {k: v.float().requires_grad_() for k, v in bank.items()}
    dummy = SimpleNamespace(
        model=SimpleNamespace(state_dict=lambda: bank, named_buffers=lambda **_: []),
        masters=masters,
        optimizer=SimpleNamespace(state_dict=lambda: {}),
        execution={},
        history=[],
        completed_steps=0,
        tokens_seen=0,
    )
    results = dict(
        spill=measure(lambda: old.tree_hash(bank), lambda: new.tree_hash(bank)),
        finite=measure(lambda: old.finite_tree(masters), lambda: new.finite_tree(masters)),
        per_master=measure(
            lambda: {k: old.tree_hash(v) for k, v in masters.items()},
            lambda: new.master_hashes(masters),
        ),
        fingerprint=measure(lambda: ref.fingerprint(dummy), lambda: new.fingerprint(dummy)),
    )
    if torch.cuda.is_initialized():
        raise RuntimeError("Unexpected CUDA initialization")
    files = [Path(__file__), Path(old.__file__), Path(new.__file__), Path(ref.__file__)]
    print(
        json.dumps(
            dict(
                scope="paired CPU synthetic reads only; no training or 7B timing",
                python=platform.python_version(),
                torch=torch.__version__,
                system=platform.system(),
                machine=platform.machine(),
                threads=torch.get_num_threads(),
                native_mib=sizes,
                inputs={
                    str(f.resolve().relative_to(ROOT)): hashlib.sha256(f.read_bytes()).hexdigest()
                    for f in files
                },
                results=results,
            ),
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
