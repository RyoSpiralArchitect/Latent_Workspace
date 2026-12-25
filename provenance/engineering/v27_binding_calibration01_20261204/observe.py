"""Read-only Furnace admission snapshot via the normal spiral transport. Never launches a role."""

import argparse
import json
import subprocess
from pathlib import Path

BASE = "/home/ryospiralarchitect/spiralreality/SpiralReality"
REMOTE = r"""
import datetime, json, os, pathlib, socket, subprocess
root = pathlib.Path.cwd()
def run(*args):
    return subprocess.check_output(args, text=True).strip()
old = root / "worktrees/latent-v26-preservation-readout01-20261203"
sha = run("git","-C",old,"rev-parse","HEAD")
url = run("git","-C",old,"remote","get-url","origin")
if sha != "0a1ae6cc3d50de08c039a658f41ad4c83e0d7748" or url != "https://github.com/RyoSpiralArchitect/Latent_Workspace.git":
    raise ValueError("historical Furnace worktree identity mismatch")
disk = os.statvfs(root)
disk_free = disk.f_bavail * disk.f_frsize
host_avail = int(next(s for s in pathlib.Path("/proc/meminfo").read_text().splitlines()
                      if s.startswith("MemAvailable:")).split()[1]) * 1024
gpu = run("nvidia-smi","--query-gpu=name,memory.free","--format=csv,noheader,nounits").splitlines()
gpu_free = int(gpu[0].rsplit(",",1)[1]) * 1024**2 if len(gpu)==1 else 0
procs = run("nvidia-smi","--query-compute-apps=pid","--format=csv,noheader,nounits").splitlines()
floors = dict(disk=50*2**30, host=100*2**30, gpu=31*2**30)
sizes = dict(disk=disk_free, host=host_avail, gpu=gpu_free)
failed = [k for k in floors if sizes[k]<floors[k]] + (["gpu_compute_busy"] if procs else [])
print(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),node=socket.gethostname(),
    output_filesystem=str(root),checked_worktree=str(old),historical_source=sha,origin=url,
    size_bytes=sizes,minimum_bytes=floors,gpu=gpu,compute_pids=procs,failed_resource_gates=failed,
    status="HOLD_RESOURCES" if failed else "RESOURCE_SNAPSHOT_ONLY_RECHECK_AT_LAUNCH",
    model_calls=0,deleted_files=0)))
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write-new", type=Path)
    args = parser.parse_args()
    raw = subprocess.check_output(
        ["spiral", "run", "--dir", BASE, "--", "python3", "-I", "-B", "-c", REMOTE],
        text=True,
        timeout=25,
    )
    data = json.dumps(json.loads(raw), indent=2, sort_keys=True) + "\n"
    if args.write_new:
        with args.write_new.open("x") as f:
            f.write(data)
    print(data, end="")


if __name__ == "__main__":
    main()
