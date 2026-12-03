"""Copy named CLOSED units only; neither dispatch nor an instruction to retry.

Usage on Mac: python3 -B recover_stage.py qualification|base_sentinel|arm_A|arm_B|raw-terminal
Only the light numeric/score/identity files are collected, never a weight or teacher bank.
"""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REMOTE = (
    "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203"
)
SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"
SCOPES = {
    "qualification": [
        "SOURCE_SEAL.json",
        "qualification/CPU_ISOLATION.json",
        "qualification/CPU_OBSERVER.jsonl",
        *[
            f"qualification/{d}/{n}"
            for d in ("cpu", "cuda")
            for n in ("STARTED.json", "FINISHED.json", "TESTS.xml")
        ],
    ],
    "base_sentinel": [
        "raw/base_sentinel/" + n
        for n in (
            "STARTED.json",
            "FINISHED.json",
            "SENTINEL.json",
            "sentinel_boolq.jsonl",
            "sentinel_squad.jsonl",
            "WEIGHT_IDENTITY.json",
            "ORIGINAL_IDENTITY.json",
            "INFERENCE_POLICY.json",
        )
    ],
    "raw-terminal": ["raw/STARTED.json", "raw/FINISHED.json"],
}
for arm in ("arm_A", "arm_B"):
    SCOPES[arm] = [
        "raw/" + arm + "/" + n
        for n in (
            "STARTED.json",
            "FINISHED.json",
            "RESTORE.json",
            "INFERENCE_POLICY.json",
            "WEIGHT_IDENTITY.json",
            "PASSAGE.json",
            "main_boolq.jsonl",
            "main_squad.jsonl",
            "replication_boolq.jsonl",
            "replication_squad.jsonl",
        )
    ]


def collect(which):
    names = SCOPES[which]
    probe = (
        "import hashlib,json,pathlib,sys; "
        'print(json.dumps({n:hashlib.file_digest(pathlib.Path(n).open("rb"),'
        '"sha256").hexdigest() for n in sys.argv[1:]}))'
    )
    pins = json.loads(
        subprocess.check_output(
            ["spiral", "run", "--dir", REMOTE, "--", "python3", "-c", probe, *names]
        )
    )
    dest = HERE / "furnace" / which
    dest.mkdir(parents=True, exist_ok=False)
    for parent in sorted({Path(n).parent for n in names}):
        local = dest / parent
        local.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "spiral",
                "pull",
                *[REMOTE + "/" + n for n in names if Path(n).parent == parent],
                str(local),
            ],
            check=True,
        )
    for n in names:
        file = dest / n
        if hashlib.sha256(file.read_bytes()).hexdigest() != pins[n]:
            raise ValueError(f"Transfer mismatch: {n}")
    for n in names:
        if (
            Path(n).name == "STARTED.json"
            and json.loads((dest / n).read_bytes())["seal"]["source_commit"] != SOURCE
        ):
            raise ValueError(n)
        if Path(n).name != "FINISHED.json":
            continue
        end = json.loads((dest / n).read_bytes())
        for fname, rec in end["files"].items():
            key = (Path(n).parent / fname).as_posix()
            if key in pins and (
                rec["sha256"] != pins[key] or rec["bytes"] != (dest / key).stat().st_size
            ):
                raise ValueError(f"Not original terminal bytes: {key}")
    with (dest / "TRANSFER.json").open("x") as f:
        json.dump(
            dict(source=SOURCE, remote=REMOTE, scope=which, sha256=pins),
            f,
            indent=2,
            sort_keys=True,
        )
        f.write("\n")
    print(which, len(names), "verified")


if __name__ == "__main__":
    collect(sys.argv[1])
