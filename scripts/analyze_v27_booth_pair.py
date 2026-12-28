"""Cross frozen Booth-01 bodies and routes on the same logical keys.

No model calls. Counts are descriptions of overlapping development presentations,
not independent draws or a pass rule. O alone defines the eligibility strata.
"""

import argparse
import json
import statistics
import sys
from collections import Counter
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_booth_original as a  # noqa: E402
import read_v27_booth_pair as reader  # noqa: E402
import v27_booth_endpoints as endpoints  # noqa: E402
import v27_booth_exchange as exchange  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

BODIES = ("O", "I", "W")
COMPARISONS = (("I", "W"), ("O", "W"), ("O", "I"))
STATES = ("00", "01", "10", "11")
ROUTES = panel.ROUTES
INLINE, WS = ROUTES
BEFORE = tuple(k for k, _, _ in panel.displays() if k[7] == 0)
DOUBLE = tuple(k for k in BEFORE if k[1] == 0)


def both_sides(k):
    return k, panel.flip(k, "edit")


def swap(k):
    return panel.flip(k, "link")


def group(rows, key, f):
    return a.grouped(rows, key, f)


def pretty(data):
    return (json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def by_route(data):
    return {r: [x for (k, q, t), x in data.items() if t == r] for r in ROUTES}


def eligibility(labels, data):
    controls = endpoints.control_stratum(labels, by_route(data))
    need(
        set(controls) == set(BEFORE) and set(controls.values()) <= {"right", "wrong"},
        "control closure",
    )
    return {k: x == "right" for k, x in controls.items()}


def summaries(data, tasks, labels, frozen):
    fixed = {k: "right" if x else "wrong" for k, x in frozen.items()}
    report, ordinal = a.summary(data, tasks, labels, fixed)
    need(len(ordinal) == 4096, "all direct and composed ordinal pairs")
    return dict(**report, secondary=exchange.describe(data))


def validate_compact(path, tokenizer, readback_hash):
    """Bind the two new projections to the externally checked replay."""
    compact = reader.compact
    run = reader.run
    need(run.digest(path / "READBACK.json") == readback_hash, "fixed readback")
    receipt = run.read(path / "READBACK.json")
    files = receipt["files"]
    names = {"FINISHED.json"} | {
        arm + "_" + name
        for arm in reader.ARMS
        for name in (
            "FINISHED.json",
            "BODY_BEFORE.json",
            "BODY.json",
            "STARTED.json",
            "REPLIES.jsonl",
            "DECISIONS.jsonl",
        )
    }
    need(
        set(files) == names and all(run.digest(path / k) == v for k, v in files.items()),
        "compact manifest",
    )
    need(
        receipt["source"] == reader.SOURCE
        and receipt["tree"] == reader.TREE
        and receipt["original"] == run.REFERENCE
        and receipt["terminal"] == files["FINISHED.json"],
        "paired provenance",
    )
    end = run.read(path / "FINISHED.json")
    start = dict(
        source=reader.SOURCE,
        order=list(reader.ARMS),
        planned=20480,
        no_retry=True,
        reference=run.REFERENCE,
        preflight=end["preflight"],
        seal=reader.SEAL,
    )
    reader.ensure(
        end,
        run.pair_end(start, {k: files[k + "_FINISHED.json"] for k in reader.ARMS}),
        "paired end",
    )
    compact.verify(tokenizer)
    tok = panel.tokenizer(tokenizer)
    tasks, labels = panel.material(tokenizer)
    original = compact.HERE / "DECISIONS.jsonl"
    original_pin = run.read(compact.HERE / "EVIDENCE.json")["products"][original.name]
    data = {"O": a.load_decisions(original, tasks, labels, original_pin)}
    for arm in reader.ARMS:
        proof = receipt["reports"][arm]
        rec = run.read(path / (arm + "_FINISHED.json"))
        reader.ensure(
            rec,
            dict(
                status=run.STATUS,
                source=reader.SOURCE,
                tree=reader.TREE,
                completed=reader.N,
                updates=0,
                files=rec["files"],
                **run.identity(arm),
            ),
            "pinned inference",
        )
        for f in ("STARTED.json", "BODY.json", "BODY_BEFORE.json"):
            need(files[arm + "_" + f] == rec["files"][f]["sha256"], "closed role")
        need(
            proof["arm"] == arm
            and proof["terminal"] == files[arm + "_FINISHED.json"]
            and proof["native"] == run.NATIVE[arm]
            and proof["forced"] == proof["updates"] == proof["missing"] == proof["invalid"] == 0
            and proof["complete_by_route"] == run.booth.lineage()["planned"],
            "complete role",
        )
        key = arm + "_DECISIONS.jsonl"
        view = a.load_decisions(path / key, tasks, labels, files[key])
        need(list(view) == list(data["O"]), "same prompt order")
        replies = b"".join(
            encoded(compact.verify_row(tok, labels, idx, x)) for idx, x in view.items()
        )
        need(
            sha(replies) == files[arm + "_REPLIES.jsonl"] == proof["replies_sha256"]
            and sum(len(x["token_ids"]) for x in view.values()) == proof["forwards"],
            "literal replies",
        )
        data[arm] = view
    return tasks, labels, data, tok


def matched(items):
    return {f"{x}_to_{y}": a.flow(zip(items[x], items[y], strict=True)) for x, y in COMPARISONS}


def cross(keys, fn):
    keys = list(keys)
    vals = {r: {m: [fn(m, r, key) for key in keys] for m in BODIES} for r in ROUTES}
    need(
        all(type(v) is bool for r in ROUTES for m in BODIES for v in vals[r][m]),
        "boolean outcomes only",
    )
    output = {
        r: dict(counts={m: sum(b) for m, b in table.items()}, flows=matched(table))
        for r, table in vals.items()
    }
    for x, y in COMPARISONS:
        baseline, trained = vals[INLINE], vals[WS]
        changes = Counter(
            (y1 - x1) - (y0 - x0)
            for x1, y1, x0, y0 in zip(trained[x], trained[y], baseline[x], baseline[y], strict=True)
        )
        output[x + "_to_" + y + "_interaction"] = dict(
            net=sum(k * n for k, n in changes.items()),
            distribution={str(i): changes[i] for i in range(-2, 3)},
        )
    return dict(n=len(keys), **output)


def tokens(values):
    return "".join(str(int(x)) for x in values)


def edit_keys(k, route, kind):
    need(k in BEFORE, "before key")
    cells = [(s, (kind, i, j), route) for i, j in product((0, 1), repeat=2) for s in both_sides(k)]
    order = sorted(cells, key=lambda idx: panel.role(k, idx[1]) != "edited")
    need(
        [panel.role(k, q) == "edited" for s, q, r in order] == [True] * 2 + [False] * 6,
        "two plus six",
    )
    return order


def joint(data, labels, controls, kind, metric):
    tables = {}
    rows = {m: by_route(view) for m, view in data.items()}
    for m, r in product(BODIES, ROUTES):
        table = endpoints.edit_table(labels, rows[m][r], route=r, kind=kind, endpoint=metric)
        states = endpoints.assignment_pairs(table)
        for k, t in table.items():
            t["answers"] = [data[m][idx] for idx in edit_keys(k, r, kind)]
            for name, part in (
                ("target", slice(2)),
                ("protected", slice(2, None)),
                ("joint", slice(None)),
            ):
                value = all(x[metric] for x in t["answers"][part])
                need(t[name] == ("right" if value else "wrong"), "eight-key join")
                t[name] = value
            t["double"] = states[min(k, swap(k))] == "right"
        tables[m, r] = table

    def summary(field, keys):
        return cross(keys, lambda m, r, k: tables[m, r][k][field])

    frozen = controls["O"]
    result = {field: summary(field, BEFORE) for field in ("target", "protected", "joint")}
    result.update(
        double=summary("double", DOUBLE),
        original_24=group(BEFORE, lambda k: int(frozen[k]), lambda ks: summary("joint", ks)),
        original_48=group(
            DOUBLE, lambda k: int(frozen[k] and frozen[swap(k)]), lambda ks: summary("double", ks)
        ),
        by_group=group(BEFORE, lambda k: k[0], lambda ks: summary("joint", ks)),
        by_assignment=group(BEFORE, lambda k: k[1], lambda ks: summary("joint", ks)),
        by_orders=group(BEFORE, lambda k: tokens(k[3:5]), lambda ks: summary("joint", ks)),
        by_group_double=group(DOUBLE, lambda k: k[0], lambda ks: summary("double", ks)),
    )
    events = []
    guard = {}
    for (x, y), r in product(COMPARISONS, ROUTES):
        key = x + "_to_" + y + "/" + r
        changes = Counter()
        for k in BEFORE:
            source, dest = tables[x, r][k], tables[y, r][k]
            if not (
                source["protected"] and dest["protected"] and source["target"] != dest["target"]
            ):
                continue
            what = "gain" if dest["target"] else "loss"
            flip = swap(k)
            opposite = tokens(tables[m, r][flip]["joint"] for m in (x, y))
            changes[what, opposite] += 1
            if kind != "composed" or metric != "bare":
                continue

            def values(s):
                out = []
                for idx, i, j in zip(
                    edit_keys(s, r, kind),
                    tables[x, r][s]["answers"],
                    tables[y, r][s]["answers"],
                    strict=True,
                ):
                    need(i["key"] == j["key"] == labels[idx]["key"], "event alignment")
                    out.append(
                        dict(
                            q=idx[1],
                            edit=idx[0][7],
                            key=i["key"],
                            target=i["target"],
                            text=[i["text"], j["text"]],
                            stops=[i["stop"], j["stop"]],
                            bare=[i["bare"], j["bare"]],
                            ids=[i["token_ids"], j["token_ids"]],
                        )
                    )
                return out

            events.append(
                dict(
                    key=key,
                    direction=what,
                    base=k,
                    controls=frozen[k],
                    opposite_joint=opposite,
                    observed=values(k),
                    opposite=values(flip),
                )
            )
        guard[key] = {
            status: {s: changes[status, s] for s in STATES} for status in ("gain", "loss")
        }
    result["protected_changes_by_opposite"] = guard
    return result, events


def coverage(controls):
    def series(m, keys, pair):
        return [controls[m][k] and (not pair or controls[m][swap(k)]) for k in keys]

    result = {}
    for name, keys, pair in (("24", BEFORE, False), ("48", DOUBLE, True)):
        vals = {m: series(m, keys, pair) for m in BODIES}
        result[name] = dict(
            n=len(keys), totals={m: sum(vs) for m, vs in vals.items()}, flows=matched(vals)
        )
    need(result["24"]["totals"]["O"] == 34 and result["48"]["totals"]["O"] == 9, "O strata")
    return result


def ordinal_table(pairs):
    """16 transitions for the two questions addressing one booth. 01 = Q2 only."""
    t = Counter(pairs)
    need(all(x in STATES and y in STATES for x, y in t), "ordinal state")
    n = sum(t.values())

    def marginal(i):
        return a.flow((x[i] == "1", y[i] == "1") for (x, y), cnt in t.items() for _ in range(cnt))

    return dict(
        n=n,
        table={x: {y: t[x, y] for y in STATES} for x in STATES},
        Q1=marginal(0),
        Q2=marginal(1),
        Q1_repaired_Q2_preserved=t["01", "11"],
        Q1_lost_Q2_preserved=t["11", "01"],
        Q2_repaired_Q1_preserved=t["10", "11"],
        Q2_lost_Q1_preserved=t["11", "10"],
        Q1_repaired_Q2_lost=t["01", "10"],
        Q2_repaired_Q1_lost=t["10", "01"],
    )


def joint_ordinal(entries):
    result = {}
    for metric in ("first", "bare"):
        vals = {m: [tokens(x[metric] for x in e[m]) for e in entries] for m in BODIES}
        result[metric] = {
            x + "_to_" + y: ordinal_table(zip(vals[x], vals[y], strict=True))
            for x, y in COMPARISONS
        }
    result["counts"] = {}
    for m in BODIES:
        ordinals = [a.ordinal_one(*e[m]) for e in entries]
        result["counts"][m] = a.ordinal_summary(ordinals)
    return result


def partitions(rows):
    return dict(
        all=joint_ordinal(rows),
        by_layout=group(rows, lambda row: row["layout"], joint_ordinal),
        by_group=group(rows, lambda row: row["k"][0], joint_ordinal),
        by_title=group(rows, lambda row: row["k"][-1], joint_ordinal),
        by_assignment=group(rows, lambda row: row["k"][1], joint_ordinal),
    )


def ordinals(data, r, kind):
    rows = []
    for k, q, t in data["O"]:
        if t != r or q[0] != kind or q[2] != 0:
            continue
        pos = a.factor_cells(k, q)
        item = dict(k=k, person=q[1], layout=tokens((pos["name_row"], pos["fact_row"])))
        for m in BODIES:
            item[m] = [data[m][k, (kind, q[1], j), r] for j in (0, 1)]
        rows.append(item)
    need(
        len(rows) == 1024 and Counter(x["layout"] for x in rows) == dict.fromkeys(STATES, 256),
        "ordinal census",
    )
    return partitions(rows)


def by_form(samples):
    xs = list(samples)
    content = [x for x in xs if x["token_ids"][0] != 2]
    first = [x for x in xs if x["first"]]
    return dict(
        n=len(xs),
        generated_ids=sum(len(x["token_ids"]) for x in xs),
        hits={m: sum(x[m] for x in xs) for m in (*a.METRICS, "exact_first")},
        ties=sum(x["ties"] > 1 for x in xs),
        cap=sum(x["stop"] == "cap" for x in xs),
        extra_ids=sum(len(x["token_ids"]) - int(x["stop"] == "eos") > 1 for x in xs),
        non_eos_first=len(content),
        immediate_eos=sum(x["immediate_eos"] for x in content),
        after_target_immediate=sum(x["immediate_eos"] for x in first),
        after_target_cap=sum(x["stop"] == "cap" for x in first),
        origins=dict(Counter(x["origin"] for x in xs)),
        surface=dict(Counter(a.classify(x) for x in xs)),
        mean_off_pair=statistics.fmean(1 - x["pair_mass"] for x in xs),
    )


def forms(data, tok, r, kind):
    keys = [idx for idx in data["O"] if idx[1][0] == kind and idx[2] == r]
    need(len(keys) == (1024 if kind == "link" else 2048), "form census")

    def human(idx):
        k, (_, i, _), _ = idx
        return f"{panel.GROUPS[k[0]][0][i]}/{i ^ k[3]}"

    def where(idx):
        f = a.factor_cells(*idx[:2])
        return tokens((f["name_row"], f["fact_row"], f["ordinal"]))

    def resolve(idx, x):
        if x["origin"] != "outside":
            return x["origin"]
        k, (_, i, _), _ = idx
        names, letters, _ = panel.GROUPS[k[0]]
        head = tok.decode(x["token_ids"][:1], skip_special_tokens=False)
        if kind == "composed":
            return {
                names[i]: "asked_name",
                names[1 - i]: "other_name",
                letters[i ^ k[1]]: "assigned_letter",
                letters[1 - (i ^ k[1])]: "other_letter",
            }.get(head, "unclassified")
        return "outside"

    def part(ks):
        result = dict()
        for m in BODIES:
            body = data[m]
            result[m] = dict(
                **by_form(body[idx] for idx in ks),
                outside_first=dict(
                    Counter(
                        tok.decode(body[idx]["token_ids"][:1], skip_special_tokens=False)
                        for idx in ks
                        if body[idx]["origin"] == "outside"
                    )
                ),
                resolved=dict(Counter(resolve(idx, body[idx]) for idx in ks)),
            )
            if kind == "composed":
                pairs = [[body[z] for z in a.components(*idx)] for idx in ks]
                result[m]["components"] = dict(
                    Counter(
                        "/".join((link["origin"], direct["origin"], body[idx]["origin"]))
                        for idx, (link, direct) in zip(ks, pairs, strict=True)
                    )
                )
                result[m]["direct"] = by_form(direct for _, direct in pairs)
                result[m]["lookup"] = by_form(link for link, _ in pairs)
        for x, y in COMPARISONS:
            xy = [(data[x][i], data[y][i]) for i in ks]
            result[f"{x}_to_{y}"] = dict(
                **exchange.changes(xy),
                printed=a.flow((s["canonical"], t["canonical"]) for s, t in xy),
                first_id_changed=sum(s["token_ids"][0] != t["token_ids"][0] for s, t in xy),
                suffix_changed=sum(s["token_ids"] != t["token_ids"] for s, t in xy),
                text_changed=sum(s["text"] != t["text"] for s, t in xy),
                origin_transitions=dict(
                    Counter(
                        f"{resolve(idx, s)}/{resolve(idx, t)}"
                        for idx, (s, t) in zip(ks, xy, strict=True)
                    )
                ),
                unique_first=exchange.changes(
                    [(s, t) for s, t in xy if s["ties"] == t["ties"] == 1]
                ),
            )
        return result

    report = dict(all=part(keys), group=group(keys, lambda idx: idx[0][0], part))
    if kind == "link":
        report["name_by_row"] = group(keys, human, part)
    else:
        report["layout_ordinal"] = group(keys, where, part)
        report["by_ordinal"] = group(keys, lambda idx: idx[1][2], part)
        report["by_title"] = group(keys, lambda idx: idx[0][-1], part)
    return report


def presentation(data, kind):
    keys = [(k, q) for k, q, r in data["O"] if q[0] == kind and r == INLINE]
    output = {m: cross(keys, lambda b, r, key: data[b][*key, r][m]) for m in a.METRICS}
    if kind != "link":
        groups = a.group(keys, lambda case: (case[0][:3] + case[0][5:], case[1]))
        need(len(groups) == 512 and all(len(g) == 4 for g in groups.values()), "four displays")
        output["all_four"] = {
            m: cross(groups, lambda b, r, key: all(data[b][*z, r][m] for z in groups[key]))
            for m in a.METRICS
        }
    return output


def assignment_edges(data):
    """Fixed single-question controls from O; same edge IDs after fitting."""
    all_edges = {m: exchange.swap(view) for m, view in data.items()}
    keys = range(1024)
    for i in keys:
        for j in (1, 2):
            for side in ("aligned", "crossed"):
                need(
                    len({all_edges[m][i][j][side]["key"] for m in BODIES}) == 1,
                    "same exchange orientation",
                )

    def eligible(m, i):
        return all(e["controls"] for e in all_edges[m][i][1:])

    def part(indices):
        ids = list(indices)

        def variable(m, r, i, metric):
            return all_edges[m][i][1 + ROUTES.index(r)][metric]

        return dict(
            first=cross(ids, lambda m, r, i: variable(m, r, i, "both_first")),
            bare=cross(ids, lambda m, r, i: variable(m, r, i, "both_bare")),
            matched={m: exchange.exchange_stats([all_edges[m][i] for i in ids]) for m in BODIES},
        )

    flags = {m: [eligible(m, i) for i in keys] for m in BODIES}
    need(sum(flags["O"]) == 523, "original exchange controls")
    return dict(
        all=part(keys),
        fixed_eligible=part(i for i in keys if flags["O"][i]),
        fixed_other=part(i for i in keys if not flags["O"][i]),
        coverage=matched(flags),
    )


def analyze(tasks, labels, data, tok):
    need(
        tuple(data) == BODIES
        and all(
            list(view) == list(data["O"]) and view.keys() == labels.keys() for view in data.values()
        ),
        "complete aligned bodies",
    )
    controls = {m: eligibility(labels, view) for m, view in data.items()}
    fixed = controls["O"]
    need(
        (reader.compact.HERE / "STRATUM.jsonl").read_bytes()
        == b"".join(
            encoded(dict(before=k, controls_24="right" if x else "wrong"))
            for k, x in sorted(fixed.items())
        ),
        "original controls",
    )
    events = []
    edit = {}
    for kind in a.WORD:
        edit[kind] = {}
        for metric in a.METRICS:
            summary, cases = joint(data, labels, controls, kind, metric)
            edit[kind][metric] = summary
            events.extend(cases)
    return {
        "ADDRESS.json": pretty(
            dict(
                coverage=coverage(controls),
                edits=edit,
                exchanges=assignment_edges(data),
                decisions={kind: presentation(data, kind) for kind in panel.KINDS},
            )
        ),
        "PROTECTED.jsonl": b"".join(map(encoded, events)),
        "ORDINAL.json": pretty(
            {r: {kind: ordinals(data, r, kind) for kind in a.WORD} for r in ROUTES}
        ),
        "FORMS.json": pretty(
            {r: {kind: forms(data, tok, r, kind) for kind in panel.KINDS} for r in ROUTES}
        ),
        "WITHIN.json": pretty(
            {m: summaries(view, tasks, labels, fixed) for m, view in data.items()}
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("compact", "tokenizer", "out"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--readback-sha256", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    output = analyze(*validate_compact(args.compact, args.tokenizer, args.readback_sha256))
    hashes = {k: sha(v) for k, v in output.items()}
    output["VERIFIED.json"] = pretty(
        dict(
            input_sha256=args.readback_sha256,
            outputs=hashes,
            scope="Paired Booth-01 development comparison, no new calls by this reader",
            winner="none",
            non_regression="NOT_ESTABLISHED",
            old_gate="FAIL",
        )
    )
    reader.write_or_compare(output, args.out, args.write)
    print(json.dumps(hashes))
