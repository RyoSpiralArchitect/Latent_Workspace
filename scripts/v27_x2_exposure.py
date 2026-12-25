"""Input-only X2 time audit, no schedule mutation or execution interface."""

import json
import sys
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path
from statistics import fmean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_x2_witness as obs  # noqa: E402

bank = obs.bank
FIELDS = ("link", "tag", "slot")
BITS = (4, 2, 1)
PROJECTIONS = (
    "record",
    "question",
    "q_memory_bag",
    "q_inline_bag",
    "q_no_links",
    "q_no_fact_labels",
    "no_query_name",
    "no_ordinal",
    "q_no_values",
)
SIZES = (1, 4, 8, 16, 32)
BASE = (BITS,) * 4


def paired(rows):
    by_id = {bank.entry(x): x for x in rows}
    for field in (*FIELDS, "side", "layout", "subject"):
        for x in rows:
            if x[field] or (field == "slot" and x["side"]):
                continue
            y = bank.twin(x, by_id, field)
            yield field, x, y


def single_cube():
    """Index p[vertex] = block position; 4 update positions per block."""
    histogram = Counter()
    for p in permutations(range(8)):
        gaps = [
            tuple(4 * abs(p[q] - p[q ^ axis]) for q in range(8) if not q & axis) for axis in BITS
        ]
        means = tuple(sorted(sum(ds) // 4 for ds in gaps))
        histogram[means, max(map(max, gaps))] += 1
    best_sum = min(sum(k[0]) for k in histogram)
    best_axis = min(max(k[0]) for k in histogram)

    return dict(
        count=sum(histogram.values()),
        minimum_sum=best_sum,
        largest_axis_at_minimum_sum=min(max(k[0]) for k in histogram if sum(k[0]) == best_sum),
        minimum_worst_axis=best_axis,
        best_axis_profiles=sorted(set(k[0] for k in histogram if max(k[0]) == best_axis)),
        shortest_tail_at_minimax=min(k[1] for k in histogram if max(k[0]) == best_axis),
        shortest_tail=min(k[1] for k in histogram),
    )


def positions(mapping):
    """Each cluster can rename the three block bits, preserving every trailer intact."""
    placement = []
    for group in range(32):
        block, family = divmod(group, 4)
        moved = sum(new for old, new in zip(BITS, mapping[family], strict=True) if block & old)
        placement.append(moved * 4 + family)
    obs.need(sorted(placement) == list(range(32)), "slot bijection")
    return placement


def alternatives():
    options = list(product(permutations(BITS), repeat=4))

    def losses(opt):
        avg = tuple(fmean(v) * 4 for v in zip(*opt, strict=True))
        return max(avg), -min(avg)

    bound = min(map(losses, options))
    winners = [o for o in options if losses(o) == bound]

    # No score from a model, no use of C, no test outcomes. Prefer fewer moved
    # groups, then the smaller mean link lag, then lexicographic.
    def order(o):
        return (sum(m != i for i, m in enumerate(positions(o))), fmean(v[0] for v in o), o)

    pick = min(winners, key=order)
    return pick, dict(
        total=len(options),
        minimax=bound[0],
        maximized_shortest=-bound[1],
        tied=len(winners),
        tied_minimax=sum(losses(o)[0] == bound[0] for o in options),
        moved=order(pick)[0],
    )


def project(rows, steps, w):
    def score(group):
        return dict(
            fitted=sum(max(c.values()) for c in group.values()),
            total=sum(sum(c.values()) for c in group.values()),
        )

    result = {}
    views = [bank.project(x) for x in rows]
    for mode in PROJECTIONS:
        scopes = {}
        for size in SIZES:
            cells = defaultdict(Counter)
            weighted = defaultdict(Counter)
            for x, inputs in zip(rows, views, strict=True):
                window = steps[x["group"]]
                key = (window // size, inputs[mode])
                cells[key][x["target"]] += 1
                weighted[key][x["target"]] += 1 / w[window]["C"]
            credit = score(weighted)
            scopes[str(size)] = dict(
                hits=score(cells)["fitted"],
                n=len(rows),
                fraction_C_weighted=credit["fitted"] / credit["total"],
            )
        result[mode] = scopes
    return result


def read(rows, ledger, mapping):
    steps = positions(mapping)
    gaps = defaultdict(list)
    for field, x, y in paired(rows):
        a, b = steps[x["group"]], steps[y["group"]]
        gaps[field].append(abs(a - b))
    for i, field in enumerate(FIELDS):
        obs.need(
            max(gaps[field]) <= 16 and fmean(gaps[field]) == 4 * fmean(w[i] for w in mapping),
            "measured lag",
        )
    weights = defaultdict(Counter)
    for r in rows:
        step = steps[r["group"]]
        for feature in ("target", "slot", "link", "tag", "subject", "repeated_on_other"):
            weights[feature][str(r[feature])] += 1 / ledger[step]["C"]
    return dict(
        axis_bits=mapping,
        observed_step_gaps={
            name: dict(n=len(times), mean=fmean(times), hist=dict(Counter(times)))
            for name, times in gaps.items()
        },
        normalized_coefficients={
            name: {k: v / sum(f.values()) for k, v in f.items()} for name, f in weights.items()
        },
        lookups=project(rows, steps, ledger),
    )


def measure():
    raw = (bank.HERE / "X.jsonl").read_bytes()
    manifest = json.loads((bank.HERE / "X_MANIFEST.json").read_bytes())
    obs.need(bank.sha(raw) == manifest["body"], "X2 material drift")
    rows = list(map(json.loads, raw.splitlines()))
    ledger = obs.schedule()["ledger"]
    groups = [rows[i : i + 8] for i in range(0, len(rows), 8)]
    obs.census(groups, ledger)
    best, selection = alternatives()
    scales = [16 / w["C"] for w in ledger]
    return dict(
        status="COUNTERFACTUAL_ORDER_ARITHMETIC_ONLY",
        updates=0,
        bank_sha256=bank.sha(raw),
        ledger_sha256=obs.LEDGER,
        axes=FIELDS,
        single_cluster=single_cube(),
        bit_permutations=selection,
        X_over_C=dict(min=min(scales), max=max(scales), mean=fmean(scales)),
        frozen=read(rows, ledger, BASE),
        illustration=read(rows, ledger, best),
    )


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", required=True, type=Path)
    args = ap.parse_args()
    stats = measure()
    with args.out.open("x") as f:
        f.write(json.dumps(stats, indent=2, sort_keys=True) + "\n")
    print(stats["status"])
