"""Passive X2 accounting on sealed inputs or existing owner receipts, never a learner.

One unit = both layouts of the same edit at the same pre-update weights.
Do not treat answers in different optimizer windows as weight-matched twins.
"""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_crossed_bank as bank  # noqa: E402
import v27_ft_bridge as bridge  # noqa: E402
import v27_x2_cells as cells  # noqa: E402

from latent_workspace.palette_cost import lse, split  # noqa: E402
from latent_workspace.readout_cost import factor  # noqa: E402

need = bank.need
CODES = bank.x1.CODES | bank.x1.TITLES
REVERSE = {v: k for k, v in CODES.items()}
HERE = ROOT / "provenance/engineering/v27_x2_design01_20261219"
LEDGER = "3775cc349598aa0446f1eb54115507b320e40dd83d8477302a7ba8a456d8a73b"


def schedule(*, live_tokenizer=None):
    """A local descriptive read never substitutes for the operator preflight."""
    data = (HERE / "LEDGER_X2.json").read_bytes()
    need(bank.sha(data) == LEDGER, "X2 ledger pin")
    plan = json.loads(data)
    pins = plan["inputs"]
    need(
        bridge.ex.plan_hash(pins) == plan["data_sha256"]
        and bridge.ex.plan_hash(plan["ledger"]) == pins["ledger_sha256"]
        and bridge.ex.digest(bank.HERE / "X_MANIFEST.json") == pins["x_manifest_sha256"],
        "X2 ledger lineage",
    )
    if live_tokenizer is not None:
        _, _, live = bridge.prepare(live_tokenizer, material="x2")
        need(live == plan, "live X2 schedule drift")
    return plan


def rectangle(rows):
    """Read old, new, stable-before and stable-after, in that logical order."""
    need(
        len(rows) == 4 and len({(r["group"], r["layout"], r["edited"]) for r in rows}) == 1,
        "one layout",
    )
    d = {(r["subject"] == r["edited"], r["side"]): r for r in rows}
    need(len(d) == 4, "one complete rectangle")
    a, b, u, v = d[True, 0], d[True, 1], d[False, 0], d[False, 1]
    need(
        a["question"] == b["question"] != u["question"] == v["question"]
        and a["record"] == u["record"] != b["record"] == v["record"]
        and u["target"] == v["target"]
        and len({a["target"], b["target"], u["target"]}) == 3
        and a["neighbor"] == b["neighbor"]
        and u["neighbor"] == v["neighbor"],
        "edit/stable controls",
    )
    return a, b, u, v


def pattern(a, b, u, v):
    echo = tuple(x["repeated_on_other"] for x in (a, b, u, v))
    return "".join(str(int(bit)) for bit in echo)


def census(groups, ledger):
    need(len(groups) == len(ledger) == 32, "X2 schedule")
    echoes = Counter()
    changes = Counter()
    roles = Counter()
    cells = Counter()
    for i, (group, meta) in enumerate(zip(groups, ledger, strict=True)):
        need(
            len(group) == 8
            and meta["step"] == i + 1
            and meta["X"] == 16
            and all(x["group"] == i for x in group),
            "binding window",
        )
        for quad in (group[:4], group[4:]):
            a, b, u, v = rectangle(quad)
            family = pattern(a, b, u, v)
            echoes[family] += 1
            changes[f"{family}:{a['target']}>{b['target']}"] += 1
            cells[f"{a['cluster']}:{a['slot'] + 1}:{family}"] += 1
            for x, y in ((a, u), (b, v)):
                roles[
                    f"edited:{int(x['repeated_on_other'])},stable:{int(y['repeated_on_other'])}"
                ] += 1
    need(
        echoes == {"0111": 32, "1000": 32} and len(roles) == 4 and set(roles.values()) == {32},
        "fixed X2 echo audit",
    )
    return dict(
        schedule="X2 input only",
        windows=32,
        rectangles=64,
        distinct_identifier_sets=4,
        rows=256,
        slots=512,
        patterns=dict(echoes),
        ordered_edits=dict(changes),
        by_cluster_ordinal=dict(cells),
        single_record_repeat=dict(roles),
        weight_updates=0,
    )


def derived(a, b):
    """Allow only libm round-off in recalculated costs, not IDs, stored logits or counters."""
    if isinstance(b, dict):
        return (
            isinstance(a, dict)
            and a.keys() == b.keys()
            and all(derived(a[k], v) for k, v in b.items())
        )
    if type(b) is float:
        return type(a) is float and math.isclose(a, b, abs_tol=1e-12, rel_tol=1e-12)
    return type(a) is type(b) and a == b


