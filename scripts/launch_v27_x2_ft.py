#!/usr/bin/env python3
"""One-shot supervised launcher, invoked from an exclusive tmux on the operator.

This wrapper contains no model code. It admits only the fixed real source and
installation and never cleans, retries, or recovers. Qualify and check before
a separate, explicit training command. Each child rechecks the Mac seal.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v27-x2-ft01-20261226"
)
OUT = Path("/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft01-20261226")
OP = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft01-20261226-operator"
)
SEAL = OUT / "SEAL.json"
PYTHON = (
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/"
    "aether-cuda-pretrain-20260822/.venv/bin/python"
)
ENTRY = "scripts/run_v27_x2_ft.py"
PREFIX = [
    PYTHON,
    "-I",
    "-B",
    str(ROOT / "scripts/run_source_sealed.py"),
    "--seal",
    str(SEAL),
    "--entry",
    ENTRY,
]
ENV = dict(
    HF_HUB_CACHE="/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-workspace-ft-v12-calibrated-route/runs/v12/calibrated_route/model_cache",
    V27_TOKENIZER="/home/ryospiralarchitect/spiralreality/SpiralReality/models/mistralai/Mistral-7B-Instruct-v0.3/tokenizer.json",
    HF_HUB_OFFLINE="1",
    HF_DATASETS_OFFLINE="1",
    TRANSFORMERS_OFFLINE="1",
    HF_HUB_DISABLE_TELEMETRY="1",
    TOKENIZERS_PARALLELISM="false",
    CUBLAS_WORKSPACE_CONFIG=":4096:8",
    LTWS_CPU_SDPA_BACKEND="math",
    OMP_NUM_THREADS="2",
    MKL_NUM_THREADS="2",
)


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def write(path, obj):
    with path.open("x") as f:
        json.dump(obj, f, sort_keys=True, indent=2, allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def inspect(stage):
    def lines(*args):
        return subprocess.check_output(args, text=True, timeout=20).splitlines()

    clients = lines("nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits")
    gpu = lines("nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits")
    host = next(
        int(v.split()[1]) * 1024
        for v in Path("/proc/meminfo").read_text().splitlines()
        if v.startswith("MemAvailable:")
    )
    disk = shutil.disk_usage(OP).free
    write(
        OP / f"{stage}_LEASE.json",
        dict(clients=clients, gpu_mib=gpu, host=host, disk=disk, ts=time.time()),
    )
    require(not clients and len(gpu) == 1 and int(gpu[0]) >= 31 * 1024, "Busy GPU")
    require(
        host >= 100 * 2**30 and disk >= int((123.75 if stage != "training" else 119) * 2**30),
        "Host/disk admission",
    )


def launch(stage, *arguments, cpu=False):
    inspect(stage)
    env = dict(os.environ, **ENV)
    if cpu:
        env["CUDA_VISIBLE_DEVICES"] = ""
    else:
        require("CUDA_VISIBLE_DEVICES" not in env, "No inherited CUDA mapping")
    cmd = PREFIX + ["--", *map(str, arguments), "--seal", str(SEAL)]
    with (OP / f"{stage}.log").open("x") as log:
        child = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        write(OP / f"{stage}_PID.json", dict(cmd=cmd, pid=child.pid, ts=time.time()))
        rc = child.wait()
    write(OP / f"{stage}_EXIT.json", dict(rc=rc, ts=time.time()))
    require(rc == 0, f"Stage {stage} exited {rc}; no retry")


def main():
    os.umask(0o077)
    require(
        sys.flags.isolated and sys.executable == PYTHON and Path.cwd() == ROOT == EXPECTED,
        "Pinned operator, source and interpreter",
    )
    require(
        len(sys.argv) == 2 and sys.argv[1] in ("qualify", "checks", "training"),
        "One explicit phase",
    )
    stage = sys.argv[1]
    require(OP.resolve() == OP and OUT.resolve() == OUT and SEAL.resolve() == SEAL, "No redirects")
    receipt = OP / f"OP_{stage}"
    write(receipt.with_suffix(".start"), dict(pid=os.getpid(), ts=time.time()))
    result = dict(status="INCOMPLETE_NO_RETRY")
    try:
        require(
            SEAL.read_bytes() == (OP / "MAC_SEAL.json").read_bytes(),
            "Mac source selection mismatch",
        )
        subprocess.run([*PREFIX, "--check-only"], check=True)
        if stage == "qualify":
            for device in ("cpu", "cuda"):
                launch(
                    device,
                    "qualify",
                    "--device",
                    device,
                    "--output",
                    OUT / "qualification" / device,
                    cpu=device == "cpu",
                )
        else:
            prev = "qualify" if stage == "checks" else "checks"
            require(
                json.loads((OP / f"OP_{prev}.end").read_bytes())["status"] == "COMPLETE",
                "Prior stage",
            )
            launch(
                stage,
                "dispatch-" + stage,
                "--output",
                OUT / "raw",
                "--checkpoints",
                OUT / "checkpoints",
                "--qualification",
                OUT / "qualification",
            )
        result["status"] = "COMPLETE"
    except BaseException:
        result["error"] = traceback.format_exc()
    write(receipt.with_suffix(".end"), result | dict(ts=time.time()))
    return int(result["status"] != "COMPLETE")


if __name__ == "__main__":
    raise SystemExit(main())
