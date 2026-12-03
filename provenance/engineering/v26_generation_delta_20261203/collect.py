"""Read an already-closed main SQuAD stream from Furnace. No model calls or writes there."""

import argparse
import gzip
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"
OUT = "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def keep(path, data):
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)
    need(path.read_bytes() == data, f"divergent existing {path.name}")


def pull(remote):
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["spiral", "pull", remote, tmp], check=True)
        return (Path(tmp) / Path(remote).name).read_bytes()


def inputs():
    phase = json.loads((ROOT / "configs/v26/DEPTH_SWEEP_01.json").read_bytes())
    manifests = json.loads((ROOT / "configs/v26/depth_sweep_20261201/MANIFEST.json").read_bytes())
    input_digest = manifests["files"]["INPUTS.json.gz"]["sha256"]
    native = HERE / "PHASE_A_MAIN_INPUTS.json.gz"
    body = (
        native.read_bytes() if native.exists() else pull(phase["input_bundle"] + "/INPUTS.json.gz")
    )
    need(sha(body) == input_digest, "prepared Phase A inputs")
    keep(native, body)


def collect(arm):
    need(arm in ("A", "B"), arm)
    role = f"arm_{arm}"
    plan = json.loads((ROOT / "configs/v26/PASSAGE_EVAL_01.json").read_bytes())
    inputs()

    def probe():
        script = """
import hashlib,json,pathlib,sys
d=pathlib.Path("raw")/sys.argv[1]
p=d/"main_squad.jsonl"
assert (d/"replication_boolq.jsonl").is_file()
start=json.loads((d/"STARTED.json").read_bytes())
restore=json.loads((d/"RESTORE.json").read_bytes())
assert start["role"]==restore["arm"]==sys.argv[1]
assert start["seal"]["source_commit"]==sys.argv[2]
assert restore["exact"] and restore["checkpoint"]["sha256"]==sys.argv[3]
assert restore["checkpoint"]["completed_steps"]==32 and restore["cut"]==int(sys.argv[4])
with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
print(json.dumps(dict(arm=sys.argv[1],source=start["seal"]["source_commit"],cut=restore["cut"],
step=32,checkpoint=restore["checkpoint"]["sha256"],stream=str(p),sha256=digest,nbytes=p.stat().st_size,
closure="replication_boolq.jsonl exists after main_squad close")))
"""
        return json.loads(
            subprocess.check_output(
                [
                    "spiral",
                    "run",
                    "--dir",
                    OUT,
                    "--",
                    "python3",
                    "-c",
                    script,
                    role,
                    SOURCE,
                    plan["checkpoint_sha256"][role],
                    str({"A": 4, "B": 8}[arm]),
                ],
                text=True,
            )
        )

    one = probe()
    rows = pull(OUT + "/" + one["stream"])
    need(
        one == probe() and len(rows) == one["nbytes"] and sha(rows) == one["sha256"], "closed bytes"
    )
    need(len(rows.splitlines()) == 5000, "full trained main only")
    keep(HERE / f"MAIN_{arm}.jsonl.gz", gzip.compress(rows, compresslevel=6, mtime=0))
    keep(HERE / f"TRANSFER_{arm}.json", (json.dumps(one, indent=2, sort_keys=True) + "\n").encode())
    print(arm, len(rows), one["sha256"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("A", "B", "inputs"))
    arg = parser.parse_args().arm
    inputs() if arg == "inputs" else collect(arg)
