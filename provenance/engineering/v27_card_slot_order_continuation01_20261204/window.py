"""Operational headroom only. Capture a short window or require a recent passing one."""

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

DISK = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
GIB = 1 << 30


def sample():
    clients = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True
    )
    gpu = (
        subprocess.check_output(
            ["nvidia-smi", "--query-gpu=uuid,memory.free", "--format=csv,noheader,nounits"],
            text=True,
        )
        .strip()
        .split(", ")
    )
    if len(gpu) != 2:
        raise ValueError("one GPU required")
    host = next(
        int(x.split()[1]) * 1024
        for x in Path("/proc/meminfo").read_text().splitlines()
        if x.startswith("MemAvailable:")
    )
    return dict(
        wall=time.time(),
        mono=time.monotonic(),
        disk=shutil.disk_usage(DISK).free,
        gpu_uuid=gpu[0],
        gpu_free_mib=int(gpu[1]),
        host=host,
        clients=clients.split(),
    )


def passing(rows):
    return (
        len(rows) >= 5
        and rows[4]["mono"] - rows[0]["mono"] >= 60
        and all(
            not r["clients"]
            and r["disk"] >= 52 * GIB
            and r["host"] >= 100 * GIB
            and r["gpu_free_mib"] >= 31 * 1024
            for r in rows
        )
        and len({r["gpu_uuid"] for r in rows}) == 1
        and max(r["disk"] for r in rows) - min(r["disk"] for r in rows) <= GIB // 2
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["capture", "admit"])
    p.add_argument("file", type=Path)
    a = p.parse_args()
    if a.mode == "capture":
        rows = []
        with a.file.open("x") as f:
            for i in range(5):
                if i:
                    time.sleep(15)
                rows.append(sample())
            ok = passing(rows)
            json.dump(dict(passed=ok, samples=rows), f, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
    else:
        pre = json.loads(a.file.read_bytes())
        r = sample()
        ok = (
            pre["passed"]
            and 0 <= r["mono"] - pre["samples"][-1]["mono"] <= 60
            and passing([*pre["samples"], r])
        )
        print(json.dumps(dict(passed=ok, just_before=r)), flush=True)
    if not ok:
        raise SystemExit("operational headroom not stable; do not dispatch")
