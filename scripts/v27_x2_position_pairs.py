"""Position readout on existing X2 receipts. No new loss, hook, forward or learner."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_x2_witness as witness  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402


def oriented(group):
    """Both link and fact rows reverse together; never call it a fact-only effect."""
    need(len(group) == 8, "X2 block")
    for a, b in zip(group[:4], group[4:], strict=True):
        lines = a["record"].splitlines()
        need(
            (a["layout"], b["layout"]) == (0, 1)
            and all(
                a[k] == b[k]
                for k in (
                    "question",
                    "subject",
                    "edited",
                    "group",
                    "side",
                    "slot",
                    "target",
                    "neighbor",
                )
            )
            and b["record"].splitlines() == [lines[i] for i in (1, 0, 3, 2)],
            "matched X2 layouts",
        )
        p, q = [witness.bank.x1.parse(x)[:2] for x in (a, b)]
        need(p == (1 - q[0], 1 - q[1]), "physical reversal")
        outer, inner = (a, b) if p[1] == a["slot"] else (b, a)
        yield outer, inner


def census(groups):
    counts = Counter()
    first = Counter()
    for step, g in enumerate(groups, 1):
        need(g[0]["group"] + 1 == step, "ordered steps")
        for outer, inner in oriented(g):
            role = "edited" if outer["edited"] == outer["subject"] else "stable"
            counts[role] += 1
            first[str(outer["layout"])] += 1
    need(
        len(groups) == 32
        and counts == {"edited": 64, "stable": 64}
        and first == {"0": 64, "1": 64},
        "balanced layout pairs",
    )
    return dict(
        planned_steps=32,
        planned_pairs=128,
        by_role=dict(counts),
        outer_layout=dict(first),
        status="INPUTS_ONLY",
        observed_pairs=0,
        model_calls=0,
        updates=0,
    )


def describe(task, output):
    need(task["key"] == output["key"] and output["target"] == task["target"], "witness join")
    g, n = task["target"], task["neighbor"]
    case = output["title_shift"]
    # Neighbor title shift = target shift + lower_gap - title_gap.
    ncase = case + output["lower_gap"] - output["title_gap"]
    return dict(
        key=task["key"],
        first=output["first"],
        literal_eos=output["literal_eos"],
        winner=output["top_id"],
        matching_cells=output["matching_cells"],
        F=output["lower_gap"] + max(0, case) - max(0, ncase),
        G=output["mass"][g] - output["mass"][n],
        title_minus_lower=case,
    )


def contrast(groups, ledger, events, route):
    census(groups)
    need(route in ("inline", "workspace"), "one training route")
    report = witness.replay(groups, ledger, events, route)
    pairs = []
    for g, w in zip(groups[: len(events)], report["windows"], strict=True):
        outputs = {x["key"]: x for x in w["rows"]}
        for a, b in oriented(g):
            edge, mid = [describe(r, outputs[r["key"]]) for r in (a, b)]
            pairs.append(
                dict(
                    step=w["step"],
                    cluster=a["cluster"],
                    side=a["side"],
                    role="edited" if a["subject"] == a["edited"] else "stable",
                    slot=a["slot"],
                    outer=edge,
                    inner=mid,
                    inner_minus_outer={
                        k: mid[k] - edge[k]
                        for k in ("first", "literal_eos", "F", "G", "title_minus_lower")
                    },
                )
            )

    def summary(items):
        return dict(
            n=len(items),
            both_first=sum(x["outer"]["first"] and x["inner"]["first"] for x in items),
            both_literal=sum(
                x["outer"]["literal_eos"] and x["inner"]["literal_eos"] for x in items
            ),
            inner_only=sum(x["inner"]["first"] and not x["outer"]["first"] for x in items),
            outer_only=sum(x["outer"]["first"] and not x["inner"]["first"] for x in items),
            neither=sum(not x["inner"]["first"] and not x["outer"]["first"] for x in items),
            mean_inner_minus_outer={
                k: mean(x["inner_minus_outer"][k] for x in items) if items else None
                for k in ("F", "G", "title_minus_lower")
            },
        )

    return dict(
        route=route,
        status=report["status"],
        missing_steps=report["missing_steps"],
        planned_pairs=128,
        observed_pairs=len(pairs),
        missing_pairs=128 - len(pairs),
        both_line_orders_change=True,
        teacher_forced=True,
        all=summary(pairs),
        by_role={k: summary([x for x in pairs if x["role"] == k]) for k in ("edited", "stable")},
        pairs=pairs,
    )


if __name__ == "__main__":
    import os

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--log", type=Path)
    ap.add_argument("--route", choices=("inline", "workspace"))
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    need(
        bool(a.log) == bool(a.route) and os.getenv("CUDA_VISIBLE_DEVICES") == "",
        "CPU only and route with log",
    )
    groups = witness.bank.verify(a.tokenizer)
    obj = census(groups)
    if a.log:
        data = a.log.read_bytes()
        obj = contrast(
            groups, witness.schedule()["ledger"], list(map(json.loads, data.splitlines())), a.route
        )
        obj.update(log_sha256=sha(data))
    with a.out.open("x") as f:
        f.write(json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n")
    print(obj["status"], obj["observed_pairs"], "/", obj["planned_pairs"])
