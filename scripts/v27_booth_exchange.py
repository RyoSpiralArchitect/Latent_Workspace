"""Secondary original-only diagnostics, specified during collection. No inference."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_booth_original as a  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402


def lost(reference, candidate):
    need(reference["bare"] and not candidate["bare"], "not a bare loss")
    if not reference["first"]:
        return "reference_other_tokenization"
    if not candidate["first"]:
        return candidate["origin"]
    return a.classify(candidate)


def changes(rows):
    return dict(
        first=a.flow((x["first"], y["first"]) for x, y in rows),
        bare=a.flow((x["bare"], y["bare"]) for x, y in rows),
        lost=dict(Counter(lost(x, y) for x, y in rows if x["bare"] and not y["bare"])),
        gained=dict(Counter(lost(y, x) for x, y in rows if y["bare"] and not x["bare"])),
        after_correct_starts=a.flow(
            (x["bare"], y["bare"]) for x, y in rows if x["first"] and y["first"]
        ),
    )


def pair_pattern(x, y):
    if x["origin"] == y["origin"]:
        if x["origin"] == "target":
            return "follows"
        if x["origin"] != "outside":
            return "always_" + x["origin"]
    if x["origin"] != "outside" and y["origin"] != "outside":
        if {x["origin"], y["origin"]} == {"target", "other_same"}:
            return "constant_ordinal_aligned" if x["first"] else "constant_ordinal_crossed"
        if {x["origin"], y["origin"]} == {"sibling", "other_crossed"}:
            return "constant_wrong_ordinal"
    return "other"


def swap(data):
    matches = []
    for k, q, r in data:
        if r != a.INLINE or q[0] != "composed":
            continue
        f = a.factor_cells(k, q)
        if not f["same_row"]:
            continue
        other = a.panel.flip(k, "link")
        need(not a.factor_cells(other, q)["same_row"], "edge orientation")
        both = []
        for route in a.ROUTES:
            x, y = (data[g, q, route] for g in (k, other))
            need(x["target"] != y["target"], "assignment must change the word")
            controls = [data[idx]["bare"] for g in (k, other) for idx in a.components(g, q, route)]
            both.append(
                dict(
                    aligned=x,
                    crossed=y,
                    pattern=pair_pattern(x, y),
                    controls=all(controls),
                    both_bare=x["bare"] and y["bare"],
                    both_first=x["first"] and y["first"],
                )
            )
        matches.append((f, *both))
    need(len(matches) == 1024, "assignment edge census")
    return matches


def exchange_stats(matches):
    result = dict(n=len(matches))
    for j, route in enumerate(a.ROUTES, 1):
        selected = [e[j] for e in matches]
        result[route] = dict(
            pattern=dict(Counter(x["pattern"] for x in selected)),
            bare=a.flow((x["aligned"]["bare"], x["crossed"]["bare"]) for x in selected),
            aligned_to_crossed=dict(
                Counter(x["aligned"]["origin"] + "/" + x["crossed"]["origin"] for x in selected)
            ),
            both_first=sum(x["both_first"] for x in selected),
            both_bare=sum(x["both_bare"] for x in selected),
            controls=sum(x["controls"] for x in selected),
        )
    result["routes"] = a.flow((i["both_bare"], w["both_bare"]) for _, i, w in matches)
    return result


def describe(data):
    transitions = {}
    for kind in a.panel.KINDS:
        rows = [
            (x, data[k, q, a.WORKSPACE])
            for (k, q, r), x in data.items()
            if r == a.INLINE and q[0] == kind
        ]
        transitions[kind] = dict(
            all=changes(rows),
            unique_first=changes([(x, y) for x, y in rows if x["ties"] == y["ties"] == 1]),
        )
    edges = swap(data)
    eligible = [e for e in edges if e[1]["controls"] and e[2]["controls"]]
    by_scope = {}
    for label, matches in (("all", edges), ("matched_components", eligible)):
        by_scope[label] = dict(
            overall=exchange_stats(matches),
            by_group=a.grouped(matches, lambda e: e[0]["group"], exchange_stats),
            by_name_and_slot=a.grouped(
                matches, lambda e: f"{e[0]['name_row']}{e[0]['ordinal']}", exchange_stats
            ),
            by_title=a.grouped(matches, lambda e: e[0]["title"], exchange_stats),
        )
    return dict(
        transitions=transitions,
        assignments=by_scope,
        direction="inline -> workspace across routes; aligned -> crossed within route",
        scope="secondary; 1024 exchanged composed responses per route, not extra trials",
    )


def build(tokenizer, decisions, digest):
    tasks, labels = a.panel.material(tokenizer)
    rows = a.load_decisions(decisions, tasks, labels, digest)
    stats = dict(decisions_sha256=digest, **describe(rows))
    return (json.dumps(stats, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("tokenizer", "decisions", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--verify-only", action="store_true")
    opts = parser.parse_args()
    blob = build(opts.tokenizer, opts.decisions, opts.sha256)
    if not opts.verify_only:
        with opts.out.open("xb") as dst:
            dst.write(blob)
    need(opts.out.read_bytes() == blob, "secondary readout drift")
    print(sha(blob))
