"""Emit a pre-import seal for the clean overlap checkout, including test fixtures."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent.relative_to(ROOT).as_posix()
SCOPE = [
    "src",
    "scripts",
    "tests",
    "configs/v27",
    "conftest.py",
    "pyproject.toml",
    "uv.lock",
    HERE,
    "provenance/engineering/v27_card_crossover_layers01_20261204/BANK.jsonl",
    "provenance/engineering/v27_card_name_content_workspace01_20261204/window.py",
    "provenance/engineering/v27_card_name_content01_20261204",
    "provenance/engineering/v27_card_name_content_workspace01_20261204/PAIRED_ROWS.jsonl",
    "provenance/engineering/v27_card_name_content_workspace01_20261204/furnace/ROWS.jsonl",
]


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def seal():
    if git("status", "--porcelain", "--untracked-files=all"):
        raise ValueError("expected clean source")
    head = git("rev-parse", "HEAD").decode().strip()
    files = {}
    for row in git("ls-tree", "-rz", head, "--", *SCOPE).rstrip(b"\0").split(b"\0"):
        meta, name = row.split(b"\t", 1)
        mode, kind, oid = meta.split()
        path = ROOT / name.decode()
        if path.resolve() != path or kind != b"blob" or mode not in (b"100644", b"100755"):
            raise ValueError(name)
        data = path.read_bytes()
        git_bytes = b"blob " + str(len(data)).encode() + b"\0" + data
        if hashlib.sha1(git_bytes, usedforsecurity=False).hexdigest().encode() != oid:
            raise ValueError(name)
        files[name.decode()] = hashlib.sha256(data).hexdigest()
    required = {
        "scripts/run_source_sealed.py",
        "scripts/run_v27_card_overlap.py",
        "scripts/read_v27_card_overlap.py",
        "scripts/v27_card_overlap.py",
        "tests/test_v27_card_overlap.py",
        "provenance/engineering/v27_card_name_content_workspace01_20261204/window.py",
    }
    required.update(
        HERE + "/" + x
        for x in ("source_seal.py", "PLAN.md", "INPUT_SEAL.json", "INLINE.jsonl", "WORKSPACE.jsonl")
    )
    if not required <= files.keys():
        raise ValueError("incomplete seal")
    return dict(source_commit=head, source_hashes=files)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", required=True, type=Path)
    path = ap.parse_args().write
    if path.is_symlink() or path.resolve().is_relative_to(ROOT):
        raise ValueError("external path required")
    value = seal()
    data = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with path.open("xb") as f:
        f.write(data)
    print(
        json.dumps(
            dict(
                commit=value["source_commit"],
                files=len(value["source_hashes"]),
                sha256=hashlib.sha256(data).hexdigest(),
            )
        )
    )
