"""Descriptive cross-tabs of the closed FT03 record. No model, fit or selection.

Run after verify_local.py training and describe.py. The optional --write only
creates an absent report. Exposures are NOT independent validation questions.
"""

import argparse
import gzip
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
BANK = HERE.parent / "v27_ft_address02_20261218" / "X.jsonl"
REPORT = HERE / "PAIRED_DIAGNOSTICS.json"
ARMS = ("I", "W")
OUTCOMES = ("neither", "W_only", "I_only", "both")


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def joined(cells, bank):
    left, right = (cells[a]["rows"] for a in ARMS)
    need(len(left) == len(right) == len(bank) == len({x["key"] for x in bank}) == 256, "census")
    fields = (
        "key",
        "target",
        "layout",
        "side",
        "cluster",
        "physical",
        "slot",
        "step",
        "question_role",
    )
    for x, y, t in zip(left, right, bank, strict=True):
        need(all(x[f] == y[f] for f in fields), "paired fields")
        need(all(x[f] == t[f] for f in fields[:5]), "input key")
        need((x["step"], x["slot"]) == (t["group"] + 1, t["slot"] + 1), "step and ordinal")
        need((x["question_role"] == "edited") == (t["subject"] == t["edited"]), "edit role")
        for r in (x, y):
            need(type(r["first"]) is bool and type(r["literal_eos"]) is bool, "boolean flags")
            need(r["first"] == ((r["winner"] or "").lower() == r["target"]), "argmax")
            need(r["literal_eos"] == (r["winner"] == r["target"] and r["teacher_eos"]), "suffix")
        yield x, y, t


def outcome(row, metric="first"):
    return OUTCOMES[2 * row[0][metric] + row[1][metric]]


def tally(rows):
    result = {}
    for metric in ("first", "literal_eos"):
        c = Counter(outcome(r, metric) for r in rows)
        result[metric] = dict(n=len(rows), **{k: c[k] for k in OUTCOMES})
    return result


def group(rows, key):
    groups = defaultdict(list)
    for row in rows:
        groups[key(row[0])].append(row)
    return {k: tally(g) for k, g in sorted(groups.items())}


def twin_rows(rows):
    """Match the same pre-update query, changing both link and fact order."""
    pool = defaultdict(dict)
    for row in rows:
        x, _, t = row
        key = x["step"], x["side"], t["question"]
        need(x["layout"] not in pool[key], "duplicate presentation")
        pool[key][x["layout"]] = row
    need(len(pool) == 128, "layout pairs")
    for layouts in pool.values():
        need(set(layouts) == {0, 1}, "missing order")
        a, b = layouts[0], layouts[1]
        lines = a[2]["record"].splitlines()
        need(b[2]["record"].splitlines() == [lines[i] for i in (1, 0, 3, 2)], "both orders")
        need(a[0]["physical"] == [1 - k for k in b[0]["physical"]], "both lines")
        need(a[0]["target"] == b[0]["target"] and a[0]["slot"] == b[0]["slot"], "same target")
        yield a, b


def order_swaps(rows):
    grid, examples = Counter(), []
    for a, b in twin_rows(rows):
        u, v = outcome(a), outcome(b)
        grid[u, v] += 1
        if {u, v} == {"I_only", "W_only"}:
            examples.append([a[0]["key"], b[0]["key"]])
    return dict(
        layout0_to_layout1={u: {v: grid[u, v] for v in OUTCOMES} for u in OUTCOMES},
        strict_crossovers=examples,
    )


