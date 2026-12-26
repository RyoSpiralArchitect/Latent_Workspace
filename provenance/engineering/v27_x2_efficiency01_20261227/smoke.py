"""Focused synthetic smoke test. This is not the X2 qualification launcher."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path[:0] = [str(ROOT / p) for p in ("src", "scripts", "tests")]
FILES = (
    "tests/test_native_audit.py",
    "tests/test_v27_x2_efficiency.py",
    "tests/test_v27_x2_host.py",
    "tests/test_v27_x2_ft.py",
)
GIB = 1 << 30


def main():
    from measure_cuda import check

    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    gpu = os.environ["LTWS_TEST_DEVICE"] == "cuda"
    if gpu:
        check()
        free, total = torch.cuda.mem_get_info()
        if free < 31 * GIB:
            raise RuntimeError("Idle CUDA only")
        torch.cuda.set_per_process_memory_fraction(4 * GIB / total)
    else:
        if os.environ["CUDA_VISIBLE_DEVICES"] != "" or torch.cuda.is_initialized():
            raise RuntimeError("Masked CPU only")
        torch.backends.mkldnn.enabled = False

    if Path.cwd() != ROOT:
        raise RuntimeError("Run from the isolated source root")
    code = pytest.main(["-q", "--tb=short", "-p", "no:cacheprovider", *FILES])
    info = dict(
        device="cuda" if gpu else "cpu",
        cuda_initialized=torch.cuda.is_initialized(),
        peak_reserved_bytes=torch.cuda.max_memory_reserved() if gpu else None,
        torch=torch.__version__,
        exit_code=int(code),
    )
    print(json.dumps(info, sort_keys=True))
    if code:
        raise SystemExit(code)
    if gpu:
        check()
        if not 0 < info["peak_reserved_bytes"] <= 4 * GIB:
            raise RuntimeError("Fixture GPU cap")
    elif info["cuda_initialized"]:
        raise RuntimeError("Unexpected CUDA initialization")


if __name__ == "__main__":
    main()
