"""Match physical repeats and reader-clamp controls after Path 01 replay."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_v27_x2_path as tab  # noqa: E402
from check_v27_x2_recurrence import need, sha  # noqa: E402

# Two different 2x2 endpoint experiments, not simultaneous attribution.
# Full, comparison that keeps the early replacement (or earlier context),
# and the isolated induced read (or final input contribution).
BLOCKS = (
    ("R16", "K16", "I16"),
    ("R17", "K17", "I17"),
    ("R19", "K19", "I19"),
    ("A20", "V19", "I19"),
)
MEASURE = ("family", "pooled", "spelling", "first_gold", "bare", "strict")


def by_position(grid):
    result = defaultdict(dict)
    for (corner, route, line, kind), cells in grid.items():
        if kind not in tab.ORD:
            continue
        for anchor, g in cells.items():
            a, b, _, _ = g["R17"]
            # Owner bit, not logical layout. Name and line effects stay separate.
            owner = tab.panel.CORNERS.index(corner) & 1
            key = (f"owner{owner}.slot{a['other_slot']}", route, line, kind)
            need(
                a["owner"] == b["owner"]
                and b["other_slot"] == a["other_slot"]
                and anchor not in result[key],
                "slot layout",
            )
            result[key][anchor] = g
    need(len(result) == 80 and all(len(col) == 8 for col in result.values()), "physical strata")
    return result


def state_data(i):
    return {
        k: i[k]
        for k in (
            "index",
            "text",
            "first",
            "ties",
            "stop_reason",
            "bare",
            "strict",
            "family",
            "spelling",
            "pooled",
            "label",
        )
    }


def physical_cells(layout):
    # Sixteen pairs per cell: two owners sharing each of eight ordered colors.
    cells = defaultdict(dict)
    for (corner, route, line, kind), data in layout.items():
        for anchor, g in data.items():
            a = g["R17"][0]
            k = route, line, kind, a["other_slot"]
            need((anchor, a["owner"]) not in cells[k], "duplicate owner")
            cells[k][anchor, a["owner"]] = g
    need(len(cells) == 40 and all(len(v) == 16 for v in cells.values()), "slot scope")
    for (route, line, kind, slot), v in sorted(cells.items()):
        need(
            v.keys() == cells[(route, line, kind, 3 - slot)].keys(), "same roles at both locations"
        )
        yield dict(route=route, line=line, edge=kind, slot=slot), v


def within(cells):
    for ids, col in physical_cells(cells):
        for site in tab.SITES:
            pairs = [g[site] for g in col.values()]
            n = tab.combine(tab.outcomes(*pair) for pair in pairs)
            wrong_neighbor = sum(
                bool(a["bare"] and b["label"] == "neighbor") for a, b, _, _ in pairs
            )
            positions = dict(
                a_ok=sum(a["bare"] for a, b, x, y in pairs),
                b_ok=sum(b["bare"] for a, b, x, y in pairs),
                newly_neighbor=wrong_neighbor,
                switched=sum(a["text"] != b["text"] for a, b, x, y in pairs),
            )
            summary = {}
            for metric in MEASURE:
                vals = [tab.contrast(g, metric, site) for g in col.values()]
                summary.update(
                    {
                        f"{metric}_{name}": fmean(v)
                        for name, v in zip(("f", "b", "T"), zip(*vals, strict=True), strict=True)
                    }
                )
                summary[metric + "_clean"] = fmean(b[metric] - a[metric] for a, b, x, y in pairs)
                summary[metric + "_neg"] = sum(v[2] < 0 for v in vals)
            yield dict(**ids, site=site, n=len(pairs), **positions, **n, **summary)


def directional(g, site, m):
    a, b, x, y = g[site]
    return x[m] - a[m], y[m] - b[m]


def comparisons(cells):
    for ids, col in physical_cells(cells):
        for full, kept, only in BLOCKS:
            for m in MEASURE:
                values = []
                for g in col.values():
                    d, h, i = (directional(g, k, m) for k in (full, kept, only))
                    for f, k, x in zip(d, h, i, strict=True):
                        values.append((f, k, x))
                yield dict(
                    **ids,
                    full=full,
                    kept=kept,
                    only=only,
                    metric=m,
                    n_directions=len(values),
                    abs_full=fmean(abs(f) for f, k, x in values),
                    abs_kept=fmean(abs(k) for f, k, x in values),
                    abs_only=fmean(abs(x) for f, k, x in values),
                    abs_full_minus_kept=fmean(abs(f - k) for f, k, x in values),
                    abs_full_minus_only=fmean(abs(f - x) for f, k, x in values),
                    abs_interaction=fmean(abs(f - k - x) for f, k, x in values),
                    same_kept=sum(f == k for f, k, x in values),
                    same_only=sum(f == x for f, k, x in values),
                    nonzero=sum(f != 0 for f, k, x in values),
                    nonzero_agree_kept=sum(f * k > 0 for f, k, x in values),
                    nonzero_agree_only=sum(f * x > 0 for f, k, x in values),
                )


def effects(layout):
    cells = list(physical_cells(layout))
    for ids, col in cells:
        if ids["slot"] != 1:
            continue
        mate = next(c for code, c in cells if code == dict(ids, slot=2))
        for term in ("clean", *tab.SITES, *tab.CONTRASTS):
            for m in MEASURE:
                points = []
                for key, g in col.items():
                    left, right = g["A20"][:2]
                    p, q = mate[key]["A20"][:2]
                    need(
                        all(
                            left[k] == p[k] and right[k] == q[k]
                            for k in (
                                "owner",
                                "line",
                                "card",
                                "overlap",
                                "gold",
                                "neighbor",
                                "route",
                            )
                        ),
                        "hold input factors",
                    )
                    points.append(tab.contrast(mate[key], m, term)[2] - tab.contrast(g, m, term)[2])
                yield dict(
                    route=ids["route"],
                    edge=ids["edge"],
                    line=ids["line"],
                    term=term,
                    metric=m,
                    n=len(points),
                    slot2_minus_slot1=fmean(points),
                    n_pos=sum(v > 0 for v in points),
                    n_neg=sum(v < 0 for v in points),
                    n_zero=points.count(0),
                )


def mismatches(layout):
    """Bare changes on B that were *not* present on A, not a discovery sample."""
    for ids, col in physical_cells(layout):
        for g in col.values():
            a, b, _, _ = g["R17"]
            if a["bare"] and not b["bare"]:
                yield dict(
                    **ids,
                    cohort=a["cohort"],
                    a=a["recipient"],
                    b=b["recipient"],
                    gold=a["gold"],
                    neighbor=a["neighbor"],
                    owner=a["owner"],
                    clean_a=state_data(a),
                    clean_b=state_data(b),
                    steps={
                        z: dict(induce=state_data(g[z][2]), repair=state_data(g[z][3]))
                        for z in tab.SITES
                    },
                )


def read(root, terminal):
    folder = root / "tables"
    receipt = json.loads((folder / "RECEIPT.json").read_bytes())
    need(
        receipt["terminal"] == terminal
        and receipt["source"] == tab.SOURCE
        and receipt["report"] == sha(root / "REPORT.json")
        and receipt["recurrence"] == sha(root / "RECURRENCE.json")
        and sha(root / "furnace/FINISHED.json") == terminal,
        "audited report and terminal",
    )
    raw, _, pins = tab.historical_inputs(root / "REPORT.json", terminal, root / "RECURRENCE.json")
    need(sha(folder / "RECEIPT.json") == pins["tables/RECEIPT.json"], "historical tables")
    _, grid = tab.pack(raw["records"])
    physical = by_position(grid)
    out = root / "position"
    out.mkdir(exist_ok=False)
    results = {}
    for name, rows, n in (
        ("responses.csv", within(physical), 40 * 20),
        ("distances.csv", comparisons(physical), 40 * len(BLOCKS) * len(MEASURE)),
        (
            "order_effects.csv",
            effects(physical),
            20 * (len(tab.SITES) + len(tab.CONTRASTS) + 1) * len(MEASURE),
        ),
    ):
        results[name] = tab.write_csv(out, name, rows, n)
    loss = list(mismatches(physical))
    with (out / "lost.jsonl").open("x") as stream:
        for row in loss:
            stream.write(json.dumps(row, sort_keys=True, allow_nan=False) + "\n")
    results["lost.jsonl"] = dict(n=len(loss), sha256=sha(out / "lost.jsonl"))
    with (out / "RECEIPT.json").open("x") as stream:
        stream.write(
            json.dumps(
                dict(files=results, terminal=terminal, report=receipt["report"]),
                sort_keys=True,
                indent=2,
            )
            + "\n"
        )
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True)
    p.add_argument("--terminal", required=True)
    args = p.parse_args()
    print(json.dumps(read(args.root, args.terminal)))