def fixed_metrics(archive):
    def get(arm, kind, when):
        return json.loads(archive[f"raw/arm_{arm}/{kind}_{when}.json"])["rows"]

    totals = {}
    for kind, n in (("DEV", 40), ("DDEV", 256)):
        base = get("I", kind, "BASE")
        need(base == get("W", kind, "BASE") and len(base) == n, "same start")
        final = {a: get(a, kind, "STEP32") for a in ARMS}
        need(len(set(r["key"] for r in base)) == n, "unique dev keys")
        for arm, end in final.items():
            changes = defaultdict(list)
            for x, y in zip(base, end, strict=True):
                need(x["key"] == y["key"], "dev key")
                if kind == "DEV":
                    need(x["supervised_tokens"] == y["supervised_tokens"], "denominator")
                    changes["NLL"].append((x["supervised_tokens"], x["loss_sum"], y["loss_sum"]))
                else:
                    need(x["position_types"] == y["position_types"], "KL positions")
                    changes[x["kind"]].append((len(x["kl_terms"]), x["kl_sum"], y["kl_sum"]))
            for name, items in changes.items():
                positions = sum(i[0] for i in items)
                need(positions == {"NLL": 4694, "boolq": 256, "squad": 734}[name], "positions")
                delta = [(b - a) / n for n, a, b in items]
                totals[f"{arm}/{name}"] = dict(
                    rows=len(items),
                    positions=positions,
                    base=sum(i[1] for i in items) / positions,
                    after=sum(i[2] for i in items) / positions,
                    median_row_delta_per_position=statistics.median(delta),
                    lower=sum(d < 0 for d in delta),
                    equal=sum(d == 0 for d in delta),
                    higher=sum(d > 0 for d in delta),
                )
    return totals


def report():
    def read(name):
        return json.loads((HERE / name).read_bytes())

    audit = read("ANALYSIS_READBACK.json")
    for name, value in audit["unchanged_pre_and_post_sha256"].items():
        need(digest(HERE / name) == value, "replayed outputs")
    table = read("PASSIVE.json")
    terminal = table["terminal_sha256"]
    need(terminal == read("TRAINING_REPLAY.json")["terminal_sha256"], "replayed terminal")
    raw = json.loads(gzip.decompress((HERE / "TRAINING_RECEIPTS.json.gz").read_bytes()))
    need(hashlib.sha256(raw["raw/FINISHED.json"].encode()).hexdigest() == terminal, "archive")
    cells = json.loads(gzip.decompress((HERE / "CELLS.json.gz").read_bytes()))
    bank = [json.loads(row) for row in BANK.read_bytes().splitlines()]
    need(digest(BANK) == json.loads((BANK.parent / "X_MANIFEST.json").read_bytes())["body"], "bank")
    rows = list(joined(cells, bank))
    for metric, totals in tally(rows).items():
        need(totals == table["paired"]["rows"][metric], "all paired rows")
    by_position = group(rows, lambda r: f"{r['physical'][0] + 1}{r['physical'][1] + 1}{r['slot']}")
    need(len(by_position) == 8 and all(x["first"]["n"] == 32 for x in by_position.values()), "grid")
    spans = [(1, 8), (9, 16), (17, 24), (25, 32), (12, 14), (20, 22), (20, 27)]
    pieces = {}
    for lo, hi in spans:
        subset = [r for r in rows if lo <= r[0]["step"] <= hi]
        pieces[f"{lo}-{hi}"] = dict(
            **tally(subset), roles=group(subset, lambda r: r["question_role"])
        )
    return dict(
        scope="Post hoc paired training exposures; no new model call or test of generalization.",
        terminal_sha256=terminal,
        line_positions=(
            "One-based cargo line, locker line, requested ordinal. Both line orders change."
        ),
        positions=by_position,
        roles=group(rows, lambda r: r["question_role"] + "/" + ("before", "after")[r["side"]]),
        alias_shapes=group(rows, lambda r: r["cell_shape"]),
        clusters=group(rows, lambda r: str(r["cluster"])),
        windows=pieces,
        **order_swaps(rows),
        fixed_dev=fixed_metrics(raw),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    content = json.dumps(report(), indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.write:
        with REPORT.open("x") as stream:
            stream.write(content)
    need(REPORT.read_text() == content, "supplemental readback")
    print("PAIRED_DIAGNOSTICS_MATCH")
