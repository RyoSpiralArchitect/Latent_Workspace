"""Sample a possible FT03 stage without opening a lease or importing torch."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_furnace as audit  # noqa: E402

GIB = 2**30
STAGES = ("qualify", "checks", "training")


def bounds(stage, host, disk, free, clients):
    audit.need(stage in STAGES, "Known phase")
    disk_limit = (119 if stage == "training" else 123.75) * GIB
    return dict(
        disk_bytes_short=max(0, int(disk_limit) - disk),
        host_bytes_short=max(0, 100 * GIB - host),
        gpu_mib_short=max(0, 31 * 1024 - free),
        busy=len(clients),
    )


def sample(stage):
    src, out, op = audit.SOURCE, audit.OUT, audit.OP
    audit.need(stage in STAGES and Path.cwd() == src, "Expected tree and stage")
    for p in (src, out, op):
        audit.need(p.resolve(strict=True) == p, "No redirected roots")
    seal = out / "SEAL.json"
    audit.need(
        audit.sha(seal) == audit.sha(op / "MAC_SEAL.json") == audit.SEAL
        and audit.sha(src / "configs/v27/X2_FT_03.json") == audit.PLAN,
        "Expected FT03 source and plan",
    )
    audit.need("CUDA_VISIBLE_DEVICES" not in os.environ, "No inherited GPU mapping")
    git = ["git", "--no-optional-locks"]
    audit.need(
        subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == audit.COMMIT
        and not subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=all"]),
        "Execution tree must remain clean",
    )
    for s in STAGES[: STAGES.index(stage)]:
        audit.need(audit.read(op / f"OP_{s}.end")["status"] == "COMPLETE", "Prior operator phase")
    for s in STAGES[STAGES.index(stage) :]:
        for suffix in ("start", "end"):
            audit.need(not os.path.lexists(op / f"OP_{s}.{suffix}"), "Phase already claimed")
    if stage == "qualify":
        audit.need(set(out.iterdir()) == {seal}, "Fresh qualification only")
    if stage == "checks":
        audit.need(set(out.iterdir()) == {seal, out / "qualification"}, "Fresh checks only")
    if stage == "training":
        audit.need(
            audit.read(out / "checks/FINISHED.json")["status"] == audit.PASS["checks"]
            and not any((out / "checkpoints").iterdir())
            and not os.path.lexists(out / "training")
            and not os.path.lexists(out / "raw/FINISHED.json"),
            "Independent positive replay, ledger and retirement required before training",
        )
    host = next(
        int(s.split()[1]) * 1024
        for s in Path("/proc/meminfo").read_text().splitlines()
        if s.startswith("MemAvailable:")
    )
    free = shutil.disk_usage(out).free

    def smi(flag):
        return subprocess.check_output(
            ["nvidia-smi", flag, "--format=csv,noheader,nounits"], text=True, timeout=15
        ).splitlines()

    clients = smi("--query-compute-apps=pid")
    (gpu,) = smi("--query-gpu=memory.free")
    short = bounds(stage, host, free, int(gpu), clients)
    return dict(
        sample_unix=time.time(),
        phase=stage,
        host_available_bytes=host,
        disk_free_bytes=free,
        gpu_free_mib=int(gpu),
        short=short,
        resources_ok=not any(short.values()),
        execution_commit=audit.COMMIT,
        lease=False,
        dispatched=False,
    )


if __name__ == "__main__":
    print(json.dumps(sample(sys.argv[1]), sort_keys=True))
