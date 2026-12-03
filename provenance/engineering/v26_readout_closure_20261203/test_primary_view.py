"""Synthetic bodies only; the known base/arm-A terminal key sets are the shape anchors."""

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import primary_view as pv


def pack(x):
    return (json.dumps(x, sort_keys=True) + "\n").encode()


def meta(blob):
    return {"bytes": len(blob), "sha256": pv.digest(blob)}


def put(path, blob):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(blob)


def fixture(tmp, damage=None):
    source = pv.RECOVERED / "arm_A/raw/arm_A/STARTED.json"
    start = {k: v for k, v in json.loads(source.read_bytes()).items() if k in ("seal", "plan")}
    bags = {k: b"fixture score or journal\n" for k in pv.EXTRA | set.union(*pv.KEEP.values())}
    bags["STARTED.json"] = pack(start)
    for r in pv.ROLES:
        bags[r + "/STARTED.json"] = pack({**start, "role": r})
        names = {
            k.split("/", 1)[1]: meta(v)
            for k, v in bags.items()
            if k.startswith(r + "/") and k != r + "/FINISHED.json"
        }
        anchor = r if r != "arm_B" else "arm_A"
        real = (pv.RECOVERED / anchor / "raw" / anchor / "FINISHED.json").read_bytes()
        assert set(names) == set(json.loads(real)["files"])
        if damage == "nested" and r == "arm_A":
            names["RESOURCES.jsonl"] = meta(b"different")
        bags[r + "/FINISHED.json"] = pack(
            {
                "role": r,
                "files": names,
                "new_sequences": 64 if r == pv.ROLES[0] else 7000,
                "status": f"V26_PASSAGE_{r.upper()}_COMPLETE",
            }
        )
    names = {k: meta(v) for k, v in bags.items() if k != "FINISHED.json"}
    if damage == "global_rogue":
        names["../../unexpected-name.pt"] = meta(b"untrusted")
    bags["FINISHED.json"] = pack(
        dict(
            status="V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT",
            new_sequences=14064,
            completed_roles=list(pv.ROLES),
            summary={"sentinel_match": True},
            files=names,
        )
    )
    recovered = tmp / "recovered"
    supp = tmp / "supp"
    for scope, keys in pv.KEEP.items():
        transfer = dict(
            scope=scope,
            source=pv.SOURCE,
            remote=pv.REMOTE,
            sha256={"raw/" + k: pv.digest(bags[k]) for k in keys},
        )
        put(recovered / scope / "TRANSFER.json", pack(transfer))
        for k in keys:
            put(recovered / scope / "raw" / k, bags[k])
    for k in pv.EXTRA:
        put(supp / k, bags[k])
    return recovered, supp, pv.digest(bags["FINISHED.json"]), bags


def test_build_fresh_verified_copy(tmp_path):
    recovered, supp, pin, bags = fixture(tmp_path)
    out = tmp_path / "view"
    assert pv.make_view(recovered, supp, pin, out) == len(bags) == 44
    assert all((out / k).read_bytes() == v for k, v in bags.items())
    with pytest.raises(ValueError, match="fresh destination"):
        pv.make_view(recovered, supp, pin, out)


@pytest.mark.parametrize(
    "problem",
    (
        "missing",
        "corrupt_extra",
        "corrupt_transferred",
        "unanticipated_file",
        "nested",
        "global_rogue",
        "bad_pin",
        "symlink",
    ),
)
def test_fail_without_creating_view(tmp_path, problem):
    recovered, supp, pin, _ = fixture(tmp_path, problem)
    item = supp / "arm_A" / "RESOURCES.jsonl"
    if problem == "missing":
        item.unlink()
    elif problem == "corrupt_extra":
        item.write_bytes(b"new")
    elif problem == "corrupt_transferred":
        (recovered / "arm_A/raw/arm_A/main_boolq.jsonl").write_bytes(b"new")
    elif problem == "unanticipated_file":
        (supp / "not_requested.pt").write_bytes(b"extra")
    elif problem == "bad_pin":
        pin = "0" * 64
    elif problem == "symlink":
        item.unlink()
        item.symlink_to(supp / "arm_B.log")
    out = tmp_path / "view"
    with pytest.raises(ValueError):
        pv.make_view(recovered, supp, pin, out)
    assert not out.exists()
