"""Offline decomposition of the two actual training streams; never scores free answers.

Inputs: verified, closed v4 receipts only. Within a single window, both record
sides and the two orders have identical weights. Between windows they do not.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "scripts"), str(HERE.parents[2] / "src")]
import v27_x2_position_pairs as position  # noqa: E402
import v27_x2_witness as meter  # noqa: E402
import verify_local as replay  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

need = ex.require


def material():
    ledger = meter.schedule()
    path = meter.bank.HERE
    info = ex.read(path / "X_MANIFEST.json")
    need(info["body"] == ex.digest(path / "X.jsonl"), "Literal X2 inputs")
    rows = replay.jsonl(path / "X.jsonl")
    meter.bank.validate(rows)
    groups = [rows[i : i + 8] for i in range(0, len(rows), 8)]
    meter.census(groups, ledger["ledger"])
    return groups, ledger["ledger"]


def paired(rows, x, y):
    tab = Counter((bool(a[x]), bool(b[y])) for a, b in rows)
    return dict(
        n=len(rows),
        both=tab[True, True],
        I_only=tab[True, False],
        W_only=tab[False, True],
        neither=tab[False, False],
    )


def same_costs(a, b):
    """Only tolerate the existing X2 libm bound on derived float values."""
    if type(a) is list and type(b) is list:
        return len(a) == len(b) and all(same_costs(x, y) for x, y in zip(a, b, strict=True))
    if type(a) is dict and type(b) is dict:
        return a.keys() == b.keys() and all(same_costs(a[k], b[k]) for k in a)
    return meter.derived(a, b)


def summarize_rows(rows):
    fields = (
        "first",
        "lower",
        "eos_after_gold",
        "literal_eos",
        "shared_wrong",
        "alternate_same_as_target",
        "duplicate_match",
        "strict_adjacent_positive",
    )
    averages = (
        "word_nll",
        "eos_nll",
        "case",
        "choice",
        "rest_of_palette",
        "outside_palette",
        "adjacent_gap",
        "lower_gap",
        "title_gap",
        "title_shift",
        "gold_word_probability",
        "gold_case_mass",
        "other_case_mass",
        "outside_probability",
    )
    return dict(
        n=len(rows),
        **{k: sum(x[k] for x in rows) for k in fields},
        means={k: fmean(r[k] for r in rows) for k in averages},
        roles=dict(Counter(r["role"] for r in rows)),
        cells=dict(Counter(r["matching_cells"] for r in rows)),
        cell_shapes=dict(Counter(r["cell_shape"] for r in rows)),
        winning_ids=dict(Counter(str(r["top_id"]) for r in rows)),
    )


def by(cases, keys, measure):
    d = defaultdict(list)
    for row in cases:
        d["|".join(str(row[k]) for k in keys)].append(row)
    return {k: measure(v) for k, v in sorted(d.items())}


def layout_readout(items):
    fields = (
        "old_correct",
        "new_correct",
        "change_pair",
        "stable_pair",
        "stable_damage",
        "stable_repair",
        "stable_switch",
        "stable_to_edit",
        "stale",
        "first_rectangle",
        "literal_rectangle",
        "followed_edit",
        "changed_family",
        "incorrect_switch",
    )
    means = (
        "target_move",
        "bystander_move",
        "selectivity",
        "before_separation",
        "after_separation",
    )
    return dict(
        n=len(items),
        **{k: sum(r[k] for r in items) for k in fields},
        means={k: fmean(r[k] for r in items) for k in means},
        positive={k: sum(r[k] > 0 for r in items) for k in means[:3]},
        patterns=dict(Counter(r["pattern"] for r in items)),
    )


def enrich(row, rec, task):
    w = rec["word_cost"]
    p = w["palette"]
    score = rec["word_nll"]
    title = math.exp(row["title_shift"] - score)
    lower = math.exp(-score)
    need(
        math.isclose(
            score,
            sum(p[k] for k in ("case", "choice", "rest_of_palette", "outside_palette")),
            abs_tol=1e-6,
        ),
        "One additive decomposition",
    )
    return row | dict(
        step=task["group"] + 1,
        layout=task["layout"],
        slot=task["slot"] + 1,
        cluster=task["cluster"],
        side=task["side"],
        question_role=("edited" if task["edited"] == task["subject"] else "stable"),
        # JSON stores these two zero-based line indices as an array.
        physical=list(meter.bank.x1.parse(task)[:2]),
        lower=row["winner"] == row["target"],
        eos_after_gold=row["teacher_eos"],
        duplicate_match=row["matching_cells"] != "none" and len(row["matching_cells"]) > 1,
        alternate_same_as_target=p["alternate_is_target"],
        strict_adjacent_positive=row["adjacent_gap"] > 0,
        gold_word_probability=lower,
        gold_case_mass=lower + title,
        other_case_mass=title,
        outside_probability=1 - math.exp(-p["outside_palette"]),
        word_nll=score,
        eos_nll=rec["eos_nll"],
        **{k: p[k] for k in ("case", "choice", "rest_of_palette", "outside_palette")},
    )


def binding(records, groups, ledger, route):
    events = [dict(step=i + 1, route=route, binding=s["rows"][-8:]) for i, s in enumerate(records)]
    report = meter.replay(groups, ledger, events, route)
    need(report["status"] == "DESCRIPTIVE_ONLY" and not report["missing_steps"], "Full 32 windows")
    rows, layouts, windows = [], [], []
    for rowspec, observed, step in zip(groups, report["windows"], records, strict=True):
        ft = step["witness"]
        need(same_costs(observed, ft), "Independent eight-ID witness replay")
        evidence = [
            enrich(x, r, t)
            for x, r, t in zip(observed["rows"], step["rows"][-8:], rowspec, strict=True)
        ]
        rows.extend(evidence)
        lookup = {x["key"]: x for x in evidence}
        for block in observed["layouts"]:
            before, after, first, second = [lookup[k] for k in block["receipt_keys"]]

            def family(x):
                return (x["winner"] or f"id:{x['top_id']}").lower()

            change = family(before) != family(after)
            layouts.append(
                block
                | dict(
                    before=before["top_id"],
                    after=after["top_id"],
                    stable0=first["top_id"],
                    stable1=second["top_id"],
                    step=observed["step"],
                    changed_family=change,
                    followed_edit=family(second) == after["target"],
                    incorrect_switch=change and not block["change_pair"],
                )
            )
        windows.append({k: v for k, v in observed.items() if k not in ("layouts", "rows")})
    pos = position.contrast(groups, ledger, events, route)
    need(
        len(rows) == 256
        and len(layouts) == 64
        and len(windows) == 32
        and pos["observed_pairs"] == 128
        and len({x["key"] for x in rows}) == 256,
        "Complete matched exposures",
    )
    return dict(
        rows=rows,
        layouts=layouts,
        windows=windows,
        position_pairs=pos["pairs"],
        summary=dict(
            all=summarize_rows(rows),
            rectangles=layout_readout(layouts),
            both_first=sum(r["both_first"] for r in windows),
            both_literal=sum(r["both_literal"] for r in windows),
            by_ordinal_and_role=by(rows, ["slot", "question_role"], summarize_rows),
            by_cluster=by(rows, ["cluster"], summarize_rows),
            by_shape=by(rows, ["cell_shape"], summarize_rows),
            by_layout=by(layouts, ["layout"], layout_readout),
            by_ordinal=by(layouts, ["slot"], layout_readout),
            physical={k: v for k, v in pos.items() if k != "pairs"},
        ),
    )


def training_step(step):
    terms = defaultdict(list)
    counts = Counter()
    seconds = step["update"]
    for r in step["rows"]:
        tag = (
            "X"
            if r["role"] == "binding"
            else "D"
            if r["role"] == "distillation"
            else "P"
            if r["kl_sum"] is not None
            else "world"
        )
        counts[tag] += r["tokens"]
        if tag == "X":
            need(
                r["tokens"] == 2
                and r["scaled_ce"] is None
                and r["scaled_distillation_kl"] is None
                and r["scaled_kl"] is None,
                "X route",
            )
        if tag == "D":
            need(r["scaled_ce"] is None and r["scaled_distillation_kl"] is not None, "D only")
        terms[tag].append(r["native_grad_l2"] ** 2)
    total = math.fsum(y for seq in terms.values() for y in seq)
    need(set(counts) == {"world", "P", "D", "X"} and total > 0, "Gradient roles")
    return dict(
        step=seconds["completed_steps"],
        positions=dict(counts),
        clip=seconds["clip_coefficient"],
        preclip=seconds["preclip_native_l2"],
        changes=sum(x["native_changed_elements"] for x in seconds["changes"]),
        gradient_squared={k: math.fsum(seq) for k, seq in terms.items()},
        gradient_share={k: math.fsum(seq) / total for k, seq in terms.items()},
    )


def health(steps):
    values = [training_step(s) for s in steps]
    counts = sum((Counter(v["positions"]) for v in values), Counter())
    need(counts == dict(world=4097, P=16763, D=5755, X=512), "Independent loss count")
    total = {k: math.fsum(v["gradient_squared"][k] for v in values) for k in counts}
    return dict(
        steps=values,
        positions=dict(counts),
        changed_elements_total_with_repetition=sum(v["changes"] for v in values),
        mean_clip=fmean(v["clip"] for v in values),
        clipped=sum(v["clip"] < 1 for v in values),
        individual_squared_share={k: v / math.fsum(total.values()) for k, v in total.items()},
    )


def dev(folder):
    result = {}
    for kind, name in (("nll", "DEV"), ("kl", "DDEV")):
        sides = [ex.read(folder / f"{name}_{tag}.json")["rows"] for tag in ("BASE", "STEP32")]
        groups = defaultdict(list)
        for a, b in zip(*sides, strict=True):
            need(a["key"] == b["key"], "Dev matched keys")
            if kind == "nll":
                n = a["supervised_tokens"]
                need(n == b["supervised_tokens"] and a["bucket"] == b["bucket"], "Dev NLL targets")
                groups[a["bucket"]].append((n, a["loss_sum"], b["loss_sum"]))
            else:
                n = len(a["kl_terms"])
                need(
                    n == len(b["kl_terms"])
                    and a["kind"] == b["kind"]
                    and a["position_types"] == b["position_types"],
                    "Dev KL positions",
                )
                groups[a["kind"]].append((n, a["kl_sum"], b["kl_sum"]))

        def metrics(seq):
            n = sum(x[0] for x in seq)
            m = [math.fsum(x[i] for x in seq) / n for i in (1, 2)]
            return dict(
                rows=len(seq),
                positions=n,
                before=m[0],
                after=m[1],
                delta=m[1] - m[0],
                lower=sum(b < a for _, a, b in seq),
                higher=sum(b > a for _, a, b in seq),
                same=sum(a == b for _, a, b in seq),
            )

        result[kind] = {k: metrics(v) for k, v in sorted(groups.items())}
    return result


def matched(left, right):
    def read_pairs(name, keys, fields):
        pairs = list(zip(left[name], right[name], strict=True))
        need(all(all(a[k] == b[k] for k in keys) for a, b in pairs), "Matched " + name)
        return {k: paired(pairs, k, k) for k in fields}

    return dict(
        rows=read_pairs(
            "rows",
            ("key", "step", "target", "layout", "side", "slot", "cluster"),
            ("first", "literal_eos", "lower", "eos_after_gold"),
        ),
        layouts=read_pairs(
            "layouts",
            ("receipt_keys", "ordered", "step", "layout"),
            (
                "change_pair",
                "stable_pair",
                "first_rectangle",
                "literal_rectangle",
                "stable_damage",
                "stale",
                "stable_to_edit",
            ),
        ),
        windows=read_pairs("windows", ("step",), ("both_first", "both_literal")),
    )


def analyze(root):
    verified = replay.verify("training", root)
    groups, ledger = material()
    summary = {}
    data = {}
    for letter, route in (("I", "inline"), ("W", "workspace")):
        path = root / "raw" / ("arm_" + letter)
        records = [ex.read(path / f"step{i}.json") for i in range(1, 33)]
        data[letter] = binding(records, groups, ledger, route)
        fit = health(records)
        data[letter]["steps"] = fit.pop("steps")
        summary[letter] = dict(training=fit, dev=dev(path), passive=data[letter].pop("summary"))
    summary["paired"] = matched(data["I"], data["W"])
    summary.update(
        terminal_sha256=verified["terminal_sha256"],
        scientific_updates=64,
        caveat="Pre-update training exposures; teacher-forced suffixes only. Not Booth or quality.",
        **replay.physical.ZERO,
    )
    return summary, data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as d:
        overview, cells = analyze(Path(d).resolve())
    table = HERE / "PASSIVE.json"
    path = HERE / "CELLS.json.gz"
    if args.write:
        need(not table.exists() and not path.exists(), "Exclusive analysis only")
        ex.write_new(table, overview)
        ex.write_gz(path, cells)
    need(
        same_costs(ex.read(table), overview) and same_costs(ex.read_gz(path), cells),
        "Offline replay drift",
    )
    print(
        json.dumps(
            dict(
                status="PASSIVE_REPLAY_MATCH",
                paired=overview["paired"],
                terminal_sha256=overview["terminal_sha256"],
            )
        )
    )


if __name__ == "__main__":
    main()
