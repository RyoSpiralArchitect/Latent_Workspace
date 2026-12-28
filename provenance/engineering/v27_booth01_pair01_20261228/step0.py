"""Replay old route bounds on each complete body. No interpolation search.

The first logit average has no continuation. The selector sees correctness
and is not a router. No route manipulation or call to any learner.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "v28_booth_route_bounds01_20261226"
sys.path[:0] = [str(PRIOR), str(HERE.parents[2] / "scripts")]
import analyze_v27_booth_pair as pair  # noqa: E402
import full_vectors as prior  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

bounds = prior.bounds
INLINE, WS = pair.ROUTES
FLOW = pair.a.flow
SEAL_O = "625771efa61a7b69835602ee92c186ded96e487af010b16aa3d0e44b2fc6f84c"


def cells_for(view, labels):
    out = []
    for k, q, r in sorted(view):
        if r != INLINE:
            continue
        x, y = (view[k, q, t] for t in (INLINE, WS))
        target = labels[k, q, r]["answer_ids"]
        need(labels[k, q, WS]["answer_ids"] == target, "same target IDs")
        out.append(
            dict(factors=k, query=q, keys=[x["key"], y["key"]], **bounds.combine(x, y, target))
        )
    need(len(out) == 5120, "question keys")
    return out


def witnesses(raw, manifest, rows, view):
    need(raw.stat().st_size == manifest["bytes"], "closed pulse size")
    found = {}
    partners = {}
    joint = {key: i for i, row in enumerate(rows) for key in row["keys"]}
    pin = hashlib.sha256()
    with raw.open("rb") as f:
        for index, (line, x) in enumerate(zip(f, view.values(), strict=True)):
            pin.update(line)
            vec = prior.decode(line, index, x)
            i = joint[x["key"]]
            if x["route"] == INLINE:
                need(i not in partners, "unique inline vector")
                partners[i] = vec
            else:
                need(i in partners and i not in found, "route pair")
                mean = prior.witness(partners.pop(i), vec, list(dict(x["logits"])))
                found[i] = dict(keys=rows[i]["keys"], **mean)
    need(
        not partners and len(found) == 5120 and pin.hexdigest() == manifest["sha256"],
        "full vectors",
    )
    return [found[i] for i in range(len(rows))]


def one_body(view, labels, rows, extras, fixed):
    lookup = {x["key"]: x for x in view.values()}
    pre = {}
    for kind in pair.panel.KINDS:
        cases = [x for x in rows if x["query"][0] == kind]
        stat = dict(
            all=bounds.tally(cases),
            groups=[bounds.tally([x for x in cases if x["factors"][0] == g]) for g in (0, 1)],
        )
        if kind != "link":
            stat.update(
                ordinals=[bounds.tally([x for x in cases if x["query"][2] == j]) for j in (0, 1)],
                crossed={
                    f"{g}:{j}": bounds.tally(
                        [x for x in cases if x["factors"][0] == g and x["query"][2] == j]
                    )
                    for g in (0, 1)
                    for j in (0, 1)
                },
            )
        pre[kind] = stat
    composed = [x for x in rows if x["query"][0] == "composed"]
    choice = {
        k: bounds.group_units(composed, fixed, k == "assignment") for k in ("edit", "assignment")
    }
    # Retain only the arithmetic rows; prior.score's outer metadata refers to O alone.
    mean = prior.score(rows, labels, lookup, extras)["rows"]
    return dict(rows=pre, **choice, mean=mean)


def reproduce_o(view, labels, fixed, rows, extra):
    pin = pair.reader.run.digest
    need(
        pin(PRIOR / "BOUNDS.json") == prior.COMPACT and pin(PRIOR / "MEAN.json") == SEAL_O,
        "O bounds",
    )
    old = json.loads((PRIOR / "BOUNDS.json").read_bytes())
    prev = json.loads((PRIOR / "MEAN.json").read_bytes())
    need(sha(b"".join(map(encoded, rows))) == old["cells_sha256"], "O cells")
    need(sha(b"".join(map(encoded, extra))) == prev["table_sha256"], "O vectors")
    report = one_body(view, labels, rows, extra, fixed)
    pair.reader.ensure(
        report,
        dict(
            rows=old["rows"], edit=old["edit"], assignment=old["assignment"], mean=prev["rows"]
        ),
        "same arithmetic as O",
    )
    return report


def flows(cases):
    out = {}
    for x, y in pair.COMPARISONS:
        rows = zip(cases[x], cases[y], strict=True)
        matched = list(rows)
        need(all(p["keys"] == q["keys"] for p, q in matched), "paired ceiling keys")
        out[x + "_to_" + y] = {
            field: FLOW((s[field], t[field]) for s, t in matched)
            for field in ("either_first", "either_bare", "mean_first", "same_wrong_id")
        }
    return out


def diagnose(base, extras, labels):
    def item(cell, extra):
        (k, q) = cell["factors"], cell["query"]
        need(cell["keys"] == extra["keys"], "witness")
        return dict(
            keys=cell["keys"],
            factors=k,
            query=q,
            either_first=any(cell["first"]),
            either_bare=any(cell["bare"]),
            same_wrong_id=cell["wrong"] == "same_id",
            mean_first=extra["winners"][0] in labels[k, q, INLINE]["answer_ids"],
        )

    items = {m: [item(c, e) for c, e in zip(base[m], extras[m], strict=True)] for m in pair.BODIES}

    def part(kind, pos=None):
        return {
            m: [v for v in rows if v["query"][0] == kind and (pos is None or v["query"][2] == pos)]
            for m, rows in items.items()
        }

    tab = {kind: flows(part(kind)) for kind in pair.panel.KINDS}
    tab["composed_per_ordinal"] = [flows(part("composed", j)) for j in (0, 1)]
    for name, both in (("edits", False), ("assignments", True)):

        def units(rows):
            bundles = {}
            for item_ in rows:
                k = item_["factors"]
                key = pair.panel.flip(k, "edit") if k[7] else k
                if both and key[1]:
                    key = pair.swap(key)
                bundles.setdefault(key, []).append(item_)
            need(len(bundles) == (128 if both else 256), "number of bundles")
            result = []
            for key, sub in sorted(bundles.items()):
                need(len(sub) == (16 if both else 8), "unit size")
                result.append(
                    dict(
                        keys=key,
                        **{
                            f: all(v[f] for v in sub)
                            for f in ("either_first", "either_bare", "mean_first")
                        },
                        same_wrong_id=any(v["same_wrong_id"] for v in sub),
                    )
                )
            return result

        tab[name] = flows({m: units(c) for m, c in part("composed").items()})
    return tab


def compute(labels, data, raw_root, folder):
    fixed = pair.eligibility(labels, data["O"])
    base = {}
    extras = {}
    reports = {}
    products = {}
    for m in pair.BODIES:
        view = data[m]
        base[m] = cells_for(view, labels)
        if m == "O":
            extras[m] = list(pair.reader.lines(PRIOR / "MEAN_WITNESSES.jsonl"))
            reports[m] = reproduce_o(view, labels, fixed, base[m], extras[m])
            continue
        fname = m + "_MEAN_WITNESSES.jsonl"
        if raw_root:
            manifest = pair.reader.run.read(HERE / "compact" / (m + "_FINISHED.json"))["files"][
                "PULSES.jsonl"
            ]
            extras[m] = witnesses(raw_root / m / "PULSES.jsonl", manifest, base[m], view)
        else:
            extras[m] = list(pair.reader.lines(folder / fname))
        products[fname] = b"".join(map(encoded, extras[m]))
        reports[m] = one_body(view, labels, base[m], extras[m], fixed)
    products["ROUTE_LIMITS.json"] = pair.pretty(
        dict(
            bodies=reports,
            paired=diagnose(base, extras, labels),
            note=(
                "Within-body selectors see correctness. Equal means choose only the first ID. "
                "Shared wrong ID at unit level means at least one such question in the unit."
            ),
            witnesses={f: sha(v) for f, v in products.items()},
            readback=pair.reader.run.digest(HERE / "compact/READBACK.json"),
            prior_mean=SEAL_O,
            prior_bounds=prior.COMPACT,
            scope="Step 0 only; same development panel, not a router or an observed continuation.",
            updates=0,
            model_calls=0,
            new_sequences=0,
            winner="none",
            non_regression="NOT_ESTABLISHED",
            old_gate="FAIL",
        )
    )
    return products


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--readback-sha256", required=True)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    need(not args.write or args.raw, "new witnesses require raw vectors")
    _, labels, data, _ = pair.validate_compact(
        HERE / "compact", args.tokenizer, args.readback_sha256
    )
    folder = HERE / "bounds"
    products = compute(labels, data, args.raw, folder)
    pair.reader.write_or_compare(products, folder, args.write)
    print(json.dumps({f: sha(v) for f, v in products.items()}, sort_keys=True))
