"""Create an external pre-import manifest from Git blobs; never select a prior scored bank."""

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DATA = "provenance/engineering/v27_single_inline01_20261204"
SPARSE = ("src", "scripts", "tests", "configs/v22", "configs/v23", "configs/v27", DATA)
LEGACY_TEST = "provenance/engineering/v23_preservation_ft01_20261022/furnace/raw"
EXTRA = (
    "pyproject.toml",
    "uv.lock",
    LEGACY_TEST + "/off/CHECKPOINT_off_step32.pt.json",
    LEGACY_TEST + "/on/CHECKPOINT_on_step32.pt.json",
)


def git(*args, data=None):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], input=data)


def seal(commit):
    if (
        not re.fullmatch(r"[a-f0-9]{40}", commit)
        or git("rev-parse", commit + "^{commit}").decode().strip() != commit
    ):
        raise ValueError("full commit required")
    records = (
        git("ls-tree", "-rz", "--full-tree", commit, "--", *SPARSE, *EXTRA)
        .rstrip(b"\0")
        .split(b"\0")
    )
    files = {}
    for record in records:
        meta, name = record.split(b"\t", 1)
        mode, kind, oid = meta.split()
        if mode not in (b"100644", b"100755") or kind != b"blob":
            raise ValueError("unexpected file type")
        files[name.decode()] = oid
    required = {
        *EXTRA,
        "scripts/run_source_sealed.py",
        "scripts/run_v27_single_inline.py",
        "scripts/v27_single_inline_panel.py",
        "scripts/read_v27_single_inline.py",
        DATA + "/INPUTS.jsonl",
        DATA + "/INPUT_SEAL.json",
        DATA + "/source_seal.py",
    }
    if not required <= files.keys():
        raise ValueError("execution dependencies or inputs missing")
    oids = sorted(set(files.values()))
    raw = git("cat-file", "--batch", data=b"\n".join(oids) + b"\n")
    pos, checksums = 0, {}
    for oid in oids:
        end = raw.index(b"\n", pos)
        returned, kind, size = raw[pos:end].split()
        lo, hi = end + 1, end + 1 + int(size)
        body = memoryview(raw)[lo:hi]
        h = hashlib.sha1(b"blob " + size + b"\0", usedforsecurity=False)
        h.update(body)
        if (
            returned != oid
            or kind != b"blob"
            or h.hexdigest().encode() != oid
            or raw[hi : hi + 1] != b"\n"
        ):
            raise ValueError("Git byte binding failed")
        checksums[oid] = hashlib.sha256(body).hexdigest()
        pos = hi + 1
    if pos != len(raw):
        raise ValueError("unconsumed bytes")
    return dict(
        source_commit=commit, source_hashes={k: checksums[v] for k, v in sorted(files.items())}
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--commit", required=True)
    p.add_argument("--write", type=Path, required=True)
    a = p.parse_args()
    if a.write.resolve().is_relative_to(ROOT) or a.write.is_symlink():
        raise ValueError("expected new file outside checkout")
    value = seal(a.commit)
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with a.write.open("xb") as f:
        f.write(raw)
    print(
        json.dumps(
            dict(
                source_commit=a.commit,
                source_files=len(value["source_hashes"]),
                sha256=hashlib.sha256(raw).hexdigest(),
            ),
            sort_keys=True,
        )
    )
