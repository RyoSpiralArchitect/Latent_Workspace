"""Count paired behavioral effects in the published card records; not a runtime audit."""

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


def main():
    folder = ROOT / "v27_matched_swap01_20261217" / "public"
    pin = "cbd7cb5d324ce51af449f5e4d169fe8e95387d0aefa78a924856109c3d373b66"
    receipt = json.loads(pinned(folder / "FINISHED.json", pin))
    pinned(folder / "BODY.json", receipt["files"]["BODY.json"]["sha256"])
    payload = pinned(folder / "PULSES.jsonl", receipt["files"]["PULSES.jsonl"]["sha256"])
    for key, counts in sorted(tally(payload).items()):
        print(*key, dict(counts))


if __name__ == "__main__":
    main()
