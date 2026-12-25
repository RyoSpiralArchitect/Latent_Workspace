"""Offline audit of the prespecified write design. No model, optimizer, or torch imports."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import read_v27_matched_swap as old  # noqa: E402
import v27_write_panel as p  # noqa: E402
from run_v27_binding_calibration import need, write_new  # noqa: E402


def extend(r, row, tok):
    a = old.score(r, row, tok)
    g, n = r["gold"], r["neighbor"]
    z = row["first_decision"]["alternatives"]
    pair = {k: max(z[k], z[k.title()]) for k in (g, n)}
    palette = p.panel.base.ALTERNATIVES
    first = next((x for x, y in palette.items() if y == a["first"]), None)
    return a | dict(
        family=pair[g] - pair[n],
        title=z[g.title()] - z[n.title()],
        first_word=first,
        two_tokens=int(len(row["token_ids"]) == 2 and row["stop_reason"] == "eos"),
        gold=g,
        neighbor=n,
    )


def check_lineage(name, d, r, s, states, row, natural):
    def digest(x):
        return isinstance(x, str) and re.fullmatch("[0-9a-f]{64}", x)

    need(digest(row["logits"]), "logits hash")
    m = row["natural_mlp"]
    pulse = row["pulse"]
    if not d:
        keys = {f"R{i}" for i in p.RESIDUALS} | {f"{k}{i}" for k in "AM" for i in p.BLOCKS}
        need(
            m is None
            and set(pulse) == {"states"}
            and set(pulse["states"]) == keys
            and all(map(digest, pulse["states"].values())),
            "clean capture",
        )
        states[r] = pulse["states"]
    elif name == "R":
        need(
            m is None and pulse == dict(before=states[r][f"R{d}"], inserted=states[s][f"R{d}"]),
            "residual lineage",
        )
    else:
        own, other = states[r], states[s]
        expected = {
            "A": "recomputed",
            "AC": own[f"M{d}"],
            "M": other[f"M{d}"],
            "AM": other[f"M{d}"],
        }
        need(
            digest(m)
            and pulse
            == dict(
                incoming=own[f"R{d - 1}"],
                attention=(other if "A" in name else own)[f"A{d}"],
                mlp=expected[name],
            ),
            "write lineage",
        )
        if name == "M" or r == s:
            need(m == own[f"M{d}"], "recipient MLP")
        if "A" in name:
            need(natural.setdefault((d, r, s), m) == m, "matched natural MLP")


def analysis(raw, obs, tok):
    need(len(obs) == p.COUNT, "whole census only")
    phases, records = [], []
    kinds = Counter()
    for group in p.groups(raw):
        route, rs = group
        clean, states, natural, tails = {}, {}, {}, {}
        for op in p.operations():
            kind, site, d, r, s = op
            i = len(records)
            row = obs[i]
            spec = p.condition(group, op)
            need(row["index"] == i and all(row[k] == v for k, v in spec.items()), "ordered write")
            check_lineage(site, d, r, s, states, row, natural)
            a = extend(rs[r], row, tok)
            if not d:
                clean[r] = row
            if r == s:
                need(
                    row["logits"] == clean[r]["logits"]
                    and all(
                        row[k] == rs[r][k]
                        for k in ("first_decision", "text", "token_ids", "stop_reason")
                    ),
                    "self or parent drift",
                )
            ref = tails.setdefault((r, a["first"]), i)
            need(
                row["tail_ref"] == ref
                and all(obs[ref][k] == row[k] for k in ("token_ids", "text", "stop_reason")),
                "recipient-local suffix",
            )
            n = len(row["token_ids"]) if ref == i else 1
            phases.extend(f"generation:{i}:{j}" for j in range(n))
            kinds[kind] += 1
            records.append(
                dict(
                    spec,
                    index=i,
                    line=rs[r]["line"],
                    card=rs[r]["card"],
                    overlap=rs[r]["overlap"],
                    **a,
                )
            )
    need(len(records) == p.COUNT, "exact census")
    return phases, dict(kinds=dict(kinds), records=records)


MEASURES = (
    "binding",
    "binding_bal",
    "family",
    "title",
    "spelling",
    "spelling_bal",
    "first_gold",
    "bare",
    "strict",
)


def rate(values):
    return dict(
        mean=mean(values), negative=sum(x < 0 for x in values), positive=sum(x > 0 for x in values)
    )


def summarize(records):
    clean = {(x["route"], x["recipient"]): x for x in records if not x["depth"]}
    levels = defaultdict(list)
    for x in records:
        k = x["kind"]
        if k in ("clean", "self"):
            continue
        a, b = (clean[x["route"], x[t]] for t in ("recipient", "donor"))
        if k == "layout":
            k = "layout." + x["card"] + "." + x["overlap"]
            sign = 1
        elif k == "name":
            sign = 1 if a["card"] == "current pass" else -1
        else:
            sign = 1 if a["overlap"] == "none" else -1
        key = f"{x['cohort']}/{x['route']}/line{x['line']}/{k}"
        levels[key, x["site"], x["depth"]].append((a, b, x, sign))
    sections = defaultdict(dict)

    for (key, site, d), items in levels.items():
        layout = "/layout." in key
        need(len(items) == (8 if layout else 16), "directions per layout")
        pos = [t for t in items if t[3] == 1]
        neg = [t for t in items if t[3] == -1]
        need(
            len(pos) == 8
            and (layout or [x[0]["recipient"] for x in pos] == [x[1]["recipient"] for x in neg]),
            "matched reciprocal order",
        )
        metrics = {}
        for m in MEASURES:
            f = [x[m] - a[m] for a, b, x, s in pos]
            rev = [a[m] - x[m] for a, b, x, s in neg]
            paired = f if layout else [(u + v) / 2 for u, v in zip(f, rev, strict=True)]
            metrics[m] = dict(
                clean=mean(b[m] - a[m] for a, b, x, s in pos),
                forward=mean(f),
                reverse_oriented=mean(rev) if rev else None,
                transfer=rate(paired),
            )

        def outcomes(entries):
            return dict(
                n=len(entries),
                correct_before=sum(a["bare"] for a, b, x, s in entries),
                rescued=sum(not a["bare"] and x["bare"] for a, b, x, s in entries),
                broken=sum(a["bare"] and not x["bare"] for a, b, x, s in entries),
                broken_to_neighbor=sum(
                    a["bare"] and x["label"] == "neighbor" for a, b, x, s in entries
                ),
                stable_damage=sum(
                    a["bare"] and b["bare"] and not x["bare"] for a, b, x, s in entries
                ),
                stable_n=sum(a["bare"] and b["bare"] for a, b, x, s in entries),
                ties=sum(x["ties"] > 1 for a, b, x, s in entries),
                transitions=dict(Counter(a["label"] + "->" + x["label"] for a, b, x, s in entries)),
                stops=dict(Counter(x["stop_reason"] for a, b, x, s in entries)),
            )

        sections[key][f"{site}{d}"] = dict(
            metrics=metrics, forward=outcomes(pos), reverse=outcomes(neg)
        )
    need(
        len(sections) == 88 and all(len(v) == len(p.SITES) for v in sections.values()), "all strata"
    )
    return dict(sections)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("folder", "parent", "tokenizer", "window", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--terminal", required=True)
    args = parser.parse_args()
    data = old.audit(
        args.folder,
        args.parent,
        p.panel.form.tokenizer(args.tokenizer),
        args.source,
        args.terminal,
        args.window,
        protocol=p,
        replay=analysis,
    )
    data["sections"] = summarize(data["records"])
    write_new(args.report, data)
    print(json.dumps({k: v for k, v in data.items() if k not in ("records", "sections")}))
