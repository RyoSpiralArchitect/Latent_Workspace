"""Seal committed source and only this prospective card bank. No prior panel is enumerated."""

import argparse
import hashlib
import io
import json
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = "provenance/engineering/v27_card_name_content_workspace01_20261204"
PARENT = "provenance/engineering/v27_card_name_content01_20261204"
PARENT_FILES = (
    "INPUT_SEAL.json",
    "WORKSPACE_PAIRS.jsonl",
    "INLINE_INPUTS.jsonl",
    "MATCHES.jsonl",
    "furnace/FINISHED.json",
    "furnace/BODY.json",
    "furnace/BODY_BEFORE.json",
)
SCOPE = (
    "src",
    "scripts",
    "tests",
    "configs/v27",
    HERE,
    "pyproject.toml",
    "uv.lock",
    *(PARENT + "/" + n for n in PARENT_FILES),
)
REQUIRED = (
    {HERE + "/" + n for n in ("PLAN.md", "ROLE.json", "source_seal.py", "window.py")}
    | {PARENT + "/" + n for n in PARENT_FILES}
    | {
        "scripts/run_source_sealed.py",
        "scripts/run_v27_card_workspace.py",
        "scripts/v27_card_workspace_pair.py",
        "scripts/v27_card_workspace_observer.py",
        "scripts/v27_card_workspace_guards.py",
        "scripts/read_v27_card_workspace.py",
        "tests/test_v27_card_workspace.py",
    }
)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def seal(commit):
    if (
        not re.fullmatch("[a-f0-9]{40}", commit)
        or git("rev-parse", commit + "^{commit}").decode().strip() != commit
    ):
        raise ValueError("full Git commit required")
    tree = {}
    for row in git("ls-tree", "-rz", commit, "--", *SCOPE).rstrip(b"\0").split(b"\0"):
        meta, path = row.split(b"\t", 1)
        mode, kind, oid = meta.split()
        if mode not in (b"100644", b"100755") or kind != b"blob":
            raise ValueError("nonordinary source entry")
        tree[path.decode()] = oid
    hashes = {}
    with tarfile.open(
        fileobj=io.BytesIO(git("archive", "--format=tar", commit, "--", *SCOPE))
    ) as tar:
        for m in tar:
            if m.isdir():
                continue
            if not m.isreg() or m.name not in tree or m.name in hashes:
                raise ValueError("unplanned or repeated source member")
            data = tar.extractfile(m).read()
            oid = hashlib.sha1(
                b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
            )
            if oid.hexdigest().encode() != tree[m.name]:
                raise ValueError("archive content differs from Git blob")
            hashes[m.name] = hashlib.sha256(data).hexdigest()
    if not (hashes.keys() == tree.keys() and REQUIRED <= hashes.keys()):
        raise ValueError("incomplete source or input/edge seal")
    return dict(source_commit=commit, source_hashes=hashes)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--commit", required=True)
    p.add_argument("--write", required=True, type=Path)
    a = p.parse_args()
    if a.write.resolve().is_relative_to(ROOT) or a.write.is_symlink():
        raise ValueError("external exclusive file required")
    value = seal(a.commit)
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with a.write.open("xb") as f:
        f.write(raw)
    print(
        json.dumps(
            dict(
                source=a.commit,
                files=len(value["source_hashes"]),
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
    )