def observe(r, e, route, w):
    need(
        e["key"] == r["key"]
        and e["role"] == "binding"
        and e["binding_route"] == route
        and e["tokens"] == 2
        and (e["ce_denominator"], e["preservation_denominator"], e["distillation_denominator"])
        == (w["C"], w["P"], w["D"]),
        "window identity",
    )
    need(
        all(type(e[k]) is int and 0 <= e[k] < 32768 for k in ("word_argmax", "eos_argmax")),
        "full-vocabulary ID",
    )

    gold, neighbor = r["target"], r["neighbor"]
    alternate = bank.x1.parse(r)[2]
    word = e["word_cost"]
    palette = word["palette"]
    z = palette["logits"]
    need(
        tuple(palette["address"]) == (gold, neighbor, alternate)
        and tuple(word["ids"])
        == tuple(CODES[k] for k in (gold, gold.title(), neighbor, neighbor.title()))
        and z.keys() == CODES.keys(),
        "address or vocabulary",
    )
    need(
        all(
            type(e[k]) in (int, float) and math.isfinite(e[k]) and e[k] >= 0
            for k in ("word_nll", "eos_nll", "loss_sum")
        )
        and math.isclose(e["loss_sum"], e["word_nll"] + e["eos_nll"], abs_tol=1e-5, rel_tol=1e-6),
        "two finite losses",
    )
    verified = split(z, gold, neighbor, alternate, full_nll=e["word_nll"])
    need(all(derived(palette[k], v) for k, v in verified.items()), "replay palette")
    gaps = (z[gold] - z[neighbor], z[gold.title()] - z[gold], z[neighbor.title()] - z[neighbor])
    need(
        (word["lower_margin"], word["title_shift"], word["neighbor_title_shift"]) == gaps,
        "stored word margins",
    )
    costs = factor(*gaps, full_nll=e["word_nll"])
    need(all(derived(word[k], v) for k, v in costs.items()), "stored word costs")
    need(
        math.isclose(e["scaled_binding_ce"], e["loss_sum"] / w["C"], abs_tol=1e-9, rel_tol=1e-6)
        and e["scaled_loss"] == e["scaled_binding_ce"],
        "original binding scale",
    )
    winner = REVERSE.get(e["word_argmax"])
    highest = max(z.values())
    need(
        e["eos_nll"] <= math.log(32768) + 1e-5
        if e["eos_argmax"] == 2
        else e["eos_nll"] >= math.log(2) - 1e-5,
        "inconsistent EOS loss and argmax",
    )
    if winner is not None:
        need(
            e["word_nll"] + z[gold] - highest <= math.log(32768) + 1e-5,
            "impossible winning word probability",
        )
        need(
            e["word_argmax"] == min(CODES[k] for k, v in z.items() if v == highest),
            "inconsistent winner",
        )
    else:
        need(
            e["word_nll"] + z[gold] + 1e-5 >= lse([*z.values(), highest]),
            "insufficient outside mass",
        )
    mass = {k: lse([z[k], z[k.title()]]) for k in bank.WORDS}
    grid = cells.binding(r)
    matches = "".join(k for k, word in grid["words"].items() if winner and word == winner.lower())

    return dict(
        key=r["key"],
        target=gold,
        winner=winner,
        top_id=e["word_argmax"],
        cell_shape=grid["shape"],
        matching_cells=matches or "none",
        role=verified["roles"][winner.lower()] if winner else "outside",
        first=bool(winner and winner.lower() == gold),
        literal_eos=winner == gold and e["eos_argmax"] == 2,
        teacher_eos=e["eos_argmax"] == 2,
        shared_wrong=verified["alternate_is_adjacent"],
        lower_gap=z[gold] - z[neighbor],
        title_gap=z[gold.title()] - z[neighbor.title()],
        title_shift=z[gold.title()] - z[gold],
        adjacent_gap=verified["adjacent_gap"],
        alternate_gap=verified["alternate_gap"],
        outside=verified["outside_palette"],
        mass=mass,
    )


