"""Exploratory paired controls after PREFIX01. No model or parameter changes."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_v27_station_prefix as pub  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

a, BITS = pub.a, pub.BITS


def align(rows):
    """Match a single named platform and both questions across the two fact rows."""
    groups = defaultdict(dict)
    for row in rows:
        k = row["log"], row["entity"]
        site = row["site"]
        need(
            site in BITS and site not in groups[k] and int(site[-1]) == row["slot"],
            "unique printed site",
        )
        groups[k][site] = row
    need(
        len(groups) == 64 and all(set(x) == set(BITS) for x in groups.values()),
        "complete platform grid",
    )
    for x in groups.values():
        for slot in "01":
            upper, lower = x["0" + slot], x["1" + slot]
            need(
                all(
                    upper[k] == lower[k]
                    for k in ("question", "target", "original_first", "platform")
                )
                and {upper["fact_flip"], lower["fact_flip"]} == {0, 1},
                "same query, opposite facts",
            )
        for pos in "01":
            first, second = x[pos + "0"], x[pos + "1"]
            need(
                all(first[k] == second[k] for k in ("platform", "original_first", "fact_flip"))
                and first["target"] != second["target"],
                "same platform, distinct words",
            )
    return list(groups.values())


def pattern(x, site, rt):
    return "".join(str(int(x[site][rt][b]["bare"])) for b in BITS)


def outer(grid, rt):
    mask = Counter()
    for x in grid:
        upper = pattern(x, "00", rt) == "1111"
        lower = pattern(x, "11", rt) == "1111"
        mask[
            {
                (False, False): "both_unstable",
                (False, True): "upper_only_unstable",
                (True, False): "lower_only_unstable",
                (True, True): "both_robust",
            }[upper, lower]
        ] += 1

    def subset(items):
        return {
            "n": len(items),
            "bare_patterns": {s: Counter(pattern(x, s, rt) for x in items) for s in BITS},
            "all_sites": sum(all(pattern(x, s, rt) == "1111" for s in BITS) for x in items),
            "four_distinct": sum(x["00"]["distinct"] == 4 for x in items),
        }

    return dict(
        outer_status=mask,
        full=subset(grid),
        lower_second_always_wrong=subset([x for x in grid if pattern(x, "11", rt) == "0000"]),
        upper_first_tracks_destination=subset([x for x in grid if pattern(x, "00", rt) == "1010"]),
        lower_second_missed_old=Counter(
            pattern(x, "11", rt)
            for x in grid
            if all(not x["11"][rt][b]["bare"] for b in ("00", "11"))
        ),
    )


def shifts(grid, rt, top, edge, m):
    left, right = a.EDGES[edge]

    def item(x, b, slot):
        return x[top + slot][rt][b]

    def split(x, b):
        return a.corners.split(item(x, b, "0"), item(x, b, "1"), m)

    moves = [(split(x, left), split(x, right)) for x in grid]
    lost = [x for x in grid if item(x, left, "0")["bare"] and not item(x, right, "0")["bare"]]
    return dict(
        n=len(moves),
        paired={
            k: a.pilot.signs([y[k] - z[k] for z, y in moves]) for k in ("cue", "bias", "weakest")
        },
        cue_down_bias_up=sum(y["cue"] < z["cue"] and y["bias"] > z["bias"] for z, y in moves),
        lost_first=len(lost),
        cue_positive_after_loss=sum(split(x, right)["cue"] > 0 for x in lost),
        loss_matches_other_word=sum(
            not item(x, right, "0")["cap"]
            and item(x, right, "0")["text"].lower() == item(x, right, "1")["desired"]
            for x in lost
        ),
    )


def coupled(rows):
    grid = align(rows)

    def slopes(rt, site, m):
        e = [a.effects(a.values(x[site], rt, m)) for x in grid]
        return {k: a.pilot.signs([y[k] for y in e]) for k in ("D", "N", "D0", "D1")}

    return dict(
        status="EXPLORATORY_AFTER_PREFIX01",
        order=list(BITS),
        outer={rt: outer(grid, rt) for rt in pub.ROUTES},
        ordinal={
            rt: {
                t: {
                    e: {m: shifts(grid, rt, t, e, m) for m in ("F", "G")}
                    for e in ("D0", "D1", "fresh", "old")
                }
                for t in "01"
            }
            for rt in pub.ROUTES
        },
        signs={
            rt: {
                s: {m: slopes(rt, s, m) for m in ("bare", "F", "G", "p_target", "p_neighbor")}
                for s in BITS
            }
            for rt in pub.ROUTES
        },
    )


def products(tokenizer):
    first = (pub.SITE / "FIRST_METRICS.jsonl").read_bytes()
    rows = pub.assemble(tokenizer, pub.SITE, first)
    return a.pilot.pretty(coupled(rows))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    data = products(args.tokenizer)
    file = pub.SITE / "COUPLED.json"
    if not args.verify_only:
        with file.open("xb") as f:
            f.write(data)
    need(file.read_bytes() == data, "paired platform drift")
    print(json.dumps({file.name: sha(data)}))
