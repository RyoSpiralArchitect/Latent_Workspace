"""Count paired behavioral effects in the published card records; not a runtime audit."""

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "provenance/engineering"
PANEL = ROOT / "v27_card_overlap01_20261217" / "INLINE.jsonl"


def pinned(file, digest):
    raw = file.read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"unexpected bytes: {file.name}")
    return raw


def panel():
    data = pinned(PANEL, "29cdfdf7bcd196ae19bc44f197eaef0e59ff23cb73c68d0b3984f98341c3a425")
    return {r["id"]: r for r in map(json.loads, data.splitlines())}


def tally(data, *, per_cohort=False):
    """A = no overlap, B = target repeated. Both directions, fixed first-line cells."""
    meta = panel()
    clean = {}
    stats = defaultdict(Counter)
    for row in map(json.loads, data.splitlines()):
        route, r, d = row["route"], row["recipient"], row["donor"]
        item = meta[r]
        hit = row["stop_reason"] == "eos" and row["text"].lower() == item["gold"]
        if row["kind"] == "clean":
            clean[route, r] = hit
            continue
        edge = {"workspace": "pass.gold", "inline": "permit.gold"}[route]
        if row["kind"] != edge or item["line"] != 1:
            continue
        site = f"{row.get('site', 'R')}{row['depth']}"
        cohort = row["cohort"] if per_cohort else "all"
        cell = stats[route, cohort, site]
        if item["overlap"] == "gold":
            cell["pairs"] += 1
        if clean[route, r] and clean[route, d]:
            cell["control"] += 1
            cell["collateral"] += not hit
        elif item["overlap"] == "gold" and clean[route, d]:
            cell["loss"] += 1
            cell["repair"] += hit
        elif item["overlap"] == "none" and clean[route, r]:
            cell["break"] += not hit
            cell["to_neighbor"] += (
                row["stop_reason"] == "eos" and row["text"].lower() == item["neighbor"]
            )
    return stats


def focal(raw):
    """Use the exact input line, route, name and edit. Never filter by correctness."""
    meta = panel()
    for line in raw.splitlines(keepends=True):
        row = json.loads(line)
        item = meta[row["recipient"]]
        card = "current pass" if row["route"] == "workspace" else "permit"
        if (
            item["line"] == 1
            and item["card"] == card
            and item["overlap"] in ("none", "gold")
            and row["kind"] in ("clean", "pass.gold", "permit.gold")
        ):
            yield line


EXTRACTS = {
    "path": (
        "v27_x2_path01_20261219",
        "08f341d05ae392f7f3604eb4b32c9eb45f9371cba5b0aaf46f4eb2f9376a3439",
        "21b64a401bb14691ad6477008bb32f09d64f306feb9f741d4cb74e9695d4ccaa",
    ),
    "writes": (
        "v27_writes01_20261218",
        "3e1af4a9e705b91747e60965268403b5bd75aaea138a22bdb6e62be4ae40b2bc",
        "dcc8754dc71b75eae959720c5c1569af397dfa9815f3edf2867cb3b8caeea1bf",
    ),
}


def extract(name, raw=None):
    subdir, terminal, digest = EXTRACTS[name]
    folder = ROOT / subdir / "public"
    receipt = json.loads(pinned(folder / "FINISHED.json", terminal))
    pinned(folder / "BODY.json", receipt["files"]["BODY.json"]["sha256"])
    payload = pinned(folder / "FOCAL.jsonl", digest)
    if raw is not None:
        full = pinned(raw, receipt["files"]["PULSES.jsonl"]["sha256"])
        if b"".join(focal(full)) != payload:
            raise ValueError("raw projection mismatch")
    return payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study", choices=("swap", *EXTRACTS), nargs="?", default="swap")
    parser.add_argument(
        "--raw", type=Path, help="optional complete private pulse file for an extract"
    )
    args = parser.parse_args()
    if args.study in EXTRACTS:
        counts_by_cell = tally(extract(args.study, args.raw), per_cohort=args.study == "writes")
        for key, counts in sorted(counts_by_cell.items()):
            print(*key, dict(counts))
        return
    if args.raw is not None:
        parser.error("swap already publishes all pulses")
    folder = ROOT / "v27_matched_swap01_20261217" / "public"
    pin = "cbd7cb5d324ce51af449f5e4d169fe8e95387d0aefa78a924856109c3d373b66"
    receipt = json.loads(pinned(folder / "FINISHED.json", pin))
    pinned(folder / "BODY.json", receipt["files"]["BODY.json"]["sha256"])
    payload = pinned(folder / "PULSES.jsonl", receipt["files"]["PULSES.jsonl"]["sha256"])
    for key, counts in sorted(tally(payload).items()):
        print(*key, dict(counts))


if __name__ == "__main__":
    main()
