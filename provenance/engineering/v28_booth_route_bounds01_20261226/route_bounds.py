"""Offline original-only Booth bounds. No inference and no fitted selector."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import verify_v27_booth_original as original  # noqa: E402

panel = original.panel
need = original.need
ROUTES = ("inline", "workspace")


def vote(a, b):
    """No target or correctness input. The factor of two cancels in ranks.

    Every common outside maximizer must have ID >= both recorded *lowest*
    outside maximizing IDs. Otherwise the upper bound need not be attained.
    """
    left, right = (dict(x["logits"]) for x in (a, b))
    need(
        len(left) == len(a["logits"]) == len(b["logits"])
        and left.keys() == right.keys()
        and len(left) in (4, 8),
        "Same complete displayed-ID set",
    )
    (i, u), (j, v) = (x["best_outside"] for x in (a, b))
    need(
        i not in left
        and j not in left
        and all(type(z) is int and 0 <= z < 32768 for z in [i, j, *left])
        and all(math.isfinite(z) for z in [u, v, *left.values(), *right.values()]),
        "Projection",
    )
    scores = {k: Fraction(left[k]) + Fraction(right[k]) for k in left}
    top = min(scores, key=lambda k: (-scores[k], k))
    margin = scores[top] - Fraction(u) - Fraction(v)
    # If the two outside argmax IDs agree the upper bound is exact,
    # including the tie rule. Never plug either ID's unknown second score.
    state = (
        "inside"
        if margin > 0 or (margin == 0 and top < max(i, j))
        else "outside"
        if i == j
        else "unresolved"
    )
    return dict(
        candidate=top,
        state=state,
        margin_vs_outside_bound=float(margin / 2),
        displayed_ties=sum(z == scores[top] for z in scores.values()),
        outside_same=i == j,
    )


def combine(a, b, answers):
    result = vote(a, b)
    candidate = result["candidate"] in answers
    low = candidate and result["state"] == "inside"
    high = candidate and result["state"] != "outside"
    fi, fw = a["first"], b["first"]
    bi, bw = a["bare"], b["bare"]
    need((not bi or fi) and (not bw or fw), "Bare requires a hit on this panel")
    same = a["token_ids"][0] == b["token_ids"][0]
    need(not same or fi == fw, "Same question and token")
    wrong = (
        None
        if fi or fw
        else (
            "same_id"
            if same
            else "same_role_different_id"
            if a["origin"] == b["origin"]
            else "different_roles"
        )
    )
    return dict(
        mix=result | dict(low=low, high=high),
        first=[fi, fw],
        bare=[bi, bw],
        first_ids=[a["token_ids"][0], b["token_ids"][0]],
        wrong=wrong,
        bare_lost_to_suffix=[fi and not bi, fw and not bw],
        origins=[a["origin"], b["origin"]],
        native_ties=[a["ties"], b["ties"]],
    )


def tally(rows):
    def count(field):
        states = Counter(tuple(x[field]) for x in rows)
        return dict(
            inline=sum(x[field][0] for x in rows),
            workspace=sum(x[field][1] for x in rows),
            both=states[True, True],
            I_only=states[True, False],
            W_only=states[False, True],
            neither=states[False, False],
        )

    def mixture(items):
        return dict(
            n=len(items),
            lower=sum(x["mix"]["low"] for x in items),
            upper=sum(x["mix"]["high"] for x in items),
            outside_unresolved=sum(x["mix"]["state"] == "unresolved" for x in items),
            candidate_ties=sum(x["mix"]["displayed_ties"] > 1 for x in items),
        )

    bins = {
        s: [x for x in rows if "".join(str(int(v)) for v in x["first"]) == s]
        for s in ("00", "01", "10", "11")
    }
    return dict(
        n=len(rows),
        first=count("first"),
        bare=count("bare"),
        misses=dict(Counter(x["wrong"] for x in rows if x["wrong"])),
        both_first_bare_split=sum(all(x["first"]) and sum(x["bare"]) == 1 for x in rows),
        no_bare_despite_a_right_start=sum(any(x["first"]) and not any(x["bare"]) for x in rows),
        mean_logit_first=mixture(rows),
        by_first_state={s: mixture(v) for s, v in bins.items()},
    )


def unit(rows):
    """One route per bundle, per display, per repeated query, or per answer."""

    def profile(endpoint):
        def solved(cells, r):
            return all(x[endpoint][r] for x in cells)

        def ceiling(group):
            parts = defaultdict(list)
            for x in rows:
                parts[group(x)].append(x)
            return all(any(solved(cells, r) for r in (0, 1)) for cells in parts.values())

        result = dict(
            inline=solved(rows, 0),
            workspace=solved(rows, 1),
            unit=ceiling(lambda _: 0),
            display=ceiling(lambda x: x["factors"]),
            question=ceiling(lambda x: x["query"]),
            reply=all(any(x[endpoint]) for x in rows),
        )
        need(
            result["unit"] == (result["inline"] or result["workspace"])
            and all(
                result["unit"] <= result[k] <= result["reply"] for k in ("question", "display")
            ),
            "Nested oracle constraints",
        )
        return result

    return dict(
        first=profile("first"),
        bare=profile("bare"),
        mix={k: all(x["mix"][k] for x in rows) for k in ("low", "high")},
    )


def aggregate(units):
    need(bool(units), "Nonempty denominator")
    result = dict(n=len(units))
    for name in ("first", "bare", "mix"):
        result[name] = {k: sum(x[name][k] for x in units) for k in units[0][name]}
    result["no_bare_despite_all_starts_available"] = sum(
        x["first"]["reply"] and not x["bare"]["reply"] for x in units
    )
    return result


def group_units(rows, controls, both):
    bundles = defaultdict(list)
    for x in rows:
        k = x["factors"]
        before = panel.flip(k, "edit") if k[7] else k
        if both and before[1]:
            before = panel.flip(before, "link")
        bundles[before].append(x)
    need(len(bundles) == (128 if both else 256), "Assignment denominator")
    cells = []
    for before, items in sorted(bundles.items()):
        need(
            len(items) == (16 if both else 8)
            and len({x["query"] for x in items}) == 4
            and len({x["factors"] for x in items}) == (4 if both else 2),
            "Complete question bundle",
        )
        solid = controls[before] and (not both or controls[panel.flip(before, "link")])
        cells.append(dict(before=before, controlled=solid, **unit(items)))
    protected = [x for x in cells if x["controlled"]]
    need(len(protected) == (9 if both else 34), "Original fixed control stratum")
    return dict(
        all=aggregate(cells),
        controlled=aggregate(protected),
        by_group=[aggregate([x for x in cells if x["before"][0] == g]) for g in (0, 1)],
    )


def build(path):
    evidence = original.verify(path)
    folder = original.HERE
    tasks, labels = panel.material(path)
    pins = json.loads((folder / "EVIDENCE.json").read_bytes())["products"]
    data = original.contrast.load_decisions(
        folder / "DECISIONS.jsonl", tasks, labels, pins["DECISIONS.jsonl"]
    )
    cells = []
    for k, q, r in sorted(data):
        if r != "inline":
            continue
        a, b = (data[k, q, route] for route in ROUTES)
        possible = labels[k, q, r]["answer_ids"]
        need(possible == labels[k, q, "workspace"]["answer_ids"], "Same targets")
        cells.append(dict(factors=k, query=q, keys=[a["key"], b["key"]], **combine(a, b, possible)))
    controls = {
        tuple(x["before"]): x["controls_24"] == "right"
        for x in map(json.loads, (folder / "STRATUM.jsonl").read_bytes().splitlines())
    }
    need(len(controls) == 256 and len(cells) == 5120, "Complete experiment")
    result = dict(
        input=evidence,
        plan_sha256=original.sha((HERE / "PLAN.md").read_bytes()),
        scope="Original-only post hoc bounds, not selected outputs or new generation",
        rows={},
        model_calls=0,
        new_sequences=0,
        updates=0,
        winner="none",
        old_gate="FAIL",
        non_regression="NOT_ESTABLISHED",
    )
    for kind in panel.KINDS:
        records = [x for x in cells if x["query"][0] == kind]
        need(len(records) == (1024 if kind == "link" else 2048), "Complete " + kind)
        result["rows"][kind] = dict(
            all=tally(records),
            groups=[tally([x for x in records if x["factors"][0] == g]) for g in (0, 1)],
        )
        if kind != "link":
            result["rows"][kind].update(
                ordinals=[tally([x for x in records if x["query"][2] == j]) for j in (0, 1)],
                crossed={
                    f"{g}:{j}": tally(
                        [x for x in records if x["query"][2] == j and x["factors"][0] == g]
                    )
                    for g in (0, 1)
                    for j in (0, 1)
                },
            )
        if kind == "composed":
            result["edit"] = group_units(records, controls, False)
            result["assignment"] = group_units(records, controls, True)
    return result, cells


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    result, rows = build(args.tokenizer)
    body = b"".join(map(original.encoded, rows))
    result["cells_sha256"] = original.sha(body)
    report = HERE / "BOUNDS.json"
    table = HERE / "ROW_BOUNDS.jsonl"
    summary = (json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if args.write:
        need(not report.exists() and not table.exists(), "Exclusive write")
        for f, value in ((report, summary), (table, body)):
            with f.open("xb") as stream:
                stream.write(value)
    need(table.read_bytes() == body and report.read_bytes() == summary, "Bounds replay")
    print(json.dumps({k: result[k]["all"] for k in ("edit", "assignment")}, sort_keys=True))


if __name__ == "__main__":
    main()
