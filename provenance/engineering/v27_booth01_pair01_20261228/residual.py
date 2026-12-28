"""Post hoc: separate changed replies, shared wrong starts and order reversals.

Reuses compact records. Do not select, fit or extrapolate from the diagnosed slices.
"""

import argparse
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import analyze_v27_booth_pair as a  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

R = a.ROUTES
ACTUAL = ("00", "01", "10", "11")
AUDIT = "fa22d39051d6b1ff89c7d5abb45d6efb74456d094ae928efefe7b8639ff6bcc3"


def case_rows():
    blob = (HERE / "CROSSCHECK.json").read_bytes()
    need(sha(blob) == AUDIT, "checked analysis")
    pins = json.loads(blob)["raw"]
    data = {}
    for m in a.BODIES:
        f = (
            a.reader.compact.HERE / "DECISIONS.jsonl"
            if m == "O"
            else HERE / "compact" / (m + "_DECISIONS.jsonl")
        )
        need(sha(f.read_bytes()) == pins[m]["decisions_sha256"], "decision archive")
        data[m] = {
            (tuple(x["factors"]), tuple(x["question_id"]), x["route"]): x for x in a.reader.lines(f)
        }
        need(len(data[m]) == 10240 and data[m].keys() == data["O"].keys(), "same panel")
    return data


def order(k, axis):
    for bit, label in zip(axis, ("name_order", "fact_order"), strict=True):
        if bit == "1":
            k = a.panel.flip(k, label)
    return k


def loc(k, q):
    at = a.a.factor_cells(k, q)
    return a.tokens((at["name_row"], at["fact_row"]))


def matches(view, k, q, full=False):
    _, i, j = q
    tests = [("link", i, None), ("direct", i ^ k[1], j)]
    if full:
        tests.append(("direct", i ^ k[1], 1 - j))
    return all(view[k, t, r]["bare"] for r in R for t in tests)


def success(view, k, q):
    return a.tokens(view[k, q, r]["bare"] for r in R)


def collision(view, k, q):
    x, y = (view[k, q, r] for r in R)
    return not (x["first"] or y["first"]) and x["token_ids"][0] == y["token_ids"][0]


def diagnostics(view, keys):
    eligible = {(k, q) for k, q in keys if matches(view, k, q)}
    shared = sorted((k, q) for k, q in eligible if collision(view, k, q))
    reversals = {}
    for axis in ACTUAL:
        responses = [(order(k, axis), q) for k, q in shared]
        retained = [(k, q) for k, q in responses if matches(view, k, q)]
        reversals[axis] = dict(
            all=Counter(success(view, k, q) for k, q in responses),
            controls_still_right=Counter(success(view, k, q) for k, q in retained),
        )
    good = [
        (k, q)
        for k, q in shared
        if all(matches(view, order(k, v), q, True) for v in ACTUAL)
        and all(success(view, order(k, v), q) == "11" for v in ACTUAL[1:])
    ]
    return dict(
        eligible=len(eligible),
        shared=len(shared),
        origins=Counter(view[k, q, R[0]]["origin"] for k, q in shared),
        without_first_tie=sum(all(view[k, q, r]["ties"] == 1 for r in R) for k, q in shared),
        layout_slot=Counter(loc(k, q) + ":" + str(q[2] + 1) for k, q in shared),
        probes=[
            dict(display=a.tokens(k), question=q, keys=[view[k, q, r]["key"] for r in R])
            for k, q in shared
        ],
        reorder=reversals,
        all_components_all_orders_and_other_three_both_right=len(good),
        repeat_edits=[
            (a.tokens(k), q) for k, q in good if not k[7] and (a.panel.flip(k, "edit"), q) in good
        ],
    )


def chart(view, base):
    out = {}
    for j in (0, 1):
        keys = [(k, q) for k, q in base if q[2] == j]

        def angles(r):
            vector = {v: [] for v in ACTUAL}
            for k, q in keys:
                for axis in ACTUAL:
                    s = order(k, axis)
                    item = view[s, q, r]
                    need(item["target"] == view[k, q, r]["target"], "same assignment and target")
                    vector[loc(s, q)].append(item["bare"])
            need(all(len(x) == len(keys) for x in vector.values()), "four layouts")
            return dict(
                n=len(keys),
                totals={n: sum(xs) for n, xs in vector.items()},
                transitions={
                    src + "_to_" + dst: a.a.flow(zip(vector[src], vector[dst], strict=True))
                    for src, dst in product(ACTUAL, repeat=2)
                    if src != dst
                },
            )

        out[str(j + 1)] = {r: angles(r) for r in R}
    return out


