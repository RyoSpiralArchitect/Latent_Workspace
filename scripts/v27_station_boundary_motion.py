"""Post-plan decompositions on existing BOUNDARY01 outputs. No inference."""

import argparse
import hashlib
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_pilot as native  # noqa: E402
import report_v27_station_boundary as pub  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

A, B, SITES = pub.A, pub.B, pub.BITS
THE = 1183


def sign(x):
    return "+" if x > 0 else "-" if x < 0 else "="


def positions(rows, route):
    """Within *one* platform, ND stays fixed when moving the fact, unlike record_blocks."""
    groups = defaultdict(dict)
    for d in rows:
        block = groups[d["log"], d["entity"]]
        need(d["site"] not in block, "duplicate site")
        block[d["site"]] = d
    need(len(groups) == 64, "named platforms within logs")
    for block in groups.values():
        need(set(block) == set(SITES), "all sites")
        for j in "01":
            x, y = block["0" + j], block["1" + j]
            need(
                (x["question"], x["words"], x["original_first"])
                == (y["question"], y["words"], y["original_first"])
                and x["fact_flip"] != y["fact_flip"],
                "same question and words relocated",
            )
        for nd in SITES:
            yield block, nd, [block[s][route][nd] for s in SITES]


def summarize(deltas):
    def count(k):
        return Counter(sign(row[k]) + sign(row[k + 2]) for row in deltas)

    return dict(
        n=len(deltas),
        first=count(0),
        second=count(1),
        first_larger_than_sibling_both_rows=Counter(
            sign(x) + sign(z) for x, y, z, w in deltas if abs(x) > abs(y) and abs(z) > abs(w)
        ),
        mean_by_site=[round(mean(col), 9) for col in zip(*deltas, strict=True)],
        first_above_minus_below=Counter(sign(x - z) for x, _, z, _ in deltas),
    )


def outside(x):
    return 1 - (x["p_target"] + x["p_neighbor"])


def paired(rows, route):
    groups = defaultdict(list)
    costs = Counter()
    for block, nd, col in positions(rows, route):
        tags = [
            "all",
            "nd" + nd,
            "id" + str(block["00"]["frame"]),
            "distinct" + str(block["00"]["distinct"]),
        ]
        for m in ("G", "F", "first", "bare", "p_target"):
            delta = [u[B][m] - u[A][m] for u in col]
            for tag in tags if m == "G" else ["all"]:
                groups[m + "/" + tag].append(delta)
        x, y = col[2][A], col[2][B]
        if x["bare"] and not y["bare"]:
            costs["loss"] += 1
            costs["unique_top_both"] += x["ties"] == y["ties"] == 1
            costs["neighbor_only"] += (
                y["text"].lower() == y["neighbor"] and block["10"]["sources"]["N"] == "N"
            )
            costs["second_right_B"] += col[3][B]["bare"]
    return {
        "matched": {k: summarize(v) for k, v in groups.items()},
        "lower_first_bare": costs,
    }


def named_masses(rows, tokenizer, path):
    """Re-read the sealed full vectors. Do not infer prompt-order matches."""
    import numpy as np

    expected = json.loads((pub.PLAN / "FINISHED.json").read_bytes())["files"]["PULSES.jsonl"]
    with path.open("rb") as f:
        need(hashlib.file_digest(f, "sha256").hexdigest() == expected["sha256"], "pulse hash")
    tok = pub.a.inp.st.tokenizer(tokenizer)
    need(tok.id_to_token(THE) == "▁The", "named token")
    words = {w for d in rows for w in d["words"].values()}
    ids = {}
    for word in words:
        forms = [tok.encode(" " + s, add_special_tokens=False).ids for s in (word, word.title())]
        need(all(len(f) == 1 for f in forms), "single-token forms")
        ids[word] = {f[0] for f in forms}
    reserved = set().union(*ids.values())
    need(len(reserved) == 2 * len(words) and THE not in reserved, "distinct forms")
    source = {}
    for d in rows:
        w = d["words"]
        pair = ids[w["T"]] | ids[w["N"]]
        other = (ids[w["O"]] | ids[w["D"]]) - pair
        for t in pub.ROUTES:
            for nd in SITES:
                for g in (A, B):
                    x = d[t][nd][g]
                    need(x["key"] not in source, "repeated key")
                    source[x["key"]] = x, sorted(pair), sorted(other)
    masses = {}
    with path.open("rb") as f:
        for i, pulse in enumerate(map(json.loads, f)):
            key = pulse["key"]
            need(key in source and pulse["index"] == i, "unknown key or pulse order")
            x, pair, other = source.pop(key)
            v = native.vector(pulse["first"]).astype(np.float64)
            need(
                pulse["token_ids"] == x["token_ids"] and int(v.argmax()) == x["top_id"],
                "same native choice",
            )
            p = np.exp(v - v.max())
            p /= p.sum()
            need(
                math.isclose(1 - float(p[pair].sum()), outside(x), abs_tol=1e-13),
                "full and compact mass",
            )
            masses[key] = float(p[THE]), float(p[other].sum())
    need(not source and len(masses) == 4096, "every native first step")
    return masses


def changes(pairs):
    a, b = zip(*pairs, strict=True)
    return dict(
        n=len(a),
        mean=[round(mean(x), 10) for x in (a, b)],
        median=[round(median(x), 10) for x in (a, b)],
        change=Counter(sign(y - x) for x, y in pairs),
    )


def budgets(rows, route, masses):
    groups = defaultdict(list)
    for d in rows:
        for b in SITES:
            pair = [d[route][b][g] for g in (A, B)]
            for tag in ("all", d["site"]):
                groups[tag].append(pair)
    result = {}
    for tag, pairs in groups.items():
        if masses is None:
            result[tag] = dict(
                outside=changes([(outside(x), outside(y)) for x, y in pairs]),
                the_top=[sum(p[i]["top_id"] == THE for p in pairs) for i in (0, 1)],
                relative_by_absolute=Counter(
                    sign(y["G"] - x["G"]) + sign(y["p_target"] - x["p_target"]) for x, y in pairs
                ),
            )
        else:
            result[tag] = {
                name: changes([tuple(masses[z["key"]][i] for z in pair) for pair in pairs])
                for i, name in enumerate(("the", "other_row_exclusive"))
            }
    return result


def products(path, pulses):
    root = pub.PLAN
    rows, _ = pub.restore(root, path, (root / "FIRST_METRICS.jsonl").read_bytes())
    results = {
        "MOTION.json": {
            t: dict(**paired(rows, t), budgets=budgets(rows, t, None)) for t in pub.ROUTES
        }
    }
    if pulses is not None:
        masses = named_masses(rows, path, pulses)
        results["OUTSIDE.json"] = {t: budgets(rows, t, masses) for t in pub.ROUTES}
    return {
        name: pub.a.px.pilot.pretty(
            dict(
                status="POST_PLAN_DESCRIPTIVE",
                terminal=pub.TERMINAL,
                sites=list(SITES),
                gaps=[A, B],
                named_token=THE,
                routes=routes,
            )
        )
        for name, routes in results.items()
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--pulses", type=Path)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    need(args.verify_only or args.pulses, "no export without closed vectors")
    blobs = products(args.tokenizer, args.pulses)
    for name, data in blobs.items():
        dest = pub.PLAN / name
        if not args.verify_only:
            with dest.open("xb") as out:
                out.write(data)
        need(dest.read_bytes() == data, "motion replay")
    print(json.dumps({name: sha(data) for name, data in blobs.items()}, sort_keys=True))
