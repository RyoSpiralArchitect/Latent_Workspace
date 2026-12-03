"""Assemble fully hash-verified, offline raw/ view from disjoint Mac recoveries."""

import argparse
import json
import os
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RECOVERED = HERE.parent / "v26_passage_eval01_20261203/furnace"
SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"
SEAL = "011b1ec98409ac946d51cb55e7329431237e7490efdb218c01143a041d623115"
REMOTE = (
    "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203"
)
ROLES = ("base_sentinel", "arm_A", "arm_B")
RAW = "raw-terminal"
ROOT_KEEP = {"STARTED.json", "FINISHED.json"}
BASE_KEEP = ROOT_KEEP | {
    "INFERENCE_POLICY.json",
    "ORIGINAL_IDENTITY.json",
    "WEIGHT_IDENTITY.json",
    "SENTINEL.json",
    "sentinel_boolq.jsonl",
    "sentinel_squad.jsonl",
}
ARM_KEEP = ROOT_KEEP | {
    "RESTORE.json",
    "INFERENCE_POLICY.json",
    "WEIGHT_IDENTITY.json",
    "PASSAGE.json",
    "main_boolq.jsonl",
    "main_squad.jsonl",
    "replication_boolq.jsonl",
    "replication_squad.jsonl",
}
KEEP = {
    RAW: ROOT_KEEP,
    **{r: {r + "/" + x for x in (BASE_KEEP if r == ROLES[0] else ARM_KEEP)} for r in ROLES},
}
EXTRA = {
    k
    for r in ROLES
    for k in (
        r + ".log",
        "DISPATCH_" + r + ".json",
        r + "/HOST_RESOURCES.jsonl",
        r + "/RESOURCES.jsonl",
    )
} | {r + "/ORIGINAL_IDENTITY.json" for r in ROLES[1:]}


def need(yes, msg):
    if not yes:
        raise ValueError(msg)


def parse(data):
    def unique(pairs):
        result = dict(pairs)
        need(len(result) == len(pairs), "duplicate JSON key")
        return result

    return json.loads(data, object_pairs_hook=unique)


def digest(body):
    return sha256(body).hexdigest()


def tree(folder, allowed):
    need(folder.is_dir() and not folder.is_symlink(), f"missing or unsafe directory: {folder}")
    dirs = {parent for name in allowed for parent in Path(name).parents}
    out = set()
    for p in folder.rglob("*"):
        need(not p.is_symlink() and (p.is_file() or p.is_dir()), f"nonregular recovery object: {p}")
        if p.is_file():
            out.add(p.relative_to(folder).as_posix())
        else:
            need(p.relative_to(folder) in dirs, f"unexpected directory: {p}")
    return out


def read_view(recovered, supplement, pin):
    bags = {}
    seen = {}

    def stable(path):
        def identity():
            st = path.lstat()
            return (st.st_dev, st.st_ino, st.st_size, st.st_mode, st.st_mtime_ns, st.st_ctime_ns)

        before = identity()
        body = path.read_bytes()
        need(before == identity(), f"input changed while reading: {path}")
        seen[path] = before
        return body

    for scope, names in KEEP.items():
        parent = recovered / scope
        expected = {"raw/" + n for n in names}
        need(
            tree(parent, expected | {"TRANSFER.json"}) == expected | {"TRANSFER.json"},
            f"missing/extra recovery files: {scope}",
        )
        transfer = parse(stable(parent / "TRANSFER.json"))
        need(
            transfer["source"] == SOURCE
            and transfer["remote"] == REMOTE
            and transfer["scope"] == scope
            and set(transfer["sha256"]) == expected,
            f"transfer identity or completeness: {scope}",
        )
        for n in names:
            blob = stable(parent / "raw" / n)
            need(digest(blob) == transfer["sha256"]["raw/" + n], f"transfer digest: {n}")
            bags[n] = blob
    need(digest(bags["FINISHED.json"]) == pin, "independent global FINISHED pin")
    end = parse(bags["FINISHED.json"])
    expected_names = set(bags) | EXTRA
    need(
        set(end["files"]) == expected_names - {"FINISHED.json"},
        "unexpected global terminal path set",
    )
    need(
        end["completed_roles"] == list(ROLES)
        and end["status"] == "V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT"
        and end["new_sequences"] == 14064
        and end["summary"]["sentinel_match"] is True,
        "incomplete primary or base mismatch",
    )
    actual = tree(supplement, EXTRA)
    need(
        actual == EXTRA,
        f"supplement missing={sorted(EXTRA - actual)} extra={sorted(actual - EXTRA)}",
    )
    for n in sorted(EXTRA):
        bags[n] = stable(supplement / n)

    def meta(n):
        return dict(bytes=len(bags[n]), sha256=digest(bags[n]))

    for n, entry in end["files"].items():
        need(meta(n) == entry, f"global manifest bytes: {n}")
    global_start = parse(bags["STARTED.json"])
    src = global_start["seal"]
    need(
        src["source_commit"] == SOURCE
        and digest((json.dumps(src, indent=2, sort_keys=True) + "\n").encode()) == SEAL
        and global_start["plan"] == parse((ROOT / "configs/v26/PASSAGE_EVAL_01.json").read_bytes()),
        "original source seal and plan",
    )
    for r in ROLES:
        re = parse(bags[r + "/FINISHED.json"])
        start = parse(bags[r + "/STARTED.json"])
        need(
            start["role"] == r
            and start["seal"] == src
            and start["plan"] == global_start["plan"]
            and re["role"] == r
            and re["status"] == f"V26_PASSAGE_{r.upper()}_COMPLETE"
            and re["new_sequences"] == global_start["plan"]["planned_sequences"][r],
            "completed role: " + r,
        )
        nested = {
            n.removeprefix(r + "/"): e
            for n, e in end["files"].items()
            if n.startswith(r + "/") and n != r + "/FINISHED.json"
        }
        need(re["files"] == nested, "nested/global manifest disagree: " + r)
    for path, original in seen.items():
        st = path.lstat()
        need(
            (st.st_dev, st.st_ino, st.st_size, st.st_mode, st.st_mtime_ns, st.st_ctime_ns)
            == original,
            f"input changed: {path}",
        )
    return bags


def make_view(recovered, supplement, pin, out):
    out = out.absolute()
    # Forbid writing back into canonical inputs even for a new directory.
    need(
        not os.path.lexists(out)
        and all(not out.resolve().is_relative_to(p.resolve()) for p in (recovered, supplement)),
        "fresh destination outside recovery inputs",
    )
    bags = read_view(recovered, supplement, pin)
    out.mkdir(parents=True, exist_ok=False)
    # Copy verified bytes, not mutable hardlinks; FINISHED is written last.
    for n in [*sorted(set(bags) - {"FINISHED.json"}), "FINISHED.json"]:
        f = out / n
        f.parent.mkdir(exist_ok=True)
        with f.open("xb") as dest:
            dest.write(bags[n])
        need(digest(f.read_bytes()) == digest(bags[n]), f"local view write: {n}")
    return len(bags)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("list-supplement", help="fixed 14 local relative file names")
    p = sub.add_parser("build", help="offline only; other existing units ignored")
    p.add_argument("--supplement-raw", type=Path, required=True)
    p.add_argument("--terminal-sha256", required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--recovered", type=Path, default=RECOVERED)
    ns = parser.parse_args()
    if ns.command == "list-supplement":
        print("\n".join(sorted(EXTRA)))
    else:
        count = make_view(ns.recovered, ns.supplement_raw, ns.terminal_sha256, ns.out)
        print(f"{count} files verified and copied; not a quality verdict")
