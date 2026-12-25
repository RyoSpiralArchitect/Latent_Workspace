"""Mac custody only: collect one closed V26 role, or bind all six to the raw terminal.

python3 -B recover_closed.py comparison_A --out /path/to/custody [--terminal-sha256 HEX]
python3 -B recover_closed.py terminal --out /path/to/custody [--terminal-sha256 HEX]

No launch, retry, remote write or model dependency. Only fixed data filenames cross
the transport. A failed transfer leaves receipts/<scope>.pending for inspection;
do not remove it to retry. A successful receipt is outside the exact raw tree.
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REMOTE = (
    "/home/ryospiralarchitect/spiralreality/SpiralReality/"
    "latent-v26-preservation-readout01-20261203"
)
SOURCE = "0a1ae6cc3d50de08c039a658f41ad4c83e0d7748"
# SHA-256 of the emitter's pretty JSON over the 871 pinned Git source blob digests.
SEAL = "ca32990f855c7e576324e97470aeaadb5cf18c17a829feea30415583a4056900"
PLAN = "configs/v26/PRESERVATION_EVAL_01.json"
PLAN_SHA = "8199d26e60f798be985acc50940ba663f6194cb4d50985f90ee4ccb4c31bc66e"
CHAIN = {
    "primary_terminal_sha256": "fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218",
    "primary_source_commit": "861c8eac2bb78ef25c626c27afbe2006860ee94b",
    "primary_plan_sha256": "d5510a73e41317e0bafdad9a7dd9a502229101ea30e12df0807afa6e2dbb702c",
    "primary_seal_sha256": "011b1ec98409ac946d51cb55e7329431237e7490efdb218c01143a041d623115",
    "training_raw_terminal_sha256": (
        "42ca64ebb3bfb21d101d9ec741a593d7fdad922752a4fd30ffff22531c22a689"
    ),
    "training_terminal_sha256": "169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949",
}
WEIGHTS = {
    "A": "f532bb4a3ebd951c7fdc3d956d70c6c83605cab99a1e0c0857565285b7879841",
    "B": "e712bbb970de625a5451699f91a6bbedcf3a7550ba5e42a2b71e4ba9c3a8e34a",
}
NATIVE = {
    "A": "1078c33a292a1174bd085b375da1559e5c045ff69929e1b3f04733d45d0fc059",
    "B": "0326a2dda66039528a09c1a3af843da9b67bcd45061adcd62f26b42b1388ebda",
}
SHARED = set(
    (
        "STARTED.json PRIMARY_CHAIN.json ORIGINAL_IDENTITY.json INFERENCE_POLICY.json "
        "RESTORE.json WEIGHT_IDENTITY.json HOST_RESOURCES.jsonl RESOURCES.jsonl"
    ).split()
)
PANELS = {
    "comparison": "INPUT_MANIFEST.json PARITY.json mmlu.jsonl worlds.jsonl free.jsonl",
    "mmlu_pro": (
        "INPUT_MANIFEST.json PARITY.json direct.jsonl reasoning.jsonl GENERATION_CACHE.jsonl"
    ),
    "audit": "P_BANK.json DDEV_FINAL.json DDEV_SOURCE.json LAYER_CHANGES.json",
}
END = "FINISHED.json"
ROLES = tuple(f"{p}_{a}" for p in PANELS for a in ("A", "B"))
FILES = {r: SHARED | set(PANELS[r.rsplit("_", 1)[0]].split()) for r in ROLES}
TOP = {"STARTED.json"} | {n for r in ROLES for n in (f"DISPATCH_{r}.json", f"{r}.log")}
FILES["terminal"] = TOP | {f"{r}/{n}" for r in ROLES for n in FILES[r] | {END}}

# No remote project imports or writes. Inspect only selected trees and the empty
# checkpoint destination. Do not traverse an unrecognized entry or trust a name
# from a producer manifest as a source path.
PROBE = """
import hashlib,json,stat,sys
from pathlib import Path
base,scope,names=Path(sys.argv[1]),sys.argv[2],set(json.loads(sys.argv[3]))
def check(ok, why):
    if not ok: raise ValueError(why)
def regular(p):
    check(p.resolve(strict=True)==p and stat.S_ISREG(p.lstat().st_mode), str(p))
def directory(p):
    check(p.resolve(strict=True)==p and p.is_dir(), str(p))
def read(p):
    regular(p)
    check(p.stat().st_size <= 2**20, str(p))
    return p.read_bytes()
