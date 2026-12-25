"""Offline paired contrasts for Path 01. No data/model dispatch. Run after both replays."""

import argparse
import csv
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_x2_path_panel as panel  # noqa: E402
from check_v27_x2_recurrence import HISTORY, SOURCE, need, sha  # noqa: E402

SITES = tuple(f"{s}{d}" for s, d in panel.SITES)
ORD = tuple(panel.prior.EDGES)
MEASURES = (
    "family",
    "pooled",
    "binding",
    "title",
    "binding_bal",
    "spelling",
    "spelling_bal",
    "first_gold",
    "bare",
    "strict",
)
# An expression names positive and negative terms of the paired intervention contrast.
CONTRASTS = (
    "R16-R15",
    "R17-R16",
    "R19-R17",
    *(item for d in (16, 17) for item in (f"A{d}-AC{d}", f"AM{d}-AC{d}-M{d}", f"R{d}-AM{d}")),
    *(item for d in (16, 17, 19) for item in (f"R{d}-K{d}", f"R{d}-K{d}-I{d}")),
    "A20-I19-V19",
    "A20-V19",
    "A20-I19",
)
FIELDS = ("cohort", "route", "line", "edge")


def margin(row):
    s = row["spelling"]
    n = 2 * row["spelling_bal"] - s
    need(
        row["title"] == row["binding"] + s - n
        and row["family"] == row["binding"] + max(s, 0) - max(n, 0),
        "margin mismatch",
    )
    return row["family"] + (math.log1p(math.exp(-abs(s))) - math.log1p(math.exp(-abs(n))))


def edge(x):
    kind = x["kind"]
    if kind == "slot":
        return x["other_slot"] == 1, f"slot:{x['card']}:{x['overlap']}"
    if kind == "owner":
        return x["cohort"] in ("return", "slot"), f"owner:{x['card']}:{x['overlap']}"
    need(kind in ORD, "edge kind")
    return (x["card"] == "current pass" if kind == "name" else x["overlap"] == "none"), kind


def cell(x, kind):
    # For slot-only swaps, keep the owner bit, orient by real slot, not layout.
    corner = x["cohort"]
    if x["kind"] == "slot":
        corner = panel.CORNERS[panel.CORNERS.index(corner) & 1]
    return corner, x["route"], x["line"], kind


def expected_operations():
    rows = {r["id"]: r for r in map(json.loads, panel.panel.INLINE.read_bytes().splitlines())}
    for group in panel.groups(dict.fromkeys(panel.prior.ROUTES, rows)):
        for op in panel.operations():
            yield panel.condition(group, op)


def pack(records):
    need(len(records) == panel.COUNT, "record budget")
    clean, events = {}, {}
    for i, (x, spec) in enumerate(zip(records, expected_operations(), strict=True)):
        need(type(x["index"]) is int and x["index"] == i, "sequence")
        need(
            all(type(x[k]) is type(v) and x[k] == v for k, v in spec.items()),
            "ordered operation",
        )
        need(
            all(
                type(x[k]) is int and x[k] in (0, 1)
                for k in ("first_gold", "bare", "strict", "two_tokens")
            )
            and x["strict"] <= x["bare"] <= x["first_gold"],
            "binary grades",
        )
        x["pooled"] = margin(x)
        recipient = x["route"], x["recipient"]
        if x["kind"] == "clean":
            need(recipient not in clean and x["recipient"] == x["donor"], "clean")
            clean[recipient] = x
        else:
            a, b = clean[recipient], clean[x["route"], x["donor"]]
            need(all(a[k] == x[k] == b[k] for k in ("gold", "neighbor", "line")), "aligned colors")
            need(
                all(a[k] == x[k] for k in ("cohort", "other_slot", "owner", "card", "overlap")),
                "aligned condition",
            )

            if x["kind"] == "self":
                need(
                    a is b
                    and all(a[k] == x[k] for k in (*MEASURES, "first", "text", "stop_reason")),
                    "self",
                )
                continue
            z = f"{x['site']}{x['depth']}"
            key = x["route"], z, x["kind"], x["recipient"], x["donor"]
            need(key not in events and a is not b and z in SITES, "event identity")
            events[key] = x
    need(len(clean) == 768 and len(events) == 56320, "decision census")
    grid = defaultdict(lambda: defaultdict(dict))
    for (route, z, e, r, d), x in events.items():
        forward, name = edge(x)
        if not forward:
            continue
        y = events[route, z, e, d, r]
        need(not edge(y)[0], "opposite direction")
        key = cell(x, name)
        anchor = x["gold"], x["neighbor"]
        layer = grid[key][anchor]
        need(z not in layer, "anchor collision")
        layer[z] = clean[route, r], clean[route, d], x, y

    anchors = set(next(iter(grid.values())))
    need(
        len(grid) == 176
        and len(anchors) == 8
        and all(
            g.keys() == anchors and all(v.keys() == set(SITES) for v in g.values())
            for g in grid.values()
        ),
        "balanced grid",
    )
    return clean, grid


