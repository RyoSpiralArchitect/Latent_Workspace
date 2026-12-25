"""Validate every path, suffix and forward offline. No inference or torch imports."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import read_v27_matched_swap as audit  # noqa:E402
import read_v27_writes as old  # noqa:E402
import v27_x2_path_panel as p  # noqa:E402
from run_v27_binding_calibration import need, write_new  # noqa:E402


def valid(v):
    return isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) is not None


def lineage(op, row, states, prefixes, reads, mlps):
    _, site, d, r, s = op
    z = row["reader"]
    m = row["natural_mlp"]
    pulse = row["pulse"]
    need(valid(row["logits"]), "vocabulary hash")
    if not d:
        keys = {f"R{i}" for i in p.RESIDUALS} | {f"{c}{i}" for c in "AM" for i in p.BLOCKS}
        need(
            set(pulse) == {"states"}
            and set(pulse["states"]) == keys
            and all(map(valid, pulse["states"].values())),
            "capture",
        )
        states[r] = pulse["states"]
    a, b = states[r], states[s]
    if site in ("clean", "R", "K"):
        need(
            m is None
            and set(z) == {"input", "prefix", "used", "natural", "mlp", "out"}
            and all(map(valid, z.values())),
            "observed reader",
        )
        need(prefixes.setdefault(r, z["prefix"]) == z["prefix"], "recipient prefix")
        if d:
            need(pulse == dict(before=a[f"R{d}"], inserted=b[f"R{d}"]), "early replacement")
            if d == 19:
                need(z["input"] == b["R19"], "last input to reader")
        if r == s:
            need(
                z
                == dict(
                    input=a["R19"],
                    prefix=prefixes[r],
                    used=a["A20"],
                    natural=a["A20"],
                    mlp=a["M20"],
                    out=a["R20"],
                ),
                "identity read",
            )
        if site == "K":
            raw = reads[d, r, s]
            need(
                z["input"] == raw["input"]
                and z["natural"] == raw["natural"]
                and z["used"] == a["A20"],
                "reader clamp",
            )
        else:
            need(z["natural"] == z["used"], "reader natural")
            reads[d, r, s] = z
        need(mlps.setdefault((20, r, z["input"], z["used"]), z["mlp"]) == z["mlp"], "reader MLP")
        return

    need(z is None and valid(m), "local write observation")
    if site in ("I", "V"):
        src = reads[d, s, r] if site == "V" else reads[d, r, s]
        used = src["natural"]
        layer = 20
        want = "recomputed"
    else:
        layer = d
        used = (a if site == "M" else b)[f"A{d}"]
        want = {"A": "recomputed", "AC": a[f"M{d}"], "AM": b[f"M{d}"], "M": b[f"M{d}"]}[site]
    incoming = a[f"R{layer - 1}"]
    need(pulse == dict(incoming=incoming, attention=used, mlp=want), "write lineage")
    if r == s or site == "M":
        need(m == a[f"M{layer}"], "original MLP")
    need(mlps.setdefault((layer, r, incoming, used), m) == m, "path-dependent MLP")


def analysis(raw, obs, tok):
    need(len(obs) == p.COUNT, "whole census only")
    phases, records = [], []
    kinds = Counter()
    for group in p.groups(raw):
        route, rs = group
        clean, states, prefixes, reads, mlps, tails = {}, {}, {}, {}, {}, {}
        for op in p.operations():
            kind, site, d, r, s = op
            i = len(records)
            row = obs[i]
            spec = p.condition(group, op)
            need(row["index"] == i and all(row[k] == v for k, v in spec.items()), "ordered paths")
            lineage(op, row, states, prefixes, reads, mlps)
            parsed = old.extend(rs[r], row, tok)
            if not d:
                clean[r] = row
            if r == s:
                need(
                    row["logits"] == clean[r]["logits"]
                    and all(
                        row[k] == rs[r][k]
                        for k in ("first_decision", "text", "token_ids", "stop_reason")
                    ),
                    "self or parent",
                )
            ref = tails.setdefault((r, parsed["first"]), i)
            need(
                row["tail_ref"] == ref
                and all(row[k] == obs[ref][k] for k in ("token_ids", "text", "stop_reason")),
                "recipient suffix",
            )
            phases.extend(
                f"generation:{i}:{j}" for j in range(len(row["token_ids"]) if ref == i else 1)
            )
            kinds[kind] += 1
            a = rs[r]
            records.append(
                dict(
                    spec,
                    index=i,
                    line=a["line"],
                    card=a["card"],
                    overlap=a["overlap"],
                    owner=a["owner"],
                    other_slot=a["other_slot"],
                    **parsed,
                )
            )
    need(
        kinds
        == dict(
            clean=768, self=15360, owner=15360, slot=15360, **dict.fromkeys(p.prior.EDGES, 5120)
        ),
        "path census",
    )
    return phases, dict(kinds=dict(kinds), records=records)


def main():
    parser = argparse.ArgumentParser()
    for key in ("folder", "parent", "tokenizer", "window", "report"):
        parser.add_argument("--" + key, required=True, type=Path)
    parser.add_argument("--source", required=True)
    parser.add_argument("--terminal", required=True)
    args = parser.parse_args()
    data = audit.audit(
        args.folder,
        args.parent,
        p.panel.form.tokenizer(args.tokenizer),
        args.source,
        args.terminal,
        args.window,
        protocol=p,
        replay=analysis,
    )
    write_new(args.report, data)
    print(json.dumps({k: v for k, v in data.items() if k != "records"}))


if __name__ == "__main__":
    main()
