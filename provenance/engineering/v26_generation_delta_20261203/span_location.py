"""Exploratory span-boundary checks; never replace or relax the registered score."""

import argparse
import gzip
import json
import re
from collections import Counter

from replay import HERE, ROOT, ROUTES, analyze, keep, need, nm, records


def locate(row, golds):
    words = nm.squad_normalize(row["answer"]).split()
    spans = set()
    for gold in golds:
        g = nm.squad_normalize(gold).split()
        for i in range(len(words) - len(g) + 1):
            if words[i : i + len(g)] == g:
                spans.add((i, i + len(g)))
    need(bool(spans) == bool(row["contains"]), "whole-word containment")
    need(((0, len(words)) in spans) == bool(row["exact"]), "whole-span equality")
    if row["exact"]:
        return "exact"
    if not spans:
        return "missing"
    # Distinct occurrences or annotator aliases may touch opposite boundaries.
    left = any(s == 0 for s, _ in spans)
    right = any(e == len(words) for _, e in spans)
    if left and right:
        return "either_boundary_via_different_occurrences_or_aliases"
    return "start" if left else "end" if right else "interior_only"


def audit(arm):
    result = analyze(arm)
    need(
        result == json.loads((HERE / f"RESULT_{arm}.json").read_bytes()),
        "source-bound paired replay",
    )
    root = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
    data = json.loads(gzip.decompress((HERE / "PHASE_A_MAIN_INPUTS.json.gz").read_bytes()))
    gold = {r["id"]: r["golds"] for r in data["squad"]}
    base = [(root / p / "cells.jsonl.gz") for p in ("squad_right", "squad_wrong")]
    result2 = {}
    for name, paths in (("base", base), ("trained", [HERE / f"MAIN_{arm}.jsonl.gz"])):
        full = [r for p in paths for r in records(gzip.decompress(p.read_bytes()))]
        for route in ROUTES:
            rows = [r for r in full if r["route"] == route and r["cut"] in (None, result["cut"])]
            tally = Counter(locate(r, gold[r["id"]]) for r in rows)
            need(sum(tally.values()) == 1000, "complete route")
            pref = re.compile(r"^answer\s*:\s*", re.I)

            def count(predicate):
                return sum(bool(predicate(r, gold[r["id"]])) for r in rows)

            result2.setdefault(name, {})[route] = dict(
                span_location=dict(sorted(tally.items())),
                literal_answer_prefix=count(lambda r, g: pref.match(r["answer"])),
                nonexact_becomes_exact_removing_answer_prefix=count(
                    lambda r, g: not r["exact"] and nm.squad_exact(pref.sub("", r["answer"]), g)
                ),
                nonexact_but_any_other_line_exact=count(
                    lambda r, g: (
                        not r["exact"]
                        and any(nm.squad_exact(line, g) for line in r["text"].splitlines())
                    )
                ),
                absent_first_line_but_present_anywhere=count(
                    lambda r, g: not r["contains"] and nm.squad_contains(r["text"], g)
                ),
            )
    return dict(uncompressed_trained_sha256=result["trained_uncompressed_sha256"], by_model=result2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("arm", choices=("A", "B"))
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(audit(args.arm), indent=2, sort_keys=True) + "\n").encode()
    path = HERE / f"SPAN_{args.arm}.json"
    if args.record:
        keep(path, data)
    else:
        need(path.read_bytes() == data, "span replay")
    print(path.name, "verified")
