"""Same pre-import source scope as parent, plus this prospective continuation."""

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = HERE.parent / "v27_card_slot_order01_20261204" / "source_seal.py"
if (
    hashlib.sha256(OLD.read_bytes()).hexdigest()
    != "35deea701532aae07b61cdd096a6a0dd7ab41596ab74bba444741c5d5725287f"
):
    raise ValueError("historical seal implementation changed")
spec = importlib.util.spec_from_file_location("old_scope", OLD)
previous = importlib.util.module_from_spec(spec)
spec.loader.exec_module(previous)


def seal(commit):
    result = previous.seal(commit)
    want = {"PLAN.md", "SELECTED_INPUTS.jsonl", "SELECTION.json", "source_seal.py", "window.py"}
    seen = set()
    for raw in (
        previous.git("ls-tree", "-rz", commit, "--", HERE.relative_to(ROOT).as_posix())
        .rstrip(b"\0")
        .split(b"\0")
    ):
        meta, path = raw.split(b"\t", 1)
        mode, kind, oid = meta.split()
        name = path.decode()
        if (
            mode not in (b"100644", b"100755")
            or kind != b"blob"
            or Path(name).parent != HERE.relative_to(ROOT)
        ):
            raise ValueError("unexpected acquisition entry")
        data = previous.git("cat-file", "blob", oid.decode())
        actual = hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
        )
        if actual.hexdigest().encode() != oid:
            raise ValueError("Git blob identity")
        result["source_hashes"][name] = hashlib.sha256(data).hexdigest()
        seen.add(Path(name).name)
    if seen != want:
        raise ValueError("unexpected prospective file set")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--commit", required=True)
    p.add_argument("--write", required=True, type=Path)
    a = p.parse_args()
    if a.write.resolve().is_relative_to(ROOT) or a.write.is_symlink():
        raise ValueError("external exclusive seal required")
    data = seal(a.commit)
    raw = (json.dumps(data, indent=2, sort_keys=True) + "\n").encode()
    with a.write.open("xb") as f:
        f.write(raw)
    print(
        json.dumps(
            dict(
                files=len(data["source_hashes"]),
                source=a.commit,
                sha256=hashlib.sha256(raw).hexdigest(),
            )
        )
    )
