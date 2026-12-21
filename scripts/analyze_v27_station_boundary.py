"""Physical gap pairs and matched destination controls; never call a model."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_prefix as px  # noqa: E402
import read_v27_station_boundary as reader  # noqa: E402
import v27_station_boundary_inputs as inp  # noqa: E402
import v27_station_prefix_pairs as paired  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

SOURCE = "4c7d586bce38c46893772360e490dbd35c529c2a"
protocol = inp.protocol
BITS, ROUTES, FLAGS = px.BITS, px.ROUTES, px.METRICS
METRICS = (*FLAGS, *px.SCORES)
A, B = inp.GAPS
stat = px.pilot.signs


def align(units, labels, obs):
    need(obs.keys() == labels.keys() and len(obs) == 4096, "entire new census")
    rows = {}
    seen = set()
    for gap in (A, B):
        keys = [k for u in units[gap] for k in u["keys"].values()]
        need(
            len(keys) == len(set(keys)) == 2048 and not seen.intersection(keys),
            "disjoint gap grids",
        )
        seen.update(keys)
        rows[gap] = px.data(units[gap], {k: labels[k] for k in keys}, {k: obs[k] for k in keys})
    need(seen == obs.keys(), "all keys covered")
    out = []
    for lrow, rrow in zip(rows[A], rows[B], strict=True):
        item = {k: v for k, v in lrow.items() if k not in ROUTES}
        need(
            item == {k: v for k, v in rrow.items() if k not in ROUTES},
            "unchanged facts, question and physical orientation",
        )
        out.append(
            dict(item, **{t: {b: {A: lrow[t][b], B: rrow[t][b]} for b in BITS} for t in ROUTES})
        )
    paired.align(out)
    return out


def effect(y):
    """Second destination minus first, after taking B minus A inside each pair."""
    need(
        set(y) == set(BITS)
        and all(set(z) == {A, B} and all(math.isfinite(v) for v in z.values()) for z in y.values()),
        "complete gap square",
    )
    delta = {b: y[b][B] - y[b][A] for b in BITS}
    d = {n: delta[n + "1"] - delta[n + "0"] for n in "01"}
    return dict(**delta, N0=d["0"], N1=d["1"], avg=(d["0"] + d["1"]) / 2)


def summarize_effects(samples, field):
    """Pair within item before any averaging; never pool the two numbers as IID."""
    by = {}
    for rt in ROUTES:
        by[rt] = [
            effect({b: {g: row[rt][b][g][field] for g in (A, B)} for b in BITS}) for row in samples
        ]
    by["workspace_minus_inline"] = [
        {k: w[k] - i[k] for k in w} for i, w in zip(by["inline"], by["workspace"], strict=True)
    ]
    return {rt: {k: stat([v[k] for v in items]) for k in items[0]} for rt, items in by.items()}


def cell(group, rt, nd):
    pairs = [(r[rt][nd][A], r[rt][nd][B]) for r in group]

    def part(i):
        col = [v[i] for v in pairs]
        matches = Counter()
        for row, x in zip(group, col, strict=True):
            hit = "".join(
                k for k, w in row["words"].items() if not x["cap"] and x["text"] in (w, w.title())
            )
            need(
                x["bare"] == ("T" in hit) and x["neighbor"] == row["words"]["N"],
                "target spelling and sibling",
            )
            matches[hit or "other"] += 1
        return dict(
            n=len(col),
            **{k: sum(x[k] for x in col) for k in (*FLAGS, "cap")},
            **{m: mean(x[m] for x in col) for m in px.SCORES},
            ties=sum(x["ties"] > 1 for x in col),
            sources=matches,
            extra=sum(x["first"] and not x["bare"] for x in col),
        )

    return {A: part(0), B: part(1), "edges": {k: px.pilot.transitions(pairs, k) for k in FLAGS}}


def ordinal(grid, top):
    """Align the two requests on a named platform at each layout."""
    which = []
    for x in grid:
        row = {}
        for rt in ROUTES:
            row[rt] = {}
            for b in BITS:
                row[rt][b] = {}
                for gap in (A, B):
                    u, v = [x[top + s][rt][b][gap] for s in "01"]
                    d = dict(
                        first=u["bare"],
                        second=v["bare"],
                        both=u["bare"] and v["bare"],
                        repeats_second=v["bare"]
                        and not u["cap"]
                        and u["text"].lower() == v["desired"],
                        repeats_first=u["bare"]
                        and not v["cap"]
                        and v["text"].lower() == u["desired"],
                    )
                    for m in ("F", "G"):
                        d.update({m + "_" + k: z for k, z in px.corners.split(u, v, m).items()})
                    row[rt][b][gap] = d
        which.append(row)

    def counts(rt, b):
        p = [x[rt][b] for x in which]

        def summary(g):
            return {
                k: (sum if type(v) is bool else mean)(d[g][k] for d in p)
                for k, v in p[0][g].items()
            }

        codes = Counter(
            "".join(str(int(d[g][k])) for g in (A, B) for k in ("first", "second")) for d in p
        )
        return {
            A: summary(A),
            B: summary(B),
            "two_words_A_then_B": codes,
            "first_repaired_second_kept": codes["0111"],
            "second_repaired_first_kept": codes["1011"],
            "first_lost_second_kept": codes["1101"],
            "second_lost_first_kept": codes["1110"],
        }

    return dict(
        cells={rt: {b: counts(rt, b) for b in BITS} for rt in ROUTES},
        effects={
            m: summarize_effects(which, m)
            for m in ("both", "F_cue", "F_bias", "F_weakest", "G_cue", "G_bias", "G_weakest")
        },
    )


def subsets(group):
    out = defaultdict(list)
    for r in group:
        out["id" + str(r["frame"])].append(r)
        out["distinct" + str(r["distinct"])].append(r)
        if all(r[rt][b][gap]["ties"] == 1 for rt in ROUTES for b in BITS for gap in (A, B)):
            out["joint_untied"].append(r)

    def count(sub, rt):
        return {b: [sum(r[rt][b][g]["bare"] for r in sub) for g in (A, B)] for b in BITS}

    return {k: dict(n=len(val), **{rt: count(val, rt) for rt in ROUTES}) for k, val in out.items()}


def stable(rows, rt):
    def pick(gaps):
        # Reuse the prefix reader, keeping each of the two ordinals, ND and rows.
        material = []
        for row in rows:
            d = {k: v for k, v in row.items() if k not in ROUTES}
            material.append(
                dict(
                    d,
                    **{
                        rt: {
                            b: {m: all(row[rt][b][g][m] for g in gaps) for m in FLAGS}
                            | {"desired": row["target"]}
                            for b in BITS
                        }
                    },
                )
            )
        return px.stability(material, rt)["all"]

    return {A: pick([A]), B: pick([B]), "both": pick([A, B])}


def summarize(rows):
    grid = paired.align(rows)
    sites = {}
    for site in BITS:
        group = [x[site] for x in grid]
        sites[site] = dict(
            cells={rt: {b: cell(group, rt, b) for b in BITS} for rt in ROUTES},
            effects={k: summarize_effects(group, k) for k in METRICS},
            strata=subsets(group),
            patterns={
                rt: Counter(
                    "".join(str(int(r[rt][b][g]["bare"])) for g in (A, B) for b in BITS)
                    for r in group
                )
                for rt in ROUTES
            },
        )
    return dict(
        status="BOUNDARY01_ORIGINAL_ONLY_DEVELOPMENT",
        gaps=[A, B],
        prefix_order=list(BITS),
        observed=4096,
        reused=0,
        missing=0,
        updates=0,
        sites=sites,
        ordinal={top: ordinal(grid, top) for top in "01"},
        stable={rt: stable(rows, rt) for rt in ROUTES},
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def analyze(args):
    root = args.run

    def read(name):
        return json.loads((root / name).read_bytes())

    tok = inp.st.tokenizer(args.tokenizer)
    units, labels, tasks, matches = inp.build(args.tokenizer)
    need(
        (root / "proposal/offline_only/matches.jsonl").read_bytes()
        == b"".join(map(encoded, matches))
        and (root / "proposal/offline_only/answers.jsonl").read_bytes() == inp.st.pack(labels),
        "identical offline matching keys",
    )
    receipts = root / "furnace"
    start = read("furnace/STARTED.json")
    need(
        sha((receipts / "FINISHED.json").read_bytes()) == args.terminal
        and read("exit.json")["exit"] == 0,
        "closed session",
    )
    need(
        read("furnace/FINISHED.json")
        == dict(
            status=protocol.STATUS,
            source=SOURCE,
            tree=px.native.g.git("rev-parse", SOURCE + "^{tree}"),
            completed=4096,
            updates=0,
            files=px.native.g.manifest(receipts),
            **protocol.lineage(),
        )
        and start["source"] == SOURCE
        and start["no_retry"]
        and start["cut"] == 4
        and start["policy"] == protocol.pilot.POLICY
        and start["window"] == sha((root / "admit.json").read_bytes()),
        "exact manifest and policy",
    )
    events = px.native.shared.rows(receipts / "PULSES.jsonl")
    phases, proof = reader.replay_boundary(
        protocol.parent(root / "proposal/prompts", tok), events, tok
    )
    check = read("replay/READBACK.json")
    need(
        check["terminal"] == args.terminal
        and check["source"] == SOURCE
        and check["forwards"] == len(phases)
        and all(check[k] == v for k, v in proof.items())
        and proof["first_dtypes"] == {"torch.bfloat16": 4096}
        and proof["complete_by_route"] == protocol.lineage()["planned"]
        and proof["replies_sha256"] == sha((root / "replay/REPLIES.jsonl").read_bytes()),
        "native replay required",
    )
    view = {rt: [k for k in tasks if tasks[k]["route"] == rt] for rt in ROUTES}
    obs = px.prior.ledger(
        [view], labels, [px.native.answer(x) for x in events], tok, px.prior.score.index(events)
    )
    rows = align(units, labels, obs)
    report = summarize(rows)
    report.update(source=SOURCE, terminal=args.terminal)
    return {"JOINED.jsonl": b"".join(map(encoded, rows)), "REPORT.json": px.pilot.pretty(report)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tokenizer", "run", "out"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--terminal", required=True)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    results = analyze(args)
    px.prior.save(args.out, results, args.verify_only)
    print(json.dumps({k: sha(v) for k, v in results.items()}, sort_keys=True))
