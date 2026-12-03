"""Copy only allowlisted closed receipt bytes; no logs, private banks or weights.

The single compressed JSON object preserves exact JSON file bytes (UTF-8 text),
including whitespace/newline. For example, json.load(gzip.open(path))[name].
"""

import gzip
import json
import subprocess
import sys
from pathlib import Path

OUT = "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-phase-b01-20261202"
BASE = (
    "SOURCE_SEAL.json",
    "CANARY_RETIREMENT.json",
    "raw/STARTED.json",
    "raw/FINISHED.json",
    "training/STARTED.json",
    "training/FINISHED.json",
    "checks/STARTED.json",
    "checks/FINISHED.json",
    "raw/replay_B/REPLAY.json",
)
ARMS = ("arm_A", "arm_B")
CHECK_ROLES = ("teacher", "canary_A", "canary_B", "replay_B")


def names():
    result = [*BASE, *(f"raw/{r}/FINISHED.json" for r in CHECK_ROLES)]
    for role in ARMS:
        prefix = f"raw/{role}/"
        result.extend(
            prefix + s + ".json"
            for s in (
                "STARTED",
                "FINISHED",
                "INITIAL",
                "EXECUTION",
                "ORIGINAL_IDENTITY",
                "DEV_BASE",
                "DEV_STEP32",
                "DDEV_BASE",
                "DDEV_STEP32",
                f"CHECKPOINT_{role}_step32.pt",
                f"STATE_{role}_step32.pt",
            )
        )
        result.extend(f"{prefix}step{i}.json" for i in range(1, 33))
    return sorted(result)


def recover(dest):
    allow = names()
    script = """
from pathlib import Path
import json,sys,gzip
all_names=json.loads(sys.argv[1])
data=json.dumps({n:Path(n).read_bytes().decode("utf-8") for n in all_names},
                separators=(",",":"),sort_keys=True).encode()
sys.stdout.buffer.write(gzip.compress(data,compresslevel=6,mtime=0))
"""
    data = subprocess.check_output(
        ["spiral", "run", "--dir", OUT, "--", "python3", "-B", "-c", script, json.dumps(allow)]
    )
    captured = json.loads(gzip.decompress(data))
    if sorted(captured) != allow:
        raise ValueError("receipt allowlist")
    with dest.open("xb") as f:
        f.write(data)
    print(f"{len(allow)} receipt files, {len(data)} compressed bytes")


if __name__ == "__main__":
    recover(Path(sys.argv[1]))
