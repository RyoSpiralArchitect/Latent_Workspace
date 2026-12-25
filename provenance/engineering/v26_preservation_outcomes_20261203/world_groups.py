"""Replay exact twin-group counts from both pinned closed-role literal reports, offline."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import read_role as r

HERE = Path(__file__).resolve().parent
PINS = {
    "A": "1ebff11d9bc15f22269222c634f1975dc98a5af5d580ac932befbc7a7baa4613",
    "B": "2d0acc8bac49ec8185fe3132f584c4010f4e1a3e4c4dec1e51cd87b16cc693ed",
}
SOURCES = ("original", "A", "B")
ROUTES = ("latent", "inline")
ANSWERABLE, BOUNDARY = ("affected", "unaffected"), ("absent", "unrelated")
CELLS = {(m, s) for m in ANSWERABLE for s in (0, 1)} | {(m, 0) for m in BOUNDARY}
norm = r.stage.pre.ev.normalized_answer  # the runner's original exact-match normalization
check = r.assertion


def count(pairs_a, pairs_b):
    def worlds(pairs):
        return [
            {"id": p["matched_key"][0], "route": p["matched_key"][1], "row": p}
            for p in pairs
            if p["panel"] == "worlds.jsonl"
        ]

    groups = {route: defaultdict(dict) for route in ROUTES}
    strata, contexts = {}, {}
    for (ident, route), left, right in r.join(
        worlds(pairs_a), worlds(pairs_b), ("id", "route"), 192
    ):
        a, b = left["row"], right["row"]
        ctx = a["context"]
        check(a["base"] == b["base"] and ctx == b["context"], "original or context differs")
        g, m, s = ctx["group_id"], ctx["mode"], ctx["side"]
        check(route in ROUTES and (m, s) in CELLS and ident == f"{g}/s{s}/{m}", "unexpected cell")
        check(
            strata.setdefault(g, (ctx["split"], ctx["family"])) == (ctx["split"], ctx["family"]),
            "group stratum differs",
        )
        check(contexts.setdefault(ident, ctx) == ctx, "world context differs between routes")
        check(ctx["aliases"] == ([f"{g}/s1/{m}"] if m in BOUNDARY else []), "control aliases")
        target = norm(ctx["target"])
        check((target == "not specified") == (m in BOUNDARY), "answerability target")
        flags = []
        for row in (a["base"], a["trained"], b["trained"]):
            answer = norm(row["text"])
            check(row["exact_match"] is (answer == target), "normalized exact-match drift")
            flags.append((row["exact_match"], answer == "not specified"))
        groups[route][g][m, s] = (target, flags)
    check(len(strata) == 16 and len(contexts) == 96, "complete world group population")
    counts = {}
    for route, by_group in groups.items():
        check(by_group.keys() == strata.keys(), "same groups on both routes")
        table = defaultdict(Counter)
        for cells in by_group.values():
            check(cells.keys() == CELLS, "six distinct cells per group")
            for m in ANSWERABLE:
                check((cells[m, 0][0] != cells[m, 1][0]) == (m == "affected"), "twin targets")
            for idx, source in enumerate(SOURCES):
                for label, modes in (
                    ("affected_both", ("affected",)),
                    ("unaffected_both", ("unaffected",)),
                    ("all_four_answerable", ANSWERABLE),
                    ("both_distinct_abstain", BOUNDARY),
                    ("all_six_distinct", ANSWERABLE + BOUNDARY),
                ):
                    hits = [flags[idx][0] for (m, _), (_, flags) in cells.items() if m in modes]
                    table[label][source] += all(hits)
                    if idx == 0:
                        table[label]["of"] += 1
                for (m, _), (_, flags) in cells.items():
                    hit, abstain = flags[idx]
                    labels = (
                        [(m + "_rows", hit), ("abstain_target_exact", hit)]
                        if m in BOUNDARY
                        else [
                            (m + "_rows", hit),
                            ("answerable_exact", hit),
                            ("false_exact_abstain_on_answerable", abstain),
                        ]
                    )
                    for label, value in labels:
                        table[label][source] += value
                        if idx == 0:
                            table[label]["of"] += 1
        counts[route] = table
    return dict(
        scope="CLOSED_COMPARISON_WORLD_GROUPS_DESCRIPTIVE_NOT_G0",
        literal_pairs_sha256=PINS,
        groups_by_split=dict(Counter(split for split, _ in strata.values())),
        groups_per_route=16,
        distinct_rows_per_group_per_route=6,
        routes=counts,
        interpretation="Affected twins change target; unaffected twins preserve it. "
        "Absent/unrelated each generate only once per group per route; the other side is an alias. "
        "Abstention means normalized exact 'Not specified', not a semantic refusal.",
    )


def replay(reports):
    return count(
        *(
            r.bound.rows(
                r.bound.checked_file(reports / f"comparison_{arm}" / "LITERAL_PAIRS.jsonl", pin)
            )
            for arm, pin in PINS.items()
        )
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--reports", type=Path, default=HERE / "reports", help="Closed literal reports"
    )
    cli.add_argument("--out", type=Path, help="Write an exclusive new JSON file; default: stdout")
    args = cli.parse_args()
    result = replay(args.reports)
    if args.out:
        r.stage.ex.write_new(args.out, result)
    else:
        print(json.dumps(result, sort_keys=True, indent=2))
