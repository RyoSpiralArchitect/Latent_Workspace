"""Check the recurring V27 measurements against the immutable Writes-01 ledger.

No model access. Require the independent, full acquisition replay as well.
"""

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

HISTORY = "3e1af4a9e705b91747e60965268403b5bd75aaea138a22bdb6e62be4ae40b2bc"
SOURCE = "fa9a4cf1ccc472846cbe010be765603cefe6d5dc"
KEY = ("route", "kind", "site", "depth", "recipient", "donor")
REPEAT = {"R16", "R17", "R19", "A20"}
COMMON = REPEAT | {"M20", "R20"}
VALUES = ("cohort", "logits", "first_decision", "token_ids", "text", "stop_reason", "natural_mlp")


def need(ok, what):
    if not ok:
        raise ValueError(what)


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def closed(folder, terminal, count):
    path = folder / "FINISHED.json"
    need(path.is_file() and not path.is_symlink() and sha(path) == terminal, "terminal")
    data = json.loads(path.read_bytes())
    need(data["completed"] == data["planned"] == count and data["updates"] == 0, "closed budget")
    for name in ("PULSES.jsonl",):
        f = folder / name
        pin = data["files"][name]
        need(
            f.is_file()
            and not f.is_symlink()
            and f.stat().st_size == pin["bytes"]
            and sha(f) == pin["sha256"],
            name,
        )
    return data


def overlap(folder, n):
    result = {}
    with (folder / "PULSES.jsonl").open("rb") as stream:
        i = -1
        for i, row in enumerate(map(json.loads, stream)):
            need(row["index"] == i, "indices")
            site = f"{row['site']}{row['depth']}"
            if (
                row["cohort"] not in ("return", "other")
                or row["kind"] in ("owner", "slot", "layout")
                or (site != "clean0" and site not in REPEAT)
            ):
                continue
            key = tuple(row[k] for k in KEY)
            need(key not in result, "duplicate pulse")
            result[key] = row
    need(i + 1 == n, "pulse count")
    return result


def agree(old, new):
    for field in (*KEY, *VALUES):
        need(old[field] == new[field], f"changed {field} for {old['index']}, {new['index']}")
    if old["kind"] == "clean":
        a, b = (r["pulse"]["states"] for r in (old, new))
        need(a.keys() & b.keys() == COMMON and all(a[k] == b[k] for k in COMMON), "changed state")
    else:
        need(old["pulse"] == new["pulse"], "changed lineage")


def check(old, new, terminal):
    a = closed(old, HISTORY, 60928)
    b = closed(new, terminal, 72448)
    need(
        a["source"] == "d0f95f10cd6018829e42240f5c599f73e5cdccf1" and b["source"] == SOURCE,
        "source pair",
    )
    need(
        a["status"] == "V27_WRITES_01_COMPLETE" and b["status"] == "V27_X2_PATH_01_COMPLETE",
        "status pair",
    )
    before, after = overlap(old, 60928), overlap(new, 72448)
    need(len(before) == 4480 and before.keys() == after.keys(), "overlap keys")
    counts = Counter()
    for key, r in before.items():
        agree(r, after[key])
        route, kind, site, depth, *_ = key
        role = kind if kind in ("clean", "self") else "edge"
        counts[f"{route}/{site}{depth}/{role}"] += 1
    expected = {
        f"{route}/{s}/{role}": n
        for route in ("inline", "workspace")
        for s in ("clean0", *REPEAT)
        for role, n in ((("clean", 192),) if s == "clean0" else (("self", 192), ("edge", 320)))
    }
    need(counts == expected, "overlap census")
    return dict(
        old=HISTORY,
        new=terminal,
        matched=len(before),
        cells=dict(counts),
        fields=[*KEY, *VALUES],
        clean_state_names=sorted(COMMON),
        clean_state_matches=384 * len(COMMON),
        pulse_matches=4096,
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("--writes", type=Path, required=True)
    arg.add_argument("--path", type=Path, required=True)
    arg.add_argument("--terminal", required=True)
    arg.add_argument("--out", type=Path, required=True)
    args = arg.parse_args()
    data = check(args.writes, args.path, args.terminal)
    with args.out.open("x", encoding="utf-8") as out:
        out.write(json.dumps(data, sort_keys=True, indent=2) + "\n")
    print(data["matched"], "recurring decisions and", data["clean_state_matches"], "state matches")
