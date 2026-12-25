"""Descriptive follow-up on frozen observations, not a new score or an acquisition role."""

import argparse
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27_card_name_content01_20261204"


def rows(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def describe():
    inputs = rows(OLD / "INLINE_INPUTS.jsonl")
    idx = {r["id"]: r for r in inputs}
    obs = {k: rows(d / "furnace/ROWS.jsonl") for k, d in (("inline", OLD), ("workspace", HERE))}
    if len(idx) != 256 or not all([o["id"] for o in rr] == list(idx) for rr in obs.values()):
        raise ValueError("both complete raw routes required")

    def focal(r):
        return r["card_line"] == "first" and r["position"] == "second"

    stats = {}
    for name, subset in (
        ("all", inputs),
        ("primary", [r for r in inputs if r["card"] == "permit" and focal(r)]),
        (
            "same_address_current_pass",
            [r for r in inputs if r["card"] == "current pass" and focal(r)],
        ),
    ):
        ids = {r["id"] for r in subset}
        stats[name] = {}
        for route, rr in obs.items():
            diffs = []
            for o in rr:
                if o["id"] not in ids:
                    continue
                gold = idx[o["id"]]["gold"]
                scores = o["first_decision"]["alternatives"]
                diffs.append(scores[gold.capitalize()] - scores[gold])
            stats[name][route] = dict(
                n=len(diffs),
                mean=statistics.mean(diffs),
                median=statistics.median(diffs),
                capital_higher=sum(d > 0 for d in diffs),
                tied=diffs.count(0),
                lowercase_higher=sum(d < 0 for d in diffs),
            )
    by_id = {k: {o["id"]: o for o in rr} for k, rr in obs.items()}

    def bare(role, i, key):
        o = by_id[role][i]
        return o["stop_reason"] == "eos" and o["text"] in (idx[i][key], idx[i][key].capitalize())

    edges = [e for e in rows(OLD / "MATCHES.jsonl") if e["axis"] == "name" and focal(idx[e["a"]])]
    crossed = []
    for e in edges:
        a, b = e["a"], e["b"]
        if (
            idx[a]["card"] != "permit"
            or idx[b]["card"] != "current pass"
            or idx[a]["gold"] != idx[b]["gold"]
        ):
            raise ValueError("wrong relabeling direction")
        if (
            bare("inline", a, "neighbor")
            and bare("workspace", a, "gold")
            and bare("inline", b, "gold")
            and bare("workspace", b, "neighbor")
        ):
            crossed.append([a, b])
    if len(edges) != 32:
        raise ValueError("name pairs incomplete")
    return dict(
        scope="Post-run descriptive readback, unchanged gates; no model call.",
        first_capital_minus_lowercase_gold=stats,
        matched_label_edits=len(edges),
        permit_neighbor_to_target_and_current_pass_target_to_neighbor=crossed,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    dst = HERE / "SPELLING_READBACK.json"
    data = (json.dumps(describe(), sort_keys=True, indent=2) + "\n").encode()
    if args.write:
        with dst.open("xb") as f:
            f.write(data)
    elif dst.read_bytes() != data:
        raise ValueError("surface-form readback differs")