def differences(data, x, y, r, double):
    changed = []
    for k in a.DOUBLE if double else a.BEFORE:
        cases = (k, a.swap(k)) if double else (k,)
        indices = [idx for key in cases for idx in a.edit_keys(key, r, "composed")]

        def passed(m, metric):
            return all(data[m][z][metric] for z in indices)

        left, right = [passed(m, "bare") for m in (x, y)]
        if left == right:
            continue
        bad = x if right else y
        rows = []
        for z in indices:
            if data[bad][z]["bare"]:
                continue
            u, v = data[x][z], data[y][z]
            rows.append(
                dict(
                    display=a.tokens(z[0]),
                    question=z[1],
                    role=a.panel.role(z[0], z[1]),
                    key=u["key"],
                    target=u["target"],
                    text=[u["text"], v["text"]],
                    start=[u["token_ids"][0], v["token_ids"][0]],
                    origin=data[bad][z]["origin"],
                )
            )
        changed.append(
            dict(
                base=a.tokens(k),
                outcome="gain" if right else "loss",
                all_starts_already_right=passed(bad, "first"),
                failures=rows,
            )
        )
    return changed


def witness(data):
    out = []
    records = {k: s for k, s, _ in a.panel.displays()}
    for code in ("001000100", "001000110"):
        for axis in ACTUAL:
            k = order(tuple(map(int, code)), axis)

            def row(view, r):
                main = view[k, ("composed", 1, 0), r]
                controls = [
                    view[k, t, r]["text"]
                    for t in (
                        ("link", 1, None),
                        ("direct", 1, 0),
                        ("direct", 1, 1),
                        ("composed", 1, 1),
                    )
                ]
                return dict(
                    key=main["key"],
                    text=main["text"],
                    ties=main["ties"],
                    margin=main["margin"],
                    pair_mass=main["pair_mass"],
                    controls=controls,
                )

            out.append(
                dict(
                    display=a.tokens(k),
                    record=records[k],
                    target=data["O"][k, ("composed", 1, 0), R[0]]["target"],
                    answers={m: {r: row(view, r) for r in R} for m, view in data.items()},
                )
            )
    return out


def build(data):
    keys = [(k, q) for k, q, r in data["O"] if q[0] == "composed" and r == R[0]]
    units = sorted((k, q) for k, q in keys if k[3:5] == (0, 0))
    controlled = [
        (k, q) for k, q in units if all(matches(data["O"], order(k, v), q, True) for v in ACTUAL)
    ]
    fixed = [(k, q) for k, q in keys if matches(data["O"], k, q) and collision(data["O"], k, q)]
    need(
        (len(keys), len(units), len(controlled), len(fixed)) == (2048, 512, 64, 63),
        "original controls",
    )
    return dict(
        scope="Post hoc only; fixed O probes and within-body failure slices are distinct.",
        denominator=len(keys),
        audit=AUDIT,
        by_body={m: diagnostics(view, keys) for m, view in data.items()},
        fixed_O_63={m: Counter(success(view, k, q) for k, q in fixed) for m, view in data.items()},
        order_all={m: chart(view, units) for m, view in data.items()},
        order_O_controlled={m: chart(view, controlled) for m, view in data.items()},
        differences={
            x + "_to_" + y + "/" + r: {
                str(8 + 8 * int(d)): differences(data, x, y, r, d) for d in (False, True)
            }
            for x, y in a.COMPARISONS
            for r in R
        },
        david=witness(data),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    payload = a.pretty(build(case_rows()))
    dst = HERE / "RESIDUAL.json"
    if args.write:
        with dst.open("xb") as f:
            f.write(payload)
    need(dst.read_bytes() == payload, "residual replay")
    print(sha(payload))
