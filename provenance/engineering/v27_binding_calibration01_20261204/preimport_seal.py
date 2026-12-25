"""Local trusted control-plane generator. Hash *Git blobs*, not worktree files.

No project imports, tokenization or inference. The resulting JSON contains only
the two keys accepted by scripts/run_source_sealed.py. D is opaque blob data.
"""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[3]
ENG = "provenance/engineering/"
SPARSE = (
    "src",
    "scripts",
    "tests",
    "configs/v26",
    "configs/v27",
    ENG + "v26_phase_b_training_terminal_20261203",
    ENG + "v27_binding_dev_bank_20261204",
    ENG + "v27_binding_evidence_audit_20261204",
    ENG + "v27_binding_cd_seal_20261204",
    ENG + "v27_binding_calibration01_20261204",
)
ROOT_FILES = ("pyproject.toml", "uv.lock")


def git(*args, input_bytes=None):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], input=input_bytes)


def seal(commit):
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("expected a full lowercase commit id")
    if git("rev-parse", "--verify", commit + "^{commit}").decode().strip() != commit:
        raise ValueError("must supply a commit, not another object")
    root = Path(git("rev-parse", "--show-toplevel").decode().strip()).resolve()
    if root != ROOT:
        raise ValueError("unexpected control checkout")
    entries = git("ls-tree", "-rz", "--full-tree", commit, "--", *SPARSE, *ROOT_FILES)
    paths = {}
    for line in entries.rstrip(b"\0").split(b"\0"):
        meta, name = line.split(b"\t", 1)
        mode, typ, oid = meta.split()
        path = name.decode("utf-8")
        if (
            mode not in {b"100644", b"100755"}
            or typ != b"blob"
            or not re.fullmatch(rb"[a-f0-9]{40}", oid)
            or PurePosixPath(path).is_absolute()
            or any(s in {"..", ".git", ".", ""} for s in path.split("/"))
            or path in paths
        ):
            raise ValueError("unexpected Git tree entry")
        paths[path] = oid
    for directory in SPARSE:
        if not any(p.startswith(directory + "/") for p in paths):
            raise ValueError("missing source directory: " + directory)
    required = {
        *ROOT_FILES,
        "scripts/run_source_sealed.py",
        "scripts/run_v27_binding_calibration.py",
        ENG + "v27_binding_cd_seal_20261204/SEAL.json",
        ENG + "v26_phase_b_training_terminal_20261203/TERMINAL_RECEIPTS.json.gz",
    }
    if not required <= paths.keys():
        raise ValueError("missing required entry, C/D seal, or test dependency")
    # No file text is decoded, printed or parsed; verify returned Git object IDs
    # independently while calculating the historical launcher's raw-byte SHA-256.
    oids = sorted(set(paths.values()))
    raw = git("cat-file", "--batch", input_bytes=b"\n".join(oids) + b"\n")
    view = memoryview(raw)
    offset, digests = 0, {}
    for oid in oids:
        end = raw.index(b"\n", offset)
        actual, typ, size = raw[offset:end].split()
        if actual != oid or typ != b"blob" or not size.isdigit():
            raise ValueError("unexpected batch object")
        lo, hi = end + 1, end + 1 + int(size)
        if raw[hi : hi + 1] != b"\n":
            raise ValueError("truncated batch object")
        content = view[lo:hi]
        git_id = hashlib.sha1(b"blob " + size + b"\0", usedforsecurity=False)
        git_id.update(content)
        if git_id.hexdigest().encode() != oid:
            raise ValueError("Git content id mismatch")
        digests[oid] = hashlib.sha256(content).hexdigest()
        offset = hi + 1
    if offset != len(raw):
        raise ValueError("unexpected trailing batch object")
    return {
        "source_commit": commit,
        "source_hashes": {p: digests[v] for p, v in sorted(paths.items())},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", type=Path, help="exclusive new seal outside checkout")
    group.add_argument("--summary", action="store_true")
    args = parser.parse_args()
    result = seal(args.commit)
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    if args.write is not None:
        dest = args.write.resolve()
        if dest.is_relative_to(ROOT) or args.write.is_symlink():
            raise ValueError("seal must be a new external file")
        with args.write.open("xb") as handle:
            handle.write(raw)
    print(
        json.dumps(
            {
                "source_commit": args.commit,
                "source_files": len(result["source_hashes"]),
                "seal_sha256": hashlib.sha256(raw).hexdigest(),
                "sparse_directories": SPARSE,
                "root_files": ROOT_FILES,
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
