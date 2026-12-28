"""Matched contrasts on complete original Booth-01 replies, never an FT admission."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_booth_endpoints as endpoints  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

ROUTES = panel.ROUTES
INLINE, WORKSPACE = ROUTES
WORD = ("direct", "composed")
METRICS = ("first", "bare", "exact", "canonical")


def flow(pairs):
    """Boolean reference -> comparison with both transitions, not just the net."""
    counts = Counter("11" if a and b else "10" if a else "01" if b else "00" for a, b in pairs)
    return dict(
        n=sum(counts.values()),
        both=counts["11"],
        neither=counts["00"],
        loss=counts["10"],
        gain=counts["01"],
        reference=counts["11"] + counts["10"],
        comparison=counts["11"] + counts["01"],
    )


def factor_cells(k, q):
    group, link, tag, names, facts, _, _, _, title = k
    kind, i, pos = q
    booth = i if kind == "direct" else i ^ link
    visitor = booth ^ link
    name_row, fact_row = visitor ^ names, booth ^ tag ^ facts
    return dict(
        group=group,
        assignment=link,
        name_row=name_row,
        fact_row=fact_row,
        same_row=int(name_row == fact_row),
        title=title,
        ordinal=pos,
    )


def components(k, q, route):
    need(q[0] == "composed", "component query")
    _, person, pos = q
    return (k, ("link", person, None), route), (k, ("direct", person ^ k[1], pos), route)


def edge_status(before, after, metric="bare"):
    return str(int(before[metric])) + str(int(after[metric]))


def group(rows, key):
    result = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return dict(result)


def grouped(rows, key, summarize):
    return {str(k): summarize(v) for k, v in sorted(group(rows, key).items())}


def middle(xs):
    return None if not xs else round(median(xs), 8)


def classify(x):
    if x["bare"]:
        return "bare_exact" if x["exact"] else "bare_other_case"
    if x["first"]:
        if x["stop"] == "cap":
            return "first_then_cap"
        if x["text"] in (x["target"].lower() + ".", x["target"].title() + "."):
            return "first_then_period"
        return "first_then_other"
    return x["origin"]


def details(rows):
    return dict(
        n=len(rows),
        bare=sum(x["bare"] for x in rows),
        first=sum(x["first"] for x in rows),
        exact=sum(x["exact"] for x in rows),
        errors_and_hits=dict(Counter(map(classify, rows))),
        first_to_bare=flow((x["first"], x["bare"]) for x in rows),
        immediate_after_target=sum(x["first"] and x["immediate_eos"] for x in rows),
        target_over_peer=sum(x["margin"] > 0 for x in rows),
        positive_margin_not_winner=sum(x["margin"] > 0 and not x["first"] for x in rows),
        median_pair_mass=middle([x["pair_mass"] for x in rows]),
        median_margin=middle([x["margin"] for x in rows]),
        median_case_gap=middle([x["requested_case_gap"] for x in rows]),
        target_above_outside=sum(x["best_vs_outside"] > 0 for x in rows),
        top_ties=sum(x["ties"] > 1 for x in rows),
    )


def ordinal_one(a, b):
    # A pair always addresses one booth on one fixed display.
    need(a["target"] != b["target"], "ordinal collision")
    return dict(
        first_ids=[x["token_ids"][0] for x in (a, b)],
        keys=[a["key"], b["key"]],
        origins=[a["origin"], b["origin"]],
        margins=[x["margin"] for x in (a, b)],
        weaker=min(a["margin"], b["margin"]),
        pair_mass=[a["pair_mass"], b["pair_mass"]],
        both_first=a["first"] and b["first"],
        both_bare=a["bare"] and b["bare"],
    )


def ordinal_summary(pairs):
    return dict(
        n=len(pairs),
        median_weaker=middle([x["weaker"] for x in pairs]),
        both_positive=sum(x["weaker"] > 0 for x in pairs),
        both_first=sum(x["both_first"] for x in pairs),
        both_bare=sum(x["both_bare"] for x in pairs),
        both_positive_miss_first=sum(x["weaker"] > 0 and not x["both_first"] for x in pairs),
        same_id=sum(p["first_ids"][0] == p["first_ids"][1] for p in pairs),
        choices=dict(Counter("/".join(x["origins"]) for x in pairs)),
    )


def joint_tables(data, labels, stratum, kind, metric):
    tables = [
        endpoints.edit_table(
            labels,
            [x for (_, _, view), x in data.items() if view == r],
            route=r,
            kind=kind,
            endpoint=metric,
        )
        for r in ROUTES
    ]
    keys = list(tables[0])
    need(len(keys) == 256 and set(keys) == set(tables[1]) == set(stratum), "same denominator")
    a, b = tables
    opposite = list(map(endpoints.assignment_pairs, tables))

    def status(k, field):
        return a[k][field] == "right", b[k][field] == "right"

    def partition(ks):
        return flow(status(k, "joint") for k in ks)

    def quartet(ks):
        return flow((opposite[0][k] == "right", opposite[1][k] == "right") for k in ks)

    def guarded(direction):
        selected = [
            k
            for k in keys
            if status(k, "target") == direction and status(k, "protected") == (True, True)
        ]
        return dict(
            n=len(selected),
            opposite_joint=partition([panel.flip(k, "link") for k in selected]),
            keys=selected,
        )

    return dict(
        joint=partition(keys),
        protected=flow(status(k, "protected") for k in keys),
        target=flow(status(k, "target") for k in keys),
        protected_gains=guarded((False, True)),
        protected_losses=guarded((True, False)),
        by_group=grouped(keys, lambda k: k[0], partition),
        by_link=grouped(keys, lambda k: k[1], partition),
        by_orders=grouped(keys, lambda k: f"{k[3]}{k[4]}", partition),
        by_controls24=grouped(keys, lambda k: stratum[k], partition),
        both_assignments=quartet(list(opposite[0])),
        both_assignments_by_group=grouped(opposite[0], lambda k: k[0], quartet),
        both_assignments_controls=grouped(
            opposite[0],
            lambda k: int(stratum[k] == stratum[panel.flip(k, "link")] == "right"),
            quartet,
        ),
        link0_to_link1={
            r: flow(
                (t[k]["joint"] == "right", t[panel.flip(k, "link")]["joint"] == "right")
                for k in opposite[0]
            )
            for r, t in zip(ROUTES, tables, strict=True)
        },
    )


def mix(data, kind, route):
    subset = {(k, q): x for (k, q, r), x in data.items() if q[0] == kind and r == route}
    records = []
    for k, q in subset:
        x = subset[k, q]
        f = factor_cells(k, q)
        rec = dict(x, **f)
        if kind == "composed":
            link, direct = [data[t] for t in components(k, q, route)]
            need(direct["target"] == x["target"], "direct counterpart")
            rec.update(
                controls=edge_status(link, direct),
                first_controls=edge_status(link, direct, "first"),
            )
        records.append(rec)
    result = dict(all=details(records), group=grouped(records, lambda x: x["group"], details))
    if kind == "link":
        return result, []
    ordinals = [
        dict(
            factors=k,
            kind=kind,
            route=route,
            subject=i,
            fact_row=factor_cells(k, q)["fact_row"],
            **ordinal_one(x, subset[k, (kind, i, 1)]),
        )
        for (k, q), x in subset.items()
        for i in [q[1]]
        if q[2] == 0
    ]
    need(len(ordinals) == 1024, "paired ordinals")
    result.update(
        ordinal=ordinal_summary(ordinals),
        by_ordinal=grouped(records, lambda x: x["ordinal"], details),
        by_title=grouped(records, lambda x: x["title"], details),
        fact_by_ordinal=grouped(records, lambda x: f"{x['fact_row']}{x['ordinal']}", details),
        rows_by_ordinal=grouped(
            records, lambda x: f"{x['name_row']}{x['fact_row']}{x['ordinal']}", details
        ),
        by_alignment=grouped(records, lambda x: x["same_row"], details),
    )
    if kind == "composed":
        result.update(
            link_and_direct=grouped(records, lambda x: x["controls"], details),
            link_and_direct_first=grouped(records, lambda x: x["first_controls"], details),
            controlled_by_group_order=grouped(
                [x for x in records if x["controls"] == "11"],
                lambda x: f"{x['group']}{x['name_row']}{x['fact_row']}{x['ordinal']}",
                details,
            ),
        )
    return result, ordinals


def contrasts(data, kind):
    """Matched literal keys, no cross-route hash pairing or diagonal contrast."""
    cases = [(k, q) for k, q, r in data if r == INLINE and q[0] == kind]

    def d(ks):
        return {
            m: flow((data[k, q, INLINE][m], data[k, q, WORKSPACE][m]) for k, q in ks)
            for m in METRICS
        }

    report = dict(all=d(cases), by_group=grouped(cases, lambda item: item[0][0], d))
    if kind in WORD:

        def order(item):
            c = factor_cells(*item)
            return f"{c['name_row']}{c['fact_row']}{c['ordinal']}"

        report["by_order"] = grouped(cases, order, d)
        presentations = defaultdict(list)
        for k, q in cases:
            presentations[k[:3] + k[5:], q].append((k, q))
        need(
            len(presentations) == 512 and all(len(g) == 4 for g in presentations.values()),
            "complete four presentations",
        )
        report["all_four"] = {
            m: flow(
                tuple(all(data[k, q, r][m] for k, q in items) for r in ROUTES)
                for items in presentations.values()
            )
            for m in METRICS
        }
    if kind == "composed":

        def controls(k, q, route):
            return all(data[x]["bare"] for x in components(k, q, route))

        report["controls_inline_workspace"] = grouped(
            cases, lambda item: "".join(str(int(controls(*item, r))) for r in ROUTES), d
        )
        report["direct_to_composed"] = {}
        for route in ROUTES:
            report["direct_to_composed"][route] = {
                m: flow(
                    (data[components(k, q, route)[1]][m], data[k, q, route][m]) for k, q in cases
                )
                for m in METRICS
            }
    return report


def fixed_question_edges(tasks, labels, data, route):
    """Edges are not extra observations. Track forward and reverse misses explicitly."""
    by_key = {x["key"]: x for x in data.values()}
    cells = defaultdict(list)
    for axis, name, _place, moves, key, other in panel.edges(tasks, labels, route):
        a, b = by_key[key], by_key[other]
        need((a["target"].lower() != b["target"].lower()) == moves, "edge answer")
        cells[axis, name, moves].append((a, b))

    def stats(rows):
        return dict(
            first=flow((a["first"], b["first"]) for a, b in rows),
            bare=flow((a["bare"], b["bare"]) for a, b in rows),
            same_id=sum(a["token_ids"][0] == b["token_ids"][0] for a, b in rows),
            same_text=sum(a["text"] == b["text"] for a, b in rows),
            same_suffix=sum(a["token_ids"] == b["token_ids"] for a, b in rows),
        )

    need(sum(map(len, cells.values())) == 10 * 2560 + 2048, "entire graph")
    return {
        f"{axis}/{kind}/{'changed' if moves else 'stable'}": stats(rows)
        for (axis, kind, moves), rows in cells.items()
    }


def summary(scored, tasks, labels, strata):
    need(tasks.keys() == scored.keys() == labels.keys(), "whole labelled grid")
    report = dict(views={}, joins={}, contrasts={}, edges={})
    ordinals = []
    for r in ROUTES:
        report["views"][r] = {}
        report["edges"][r] = fixed_question_edges(tasks, labels, scored, r)
        for kind in panel.KINDS:
            cells, pairs = mix(scored, kind, r)
            report["views"][r][kind] = cells
            ordinals.extend(pairs)
    for kind in panel.KINDS:
        report["contrasts"][kind] = contrasts(scored, kind)
    for kind in WORD:
        report["joins"][kind] = {
            ep: joint_tables(scored, labels, strata, kind, ep) for ep in METRICS
        }
    return report, ordinals


def load_decisions(path, tasks, labels, pin):
    data = path.read_bytes()
    need(sha(data) == pin, "decision table hash")
    index = {t["key"]: idx for idx, t in tasks.items()}
    rows = {}
    for line in data.splitlines():
        x = json.loads(line)
        idx = index[x["key"]]
        k, q, r = idx
        need(
            idx not in rows
            and x["route"] == r
            and encoded(x["factors"]) == encoded(k)
            and encoded(x["question_id"]) == encoded(q)
            and x["target"] == labels[idx]["answer"]
            and all(type(x[m]) is bool for m in METRICS)
            and x["token_ids"][0] == x["winner_set"][0]
            and x["ties"] == len(x["winner_set"])
            and math.isfinite(x["margin"])
            and 0 <= x["pair_mass"] <= 1.00000001,
            "invalid decision or key",
        )
        rows[idx] = x
    need(rows.keys() == tasks.keys(), "missing response")
    return rows


def build(args):
    tasks, labels = panel.material(args.tokenizer)
    scored = load_decisions(args.decisions, tasks, labels, args.sha256)
    strata = endpoints.control_stratum(
        labels, {r: [x for (_, _, v), x in scored.items() if v == r] for r in ROUTES}
    )
    need(
        args.stratum.read_bytes()
        == b"".join(encoded(dict(before=k, controls_24=v)) for k, v in sorted(strata.items())),
        "control stratum must match original",
    )
    result, ordinal = summary(scored, tasks, labels, strata)
    result.update(
        decisions_sha256=args.sha256,
        stratum_sha256=sha(args.stratum.read_bytes()),
        scope="original-only, descriptive, inline -> workspace",
    )
    return {
        "CONTRASTS.json": (
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        ).encode(),
        "ORDINALS.jsonl": b"".join(map(encoded, ordinal)),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("decisions", "stratum", "tokenizer", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--sha256", required=True)
    ap.add_argument("--verify-only", action="store_true")
    options = ap.parse_args()
    files = build(options)
    if not options.verify_only:
        options.out.mkdir(mode=0o700, exist_ok=False)
        for name, data in files.items():
            with (options.out / name).open("xb") as fp:
                fp.write(data)
    need(all((options.out / k).read_bytes() == v for k, v in files.items()), "contrast drift")
    print(json.dumps({k: sha(v) for k, v in files.items()}, sort_keys=True))