directory(base)
ck=base/'no-checkpoint-writes'
directory(ck)
check(not any(ck.iterdir()),'nonempty checkpoint destination')
seal=hashlib.sha256(read(base/'SOURCE_SEAL.json')).hexdigest()
root=base/'raw' if scope=='terminal' else base/'raw'/scope
directory(root)
b=read(root/'FINISHED.json')
end=json.loads(b)
check(set(end['files'])==names, 'unexpected terminal manifest')
all_names=names|{'FINISHED.json'}
for parent in {root}|{(root/n).parent for n in all_names}:
    directory(parent)
    paths = (root/n for n in all_names)
    allowed = {p.relative_to(parent).parts[0] for p in paths if p.is_relative_to(parent)}
    check({p.name for p in parent.iterdir()}==allowed, 'unexpected children: '+str(parent))
for n in names:
    p=root/n
    regular(p)
    check(p.stat().st_size==end['files'][n]['bytes'], 'size: '+n)
print(json.dumps(dict(seal=seal, sha256=hashlib.sha256(b).hexdigest(), bytes=len(b), end=end)))
"""


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pretty(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def load(p):
    return json.loads(p.read_bytes())


def metadata(p):
    need(p.is_file() and p.resolve(strict=True) == p, f"not a regular canonical file: {p}")
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return {"bytes": p.stat().st_size, "sha256": h.hexdigest()}


def ended(scope, end):
    manifest = end["files"]
    need(set(manifest) == FILES[scope], "unexpected manifest file set")
    for name, v in manifest.items():
        need(
            set(v) == {"sha256", "bytes"}
            and re.fullmatch("[a-f0-9]{64}", v["sha256"])
            and type(v["bytes"]) is int
            and 0 <= v["bytes"] <= 512 * 2**20,
            f"metadata: {name}",
        )
    terminal = scope == "terminal"
    outcome = end["summary" if terminal else "outcome"]
    count = (
        488
        if terminal
        else {"comparison": 216, "mmlu_pro": 28, "audit": 0}[scope.rsplit("_", 1)[0]]
    )
    status = (
        "V26_PRESERVATION_COMPLETE_NOT_VERDICT"
        if terminal
        else f"V26_PRESERVATION_{scope.upper()}_COMPLETE"
    )
    need(
        end["status"] == status
        and end["new_sequences"] == outcome["new_sequences"] == count
        and end["native_weight_updates"] == outcome["native_weight_updates"] == 0
        and outcome["checkpoint_saves"] == end["judge_calls"] == end["weight_deletions"] == 0,
        "not a successful no-update scope",
    )
    if terminal:
        need(
            end["completed_roles"] == outcome["completed_roles"] == list(ROLES)
            and all(outcome[k] == v for k, v in CHAIN.items()),
            "six roles / fixed parent chain",
        )
    else:
        need(end["role"] == scope, "different terminal role")


def probe(scope, pin):
    snap = json.loads(
        subprocess.check_output(
            [
                "spiral",
                "run",
                "--",
                "python3",
                "-I",
                "-B",
                "-c",
                PROBE,
                REMOTE,
                scope,
                json.dumps(sorted(FILES[scope])),
            ]
        )
    )
    need(
        snap["seal"] == SEAL and (pin is None or snap["sha256"] == pin), "remote seal/terminal pin"
    )
    ended(scope, snap["end"])
    return snap


def start_and_role(scope, directory):
    start = load(directory / "STARTED.json")
    seal = start["seal"]
    need(
        seal["source_commit"] == SOURCE
        and hashlib.sha256(pretty(seal)).hexdigest() == SEAL
        and start["plan"] == load(ROOT / PLAN)
        and start["checkpoints"] == REMOTE + "/no-checkpoint-writes",
        "fixed seal, plan and destination",
    )
    if scope == "terminal":
        return
    arm = scope[-1]
    restore = load(directory / "RESTORE.json")
    need(
        start["role"] == scope
        and start["output"] == REMOTE + "/raw/" + scope
        and load(directory / "PRIMARY_CHAIN.json") == CHAIN
        and restore["arm"] == "arm_" + arm
        and restore["cut"] == {"A": 4, "B": 8}[arm]
        and restore["exact"] is True
        and restore["checkpoint"]["completed_steps"] == 32
        and restore["checkpoint"]["sha256"] == WEIGHTS[arm]
        and load(directory / "WEIGHT_IDENTITY.json")
        == dict(before=NATIVE[arm], after=NATIVE[arm], equal=True),
        "role, fixed primary/training or immutable restore identity",
    )


def existing_roles(raw, receipts, end):
    need(
        {p.name for p in raw.iterdir()} == set(ROLES), "requires exactly six local role directories"
    )
    for role in ROLES:
        d = raw / role
        need(
            d.resolve(strict=True) == d
            and d.is_dir()
            and {p.name for p in d.iterdir()} == FILES[role] | {END},
            f"local role layout: {role}",
        )
        rpath = receipts / (role + ".json")
        metadata(rpath)
        r = load(rpath)
        role_end = load(d / END)
        ended(role, role_end)
        start_and_role(role, d)
        for n in FILES[role] | {END}:
            actual = metadata(d / n)
            need(
                actual == end["files"][f"{role}/{n}"], f"reused role differs from stage: {role}/{n}"
            )
            if n == END:
                need(
                    actual["sha256"] == r["remote_before_sha256"] == r["remote_after_sha256"]
                    and r["source"] == SOURCE
                    and r["scope"] == role
                    and r["remote"] == REMOTE,
                    "prior custody receipt",
                )
            else:
                need(actual == role_end["files"][n], f"nested role manifest: {role}/{n}")


def collect(scope, out, pin):
    need(
        scope in FILES and (pin is None or re.fullmatch("[a-f0-9]{64}", pin)),
        "scope or terminal pin",
    )
    need(metadata(ROOT / PLAN)["sha256"] == PLAN_SHA, "local sealed plan")
    out = out.absolute()
    need(out.resolve() == out, "use a canonical non-symlink custody path")
    raw, receipts = out / "raw", out / "receipts"
    pending, receipt = receipts / (scope + ".pending"), receipts / (scope + ".json")
    for p in (raw, receipts):
        need(p.resolve() == p and (not p.exists() or p.is_dir()), "unsafe custody directory")
    final = raw if scope == "terminal" else raw / scope
    need(
        not any(os.path.lexists(p) for p in (pending, receipt, final / END))
        and (scope == "terminal" or not os.path.lexists(final)),
        "previous attempt or non-fresh scope",
    )
    before = probe(scope, pin)  # never reserve a local attempt for an unclosed role
    end = before["end"]
    if scope == "terminal":
        need(
            raw.is_dir() and {p.name for p in raw.iterdir()} == set(ROLES),
            "requires exactly six local role directories",
        )
    for p in (raw, receipts):
        p.mkdir(parents=True, exist_ok=True)
    pending.mkdir()  # exclusive; partial transfers are deliberately not resumed
    stage = pending / "files"
    stage.mkdir()
    names = sorted(TOP if scope == "terminal" else FILES[scope]) + [END]
    remote_dir = REMOTE + "/raw" + ("" if scope == "terminal" else "/" + scope)
    subprocess.run(
        ["spiral", "pull", *[remote_dir + "/" + n for n in names], str(stage)], check=True
    )
    after = probe(scope, before["sha256"])
    need(after == before, "remote changed during pull")
    need({p.name for p in stage.iterdir()} == set(names), "unexpected transferred entries")
    for n in names:
        expected = {k: before[k] for k in ("bytes", "sha256")} if n == END else end["files"][n]
        need(metadata(stage / n) == expected, "transfer length/hash: " + n)
    start_and_role(scope, stage)
    if scope == "terminal":
        existing_roles(raw, receipts, end)  # freshly rehash all six immediately before publication
    else:
        final.mkdir()
    # Hard-link exclusively, with FINISHED last. A collision cannot replace a file.
    for n in names:
        os.link(stage / n, final / n)
    record = dict(
        scope=scope,
        source=SOURCE,
        remote=REMOTE,
        seal_sha256=SEAL,
        primary_terminal_sha256=CHAIN["primary_terminal_sha256"],
        plan_sha256=PLAN_SHA,
        remote_before_sha256=before["sha256"],
        remote_after_sha256=after["sha256"],
        pulled_files=len(names),
        verified_manifest_entries=len(end["files"]),
    )
    with receipt.open("xb") as f:
        f.write(pretty(record))
    # Only remove this successful attempt's redundant staging links, never evidence.
    for n in names:
        (stage / n).unlink()
    stage.rmdir()
    pending.rmdir()
    print(json.dumps(record, sort_keys=True))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("scope", choices=(*ROLES, "terminal"))
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--terminal-sha256", help="optional additional, separately obtained scope pin")
    args = p.parse_args()
    collect(args.scope, args.out, args.terminal_sha256)
