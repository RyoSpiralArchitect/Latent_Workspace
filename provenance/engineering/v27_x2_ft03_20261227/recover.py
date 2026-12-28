"""Copy exact closed metadata from Furnace, never checkpoints or P/D tensors.

Run from the Mac. The private artifact adds raw logs and the task's JSON data
registry. The portable receipt omits both and preserves the corresponding hashes
from each manifest. Both are UTF-8 JSON objects of name → original file text.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

OUT = "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft03-20261227"
HERE = Path(__file__).resolve().parent
STAGES = ("qualify", "checks", "training")

# Run as plain isolated, read-only Python on Furnace. No repository imports.
COPY = """
import gzip,json,os,sys,stat
from pathlib import Path
root=Path.cwd()
op=root.with_name(root.name+"-operator")
stage=sys.argv[1]
def need(x):
    if not x:
        raise ValueError("Closed plain metadata required")
def get(f):
    st=f.lstat()
    need(f.resolve(strict=True)==f and stat.S_ISREG(st.st_mode) and st.st_nlink==1)
    need(st.st_size<=64*1024**2 and f.suffix in
        (".json",".jsonl",".xml",".log",".start",".end"))
    data=f.read_bytes().decode("utf-8")
    need(st.st_mtime_ns==f.stat().st_mtime_ns)
    return data
def walk(folder,prefix):
    for f in sorted(folder.rglob("*")):
        if f.is_dir():
            need(f.resolve()==f)
            continue
        if f.parent==root/"raw"/"teacher" and f.name in {
            "PRIVATE_TEACHER_TARGETS.safetensors","PRIVATE_DISTILLATION_TEACHER_TARGETS.safetensors"}:
            continue
        name=f.relative_to(root).as_posix()
        if stage=="training" and prefix=="raw" and (
            name in earlier or f.parts[len(root.parts)+1] in check_roles):
            continue
        data[name]=get(f)
data={}
check_roles=("teacher","canary_I","replay_I","canary_W","replay_W")
earlier={"raw/STARTED.json"}|{f"raw/{r}.log" for r in check_roles}|{
         f"raw/DISPATCH_{r}.json" for r in check_roles}
need(json.loads(get(op/f"OP_{stage}.end"))["status"]=="COMPLETE")
if stage=="qualify":
    data["SEAL.json"]=get(root/"SEAL.json")
    walk(root/"qualification","qualification")
else:
    if stage=="checks":
        need(not (root/"training").exists())
    walk(root/stage,stage)
    walk(root/"raw","raw")
for name in (f"OP_{stage}.start",f"OP_{stage}.end"):
    data[f"operator/{name}"]=get(op/name)
for name in (("cpu","cuda") if stage=="qualify" else (stage,)):
    for suffix in ("_LEASE.json","_PID.json","_EXIT.json",".log"):
        data["operator/"+name+suffix]=get(op/(name+suffix))
sys.stdout.buffer.write(gzip.compress(json.dumps(data,sort_keys=True,
                        separators=(",",":")).encode(),compresslevel=6,mtime=0))
"""


def public(name):
    return name.endswith((".json", ".jsonl", ".xml", ".start", ".end")) and not name.endswith(
        "/DISTILLATION_REGISTRY.json"
    )


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, data):
    with path.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def recover(stage, private):
    os.umask(0o077)
    if stage not in STAGES or not private.is_dir() or private.is_relative_to(HERE.parents[2]):
        raise ValueError("External, already prepared private directory")
    verify = json.loads((HERE / f"{stage.upper()}_VERIFICATION.json").read_text())
    if verify["stage"] != stage or verify["status"] != "VERIFIED":
        raise ValueError("Read-only Furnace audit first")
    blob = subprocess.check_output(
        ["spiral", "run", "--dir", OUT, "--", "python3", "-I", "-B", "-c", COPY, stage]
    )
    records = json.loads(gzip.decompress(blob))
    for name, text in records.items():
        path = Path(name)
        if (
            not isinstance(text, str)
            or path.is_absolute()
            or ".." in path.parts
            or path.suffix not in (".log", ".json", ".jsonl", ".xml", ".start", ".end")
        ):
            raise ValueError(name)
    kept = {name: data for name, data in records.items() if public(name)}
    omitted = sorted(set(records) - set(kept))
    if any(not name.endswith((".log", "/DISTILLATION_REGISTRY.json")) for name in omitted):
        raise ValueError("Unknown omitted metadata")
    marker = {
        "qualify": "SEAL.json",
        "checks": "checks/FINISHED.json",
        "training": "raw/FINISHED.json",
    }
    ref = {"qualify": "source_seal_sha256", "checks": "checks_sha256", "training": "raw_sha256"}
    if sha(kept[marker[stage]].encode()) != verify[ref[stage]]:
        raise ValueError("Transfer changed audited bytes")
    portable = gzip.compress(
        json.dumps(kept, sort_keys=True, separators=(",", ":")).encode(), compresslevel=6, mtime=0
    )
    save(private / f"{stage}_private_metadata.json.gz", blob)
    save(HERE / f"{stage.upper()}_RECEIPTS.json.gz", portable)
    print(
        json.dumps(
            dict(
                stage=stage,
                files=len(kept),
                portable_sha256=sha(portable),
                omitted=omitted,
                private_files=len(records),
                private_sha256=sha(blob),
            )
        )
    )


if __name__ == "__main__":
    recover(sys.argv[1], Path(sys.argv[2]).resolve())