def contrast(group, metric, expr):
    """f=A<-B, b=B<-A, each referenced to its own unmodified endpoint."""
    if expr == "clean":
        a, b, _, _ = group["A20"]
        gap = b[metric] - a[metric]
        return gap, -gap, gap
    f = []
    b = []
    for i, site in enumerate(expr.split("-")):
        left, right, x, y = group[site]
        sign = 1 if not i else -1
        f.append(sign * (x[metric] - left[metric]))
        b.append(sign * (y[metric] - right[metric]))
    u, v = math.fsum(f), math.fsum(b)
    return u, v, (u - v) / 2


def stats(values):
    need(len(values) == 8 and all(math.isfinite(v) for v in values), "eight complete pairs")
    return dict(
        mean=fmean(values),
        median=median(values),
        min=min(values),
        max=max(values),
        n_neg=sum(v < 0 for v in values),
        n_zero=values.count(0),
        n_pos=sum(v > 0 for v in values),
    )


def direction(a, x):
    ok = x["bare"]
    return dict(
        before=a["bare"],
        after=ok,
        repair=int(ok > a["bare"]),
        damage=int(ok < a["bare"]),
        first_before=a["first_gold"],
        first_after=x["first_gold"],
        first_changed=int(a["first"] != x["first"]),
        text_changed=int(a["text"] != x["text"]),
        case_only=int(
            a["text"] != x["text"]
            and a["text"].lower() == x["text"].lower()
            and a["two_tokens"]
            and x["two_tokens"]
        ),
        first_repair=int(x["first_gold"] > a["first_gold"]),
        first_damage=int(x["first_gold"] < a["first_gold"]),
        strict_before=a["strict"],
        strict_after=x["strict"],
        strict_repair=int(x["strict"] > a["strict"]),
        strict_damage=int(x["strict"] < a["strict"]),
        ties=int(x["ties"] > 1),
        zero_F=int(x["family"] == 0),
        zero_S=int(x["spelling"] == 0),
        lower_target=int(x["text"] == a["gold"]),
        title_target=int(x["text"] == a["gold"].title()),
        neighbor=int(x["label"] == "neighbor"),
        cap=int(x["stop_reason"] == "length"),
        non_bare=int(x["label"] == "non_bare"),
        other=int(x["label"] == "other_palette"),
    )


def outcomes(a, b, x, y):
    both = a["bare"] and b["bare"]
    lost = a["bare"] and not b["bare"]
    gained = b["bare"] and not a["bare"]
    return dict(
        both_base=int(both),
        both_retained=int(both and x["bare"] and y["bare"]),
        lost=int(lost),
        lost_repaired=int(lost and y["bare"]),
        lost_induced=int(lost and not x["bare"]),
        lost_reciprocal=int(lost and not x["bare"] and y["bare"]),
        gained=int(gained),
        gained_reciprocal=int(gained and x["bare"] and not y["bare"]),
        both_wrong=int(not a["bare"] and not b["bare"]),
        **{
            f"{p}_{k}": v
            for p, start, end in (("f", a, x), ("b", b, y))
            for k, v in direction(start, end).items()
        },
    )


def combine(rows):
    agg = Counter()
    for row in rows:
        agg.update(row)
    return dict(agg)


def keys(key):
    return dict(zip(FIELDS, key, strict=True))


def metrics(grid):
    for key, group in sorted(grid.items()):
        for expr in ("clean", *SITES, *CONTRASTS):
            for metric in MEASURES:
                f, b, t = zip(*(contrast(g, metric, expr) for g in group.values()), strict=True)

                yield dict(
                    **keys(key),
                    term=expr,
                    metric=metric,
                    n=8,
                    f=fmean(f),
                    b=fmean(b),
                    abs_f=fmean(map(abs, f)),
                    abs_b=fmean(map(abs, b)),
                    abs_T=fmean(map(abs, t)),
                    **stats(t),
                )


def behaviors(grid):
    for key, group in sorted(grid.items()):
        for site in SITES:
            yield dict(
                **keys(key),
                site=site,
                n=8,
                **combine(outcomes(*layer[site]) for layer in group.values()),
            )


def pairs(grid):
    for key, group in sorted(grid.items()):
        for (gold, neighbor), layer in sorted(group.items()):
            for site in SITES:
                a, b, x, y = layer[site]
                yield dict(
                    **keys(key),
                    site=site,
                    gold=gold,
                    neighbor=neighbor,
                    owner=a["owner"],
                    slot=a["other_slot"],
                    a=a["recipient"],
                    b=b["recipient"],
                    **{
                        f"{label}_index": row["index"]
                        for label, row in zip("abxy", (a, b, x, y), strict=True)
                    },
                    **{
                        f"{label}_{k}": row[k]
                        for label, row in zip("abxy", (a, b, x, y), strict=True)
                        for k in (
                            "text",
                            "label",
                            "first",
                            "ties",
                            "stop_reason",
                            "family",
                            "spelling",
                            "pooled",
                            "bare",
                            "strict",
                        )
                    },
                    **{
                        f"{metric}_{name}": v
                        for metric in MEASURES
                        for name, v in zip(
                            ("f", "b", "T"), contrast(layer, metric, site), strict=True
                        )
                    },
                )