def paired(rows, outputs):
    a, b, u, v = rectangle(rows)
    p, q, r, s = (outputs[x["key"]] for x in (a, b, u, v))
    old, new, stable = a["target"], b["target"], u["target"]

    def gap(rec, g, h):
        return rec["mass"][g] - rec["mass"][h]

    def change(x, y):
        return gap(y, new, old) - gap(x, new, old)

    delta = change(p, q)
    spill = change(r, s)
    switched = p["first"] and q["first"]
    stayed = r["first"] and s["first"]
    return dict(
        group=a["group"],
        layout=a["layout"],
        slot=a["slot"] + 1,
        pattern=pattern(a, b, u, v),
        ordered=[old, new, stable],
        receipt_keys=[x["key"] for x in (p, q, r, s)],
        target_move=delta,
        bystander_move=spill,
        selectivity=delta - spill,
        old_correct=p["first"],
        new_correct=q["first"],
        change_pair=switched,
        stable_pair=stayed,
        stable_damage=r["first"] and not s["first"],
        stable_repair=not r["first"] and s["first"],
        stable_switch=r["top_id"] != s["top_id"],
        stable_to_edit=r["first"] and (s["winner"] or "").lower() == new,
        stale=p["first"] and (q["winner"] or "").lower() == old,
        first_rectangle=switched and stayed,
        literal_rectangle=all(x["literal_eos"] for x in (p, q, r, s)),
        before_separation=gap(p, old, stable) - gap(r, old, stable),
        after_separation=gap(q, new, stable) - gap(s, new, stable),
    )


def window(group, meta, rows, route):
    need(
        route in ("inline", "workspace")
        and len(rows) == len(group) == 8
        and all(r["group"] == meta["step"] - 1 for r in group),
        "one complete X step",
    )
    outputs = {r["key"]: observe(r, e, route, meta) for r, e in zip(group, rows, strict=True)}
    left, right = (paired(quad, outputs) for quad in (group[:4], group[4:]))
    need(
        len(outputs) == 8
        and (left["layout"], right["layout"]) == (0, 1)
        and left["ordered"] == right["ordered"]
        and left["pattern"] == right["pattern"],
        "layout pair",
    )
    return dict(
        step=meta["step"],
        route=route,
        rows=list(outputs.values()),
        layouts=[left, right],
        both_first=left["first_rectangle"] and right["first_rectangle"],
        both_literal=left["literal_rectangle"] and right["literal_rectangle"],
        layout_first_changes=sum(
            outputs[a["key"]]["top_id"] != outputs[b["key"]]["top_id"]
            for a, b in zip(group[:4], group[4:], strict=True)
        ),
    )


def replay(groups, ledger, events, route):
    need(0 <= len(events) <= len(groups) == len(ledger) == 32, "window count")
    result = []
    for i, event in enumerate(events):
        need(event["step"] == i + 1 and event["route"] == route, "one contiguous attempt")
        result.append(window(groups[i], ledger[i], event["binding"], route))
    return dict(
        route=route,
        planned_steps=32,
        completed_steps=len(result),
        missing_steps=list(range(len(result) + 1, 33)),
        planned_rectangles=64,
        observed_rectangles=len(result) * 2,
        status="DESCRIPTIVE_ONLY" if len(result) == 32 else "INCOMPLETE",
        windows=result,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--log", type=Path)
    p.add_argument("--route", choices=("inline", "workspace"))
    p.add_argument(
        "--verify-prepared",
        action="store_true",
        help="Also reproduce the archived ledger from the operator's prepared data",
    )
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    need(bool(args.log) == bool(args.route), "route with log")
    import os

    need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "CPU only")
    plan = schedule(live_tokenizer=args.tokenizer if args.verify_prepared else None)
    groups = bank.verify(args.tokenizer)
    result = census(groups, plan["ledger"])
    if args.log:
        log = args.log.read_bytes()
        result = replay(groups, plan["ledger"], list(map(json.loads, log.splitlines())), args.route)
        result["log_sha256"] = bank.sha(log)
    result["input_pins"] = plan["inputs"]
    result["schedule_check"] = (
        "MATCHING_PREPARED_ROWS_ONLY"
        if args.verify_prepared
        else "ARCHIVED_LEDGER_NOT_A_LIVE_PREFLIGHT"
    )
    result["archived_ledger_sha256"] = LEDGER
    result["old_gate"] = "FAIL"
    result["winner"] = "none"
    result["non_regression"] = "NOT_ESTABLISHED"
    if args.out:
        with args.out.open("x") as f:
            f.write(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(
        json.dumps(
            {k: v for k, v in result.items() if k != "windows" or not isinstance(v, list)},
            sort_keys=True,
        )
    )
