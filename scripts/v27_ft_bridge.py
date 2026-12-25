"""Build the paired schedule from the real sealed V22/V26 rows. No 7B entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import run_v26_phase_b as old  # noqa: E402
import v27_binding_bank as xbank  # noqa: E402

from latent_workspace import binding_objective as bo  # noqa: E402
from latent_workspace import execution as ex  # noqa: E402


def bind(legacy, groups):
    pair = {r: bo.BindingBank(r, legacy, groups) for r in bo.ROUTES}
    a, b = pair.values()
    ex.require(a.manifest()["digest"] == b.manifest()["digest"], "Only route may differ")
    for i, w in enumerate(legacy):
        ex.require(
            a.window(i) == b.window(i) and a.window(i)[:-8] == tuple(w), "Unchanged V26 prefix"
        )
        for k, n in a.trailer(i):
            u, v = a.row(i, k), b.row(i, k)
            ex.require(
                n == 2
                and u["labels"][-2:] == v["labels"][-2:]
                and not u["memory_ids"]
                and v["memory_ids"],
                "Same target; distinct route",
            )
    return pair


def training_bank(material):
    if material == "x1":
        return xbank
    if material == "x2":
        import v27_crossed_bank

        return v27_crossed_bank
    raise ValueError("Unknown X material")


def prepare(tokenizer, *, material):
    source = training_bank(material)
    plan = ex.read(ROOT / old.PLAN)
    ex.require(
        plan["coefficients"] == {"preservation": 1.0, "distillation": 1.0},
        "Frozen V26 coefficients",
    )
    rows, schedule, _, _ = old.load_v22(plan)
    bundle = old.load_rows(plan)
    _, eligible = old.registry(rows, schedule, plan)
    lookup = old.rows_lookup(rows, bundle)
    windows = old.windows(schedule, bundle, plan, rows)["training"]
    d_keys = {x["student"]["key"] for x in bundle["pairs"]}
    legacy = [[(k, lookup[k]["supervised_tokens"]) for k in w] for w in windows]

    groups = source.verify(tokenizer)
    ex.require(
        len(windows) == len(groups) == 32
        and not any(x["key"] in lookup for g in groups for x in g),
        "Unique V27 training keys",
    )
    pair = bind(legacy, groups)
    x = pair["inline"]
    ledger = []
    for i, w in enumerate(legacy):
        counts = dict(
            C=sum(n for k, n in w if k not in d_keys),
            P=sum(n for k, n in w if k in eligible),
            D=sum(n for k, n in w if k in d_keys),
            X=sum(n for k, n in x.trailer(i)),
        )
        ex.require(all(counts.values()) and counts["X"] == 16, "All terms in every window")
        ledger.append(
            dict(
                step=i + 1,
                old_rows=len(w),
                rows=len(x.window(i)),
                old_order=ex.plan_hash(w),
                order=ex.plan_hash(x.window(i)),
                **counts,
            )
        )
    total = {k: sum(x[k] for x in ledger) for k in ("old_rows", "rows", "C", "P", "D", "X")}
    ex.require(total == dict(old_rows=2259, rows=2515, C=20860, P=16763, D=5755, X=512), "Exposure")
    contract = dict(
        v22_manifest_sha256=ex.read(ROOT / plan["reference_plan"])["data_manifest_sha256"],
        rows_manifest_sha256=plan["prepared"]["rows_manifest_sha256"],
        x_manifest_sha256=ex.digest(source.HERE / "X_MANIFEST.json"),
        stream="training",
        ledger_sha256=ex.plan_hash(ledger),
    )
    receipt = dict(
        status="REAL_SCHEDULE_ONLY_NO_MODEL",
        inputs=contract,
        data_sha256=ex.plan_hash(contract),
        total=total,
        arms={r: b.manifest() for r, b in pair.items()},
        ledger=ledger,
        weight_updates=0,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )
    return lookup, pair, receipt


def alternatives(groups):
    """Prospective, passive readout; do not expose these IDs as model inputs."""
    out = {}
    for group in groups:
        for row in group:
            g, n = row["target"], row["neighbor"]
            ids = (xbank.CODES[g], xbank.TITLES[g.title()], xbank.CODES[n], xbank.TITLES[n.title()])
            ex.require(
                len(set(ids)) == 4 and row["key"] not in out and row["target_ids"] == [ids[0], 2],
                "Unique, literal alternative IDs",
            )
            out[row["key"]] = ids
    return out


# An opt-in, passively recorded measurement; no additional model calls.
PALETTE = tuple(s for w in xbank.WORDS for s in (w, w.title()))
COLOR_IDS = tuple((xbank.CODES | xbank.TITLES)[w] for w in PALETTE)


@dataclass(frozen=True, slots=True, init=False)
class PaletteBook:
    """Create only from a verified bank, independent of the learner or its answers."""

    table: MappingProxyType

    def __init__(self, tokenizer, material):
        groups = training_bank(material).verify(tokenizer)
        table = {}
        for group in groups:
            for row in group:
                _, _, alternate, _ = xbank.parse(row)
                for route in bo.ROUTES:
                    view = row["views"][route]
                    table[route, row["key"]] = (
                        tuple(view["query_ids"] + row["target_ids"]),
                        tuple(view["memory_ids"]),
                        (row["target"], row["neighbor"], alternate),
                    )
        ex.require(len(table) == 512, "Every literal X endpoint")
        object.__setattr__(self, "table", MappingProxyType(table))


def _palette_roles(book, bank, i, key, ids, vocabulary):
    ex.require(type(book) is PaletteBook and (bank.route, key) in book.table, "Palette bank")
    q, m, roles = book.table[bank.route, key]
    expected = bank.row(i, key)
    g, n, _ = roles
    ex.require(
        tuple(expected["input_ids"]) == q
        and tuple(expected["memory_ids"]) == m
        and tuple(ids)
        == (xbank.CODES[g], xbank.TITLES[g.title()], xbank.CODES[n], xbank.TITLES[n.title()])
        and max(COLOR_IDS) < vocabulary,
        "Palette view, target and alternatives",
    )
    return roles


def _observe_row(owner, key, inputs, ids, roles=None):
    from latent_workspace.palette_cost import split
    from latent_workspace.readout_cost import factor, observe

    margins = []
    palette = {}

    def read(module, args, kwargs, answer):
        ex.require(
            not args and not margins and kwargs["labels"] is inputs["labels"],
            "One actual binding forward",
        )
        margins.append(observe(answer.logits, ids))
        if roles is not None:
            vals = answer.logits.detach()[0, -3, list(COLOR_IDS)].float().cpu().tolist()
            palette.update(zip(PALETTE, vals, strict=True))

    handle = owner.graph.register_forward_hook(read, with_kwargs=True)
    try:
        receipt = owner.accumulate(key, inputs)
    finally:
        handle.remove()
    ex.require(len(margins) == 1 and receipt["role"] == "binding", "Complete binding observation")
    b, s, t = margins[0]
    cost = factor(b, s, t, full_nll=receipt["word_nll"])
    if roles is not None:
        full = split(palette, *roles, full_nll=receipt["word_nll"])
        ex.require(
            abs(full["outside_palette"] + full["rest_of_palette"] - cost["outside"]) < 1e-5,
            "Disjoint outside mass",
        )
        cost["palette"] = dict(address=roles, logits=palette, **full)
    return receipt | dict(
        word_cost=dict(
            ids=list(ids),
            lower_margin=b,
            title_shift=s,
            neighbor_title_shift=t,
            **cost,
        )
    )


def step(owner, lookup, guard, *, observe_ids=None, book=None, meter_width=8):
    """A single window only. The parent must own its admission, guards and receipts."""
    from latent_workspace.native_owner import NativeFullUpdateOwner
    from latent_workspace.teacher_targets import batch

    ex.require(
        type(owner) is NativeFullUpdateOwner and type(owner.binding) is bo.BindingBank,
        "An admitted binding owner is required",
    )
    i = owner.completed_steps
    bank = owner.binding
    plan = bank.window(i)
    device = next(owner.model.parameters()).device
    roles, opponents = {}, {}
    ex.require(book is None or observe_ids is not None, "Palette requires registered opponents")
    if observe_ids is not None:
        vocabulary = owner.graph.host.head.out_features
        # The small synthetic owner has no literal compass words. Real X rows must
        # check the full meaning of the four IDs even when logging only four.
        ex.require(book is not None or vocabulary < min(COLOR_IDS), "Verified palette required")
        ex.require(type(meter_width) is int and meter_width in (4, 8), "Meter width")
        for key, _ in bank.trailer(i):
            ids = opponents[key] = tuple(observe_ids[key])
            ex.require(
                len(ids) == 4
                and len(set(ids)) == 4
                and all(type(k) is int and 0 <= k < owner.graph.host.head.out_features for k in ids)
                and ids[0] == bank.row(i, key)["labels"][-2],
                "Bound word and three alternatives",
            )
            if book is not None:
                address = _palette_roles(book, bank, i, key, ids, vocabulary)
                if meter_width == 8:
                    roles[key] = address
    guard("begin")
    owner.begin_window(plan)
    out = []
    for j, (key, n) in enumerate(plan):
        row = bank.row(i, key) if key.startswith("x/") else lookup[key]
        ex.require(row["key"] == key and row["supervised_tokens"] == n, "Declared row")
        guard(f"before:{j}")
        inputs = batch(row, device)
        out.append(
            _observe_row(owner, key, inputs, opponents[key], roles.get(key))
            if key.startswith("x/") and observe_ids is not None
            else owner.accumulate(key, inputs)
        )
        guard(f"after:{j}")
    guard("before_step")
    receipt = owner.step()
    guard("after_step")
    return out, receipt


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--material", choices=("x1", "x2"), required=True)
    args = parser.parse_args()
    ex.require(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "Hide CUDA for data replay")
    print(json.dumps(prepare(args.tokenizer, material=args.material)[2], sort_keys=True))