def crossed(grid):
    for corner in panel.CORNERS:
        for line in (1, 2):
            for level in ("gold", "neighbor"):

                def at(route, card):
                    return grid[corner, route, line, card + "." + level]

                members = [
                    at(route, card)
                    for card in ("pass", "permit")
                    for route in ("inline", "workspace")
                ]
                for expr in ("clean", *SITES, *CONTRASTS):
                    for metric in MEASURES:
                        col = [
                            tuple(contrast(g[k], metric, expr)[2] for k in sorted(g))
                            for g in members
                        ]

                        for name, vals in (
                            ("W-I.pass", [b - a for a, b in zip(*col[:2], strict=True)]),
                            ("W-I.permit", [b - a for a, b in zip(*col[2:], strict=True)]),
                            (
                                "pass-permit.W-I",
                                [(b - a) - (d - c) for a, b, c, d in zip(*col, strict=True)],
                            ),
                        ):
                            yield dict(
                                cohort=corner,
                                line=line,
                                level=level,
                                term=expr,
                                metric=metric,
                                contrast=name,
                                n=8,
                                **stats(vals),
                            )


def write_csv(folder, name, rows, total):
    fn = folder / name
    with fn.open("x", newline="", encoding="utf-8") as stream:
        i = 0
        for i, row in enumerate(rows, 1):
            if i == 1:
                writer = csv.DictWriter(stream, fieldnames=list(row))
                writer.writeheader()
            writer.writerow(row)
    need(i == total, name)
    return dict(n=total, sha256=sha(fn))


def historical_inputs(report, terminal, replay):
    root = Path(__file__).resolve().parents[1]
    evidence = root / "provenance/engineering/v27_x2_design01_20261219/EVIDENCE.json"
    manifest = evidence.read_bytes()
    need(
        hashlib.sha256(manifest).hexdigest()
        == "604492b48fa87527d23278d39fcb99933e7da8bf4b45438edaf2ad28e9665c83",
        "historical evidence",
    )
    pins = json.loads(manifest)["selected_sha256"]
    raw, checks = report.read_bytes(), replay.read_bytes()
    need(
        terminal == pins["furnace/FINISHED.json"]
        and hashlib.sha256(raw).hexdigest() == pins["REPORT.json"]
        and hashlib.sha256(checks).hexdigest() == pins["RECURRENCE.json"],
        "historical replay pins",
    )
    return json.loads(raw), json.loads(checks), pins


def analyze(report, terminal, replay, out):
    data, proof, pins = historical_inputs(report, terminal, replay)
    need(
        proof["old"] == HISTORY and proof["new"] == terminal and proof["matched"] == 4480,
        "recurring measurements",
    )
    need(
        data["terminal"] == terminal
        and data["source"] == SOURCE
        and data["decisions"] == panel.COUNT,
        "official replay",
    )
    need(
        (data["old_gate"], data["winner"], data["non_regression"])
        == ("FAIL", "none", "NOT_ESTABLISHED"),
        "claim ceiling",
    )
    clean, grid = pack(data["records"])
    out.mkdir(exist_ok=False)
    cells = len(grid)
    nmetrics = len(MEASURES) * (1 + len(SITES) + len(CONTRASTS))
    manifest = {
        name: write_csv(out, name, g, n)
        for name, g, n in (
            ("metrics.csv", metrics(grid), cells * nmetrics),
            ("crossed.csv", crossed(grid), 4 * 2 * 2 * 3 * nmetrics),
            ("behavior.csv", behaviors(grid), cells * 20),
            ("pairs.csv", pairs(grid), cells * 20 * 8),
        )
    }
    receipt = dict(
        report=pins["REPORT.json"],
        recurrence=pins["RECURRENCE.json"],
        terminal=terminal,
        source=SOURCE,
        decisions=len(data["records"]),
        clean=len(clean),
        self_checks=sum(x["kind"] == "self" for x in data["records"]),
        cells=cells,
        logical_edits=80,
        layout_controls=96,
        sites=list(SITES),
        files=manifest,
    )
    with (out / "RECEIPT.json").open("x") as f:
        f.write(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    return receipt


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    for key in ("report", "recurrence", "out"):
        arg.add_argument("--" + key, type=Path, required=True)
    arg.add_argument("--terminal", required=True)
    args = arg.parse_args()
    print(json.dumps(analyze(args.report, args.terminal, args.recurrence, args.out)))
