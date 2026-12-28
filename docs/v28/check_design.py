"""Check a V28 design on public V27 rows and anonymous indices. No new run."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from itertools import combinations, permutations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAIR = ROOT / "provenance/engineering/v27_booth01_pair01_20261228"
AUDIT = "fa22d39051d6b1ff89c7d5abb45d6efb74456d094ae928efefe7b8639ff6bcc3"
BITS = (0, 1)
QUERIES = tuple(product(BITS, repeat=2))


def require(ok, what):
    if not ok:
        raise ValueError(what)


def read_pinned(path, sha):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == sha, path.name)
    return raw


def rows():
    pin = json.loads(read_pinned(PAIR / "CROSSCHECK.json", AUDIT))
    data = read_pinned(PAIR / "compact/W_DECISIONS.jsonl", pin["raw"]["W"]["decisions_sha256"])
    index = {}
    for line in data.splitlines():
        row = json.loads(line)
        key = (tuple(row["factors"]), tuple(row["question_id"]), row["route"])
        require(key not in index, "duplicate answer")
        index[key] = row
    require(len(index) == 10240, "panel")
    return index


def shared_maxima(index):
    eligible = []
    for (f, q, route), w in index.items():
        kind, person, slot = q
        if route != "workspace" or kind != "composed":
            continue
        controls = (("link", person, None), ("direct", person ^ f[1], slot))
        if all(index[f, t, r]["bare"] for t in controls for r in ("workspace", "inline")):
            eligible.append((w, index[f, q, "inline"]))
    same = [
        (a, b)
        for a, b in eligible
        if not a["first"] and not b["first"] and a["token_ids"][0] == b["token_ids"][0]
    ]
    require(len(eligible) == 1825 and len(same) == 69, "ORDER denominator")
    require(all(a["ties"] == b["ties"] == 1 for a, b in same), "non-strict winner")
    require(sum(a["origin"] == "sibling" for a, b in same) == 68, "origin")
    return {"eligible": len(eligible), "same_wrong_strict": len(same)}


def donors():
    for i, j, e in product(BITS, repeat=3):
        # Keep the queried visitor and the target booth first in their lists.
        yield (0, 1 - i, 1, i, 0, j, 1, e, 0), ("composed", i, j), "workspace"


def recipients():
    for a, n, f, e in product(BITS, repeat=4):
        yield (0, a, 1, n, f, 0, 1, e, 0)


def competing_rules(index):
    """Can a fixed David-first donor distinguish five idealized word rules?"""
    fixed = (0, 0, 1, 1, 0, 0, 1, 0, 0)
    src = index[fixed, ("composed", 1, 0), "workspace"]
    require(src["text"] == "rain", "fixed donor")
    predictions = []
    for f, (i, j) in product(recipients(), QUERIES):

        def target(kind, a, b):
            return index[f, (kind, a, b), "workspace"]["target"]

        predictions.append(
            (
                src["text"],
                target("direct", 1, 0),
                target("direct", f[2] ^ f[4], 0),
                target("composed", 1, 0),
                target("composed", i, j),
            )
        )
    counts = {
        f"{a}/{b}": sum(p[a] != p[b] for p in predictions) for a, b in combinations(range(5), 2)
    }
    require(
        len(predictions) == 64 and min(counts.values()) == 32 and max(counts.values()) == 56,
        "rule separation",
    )
    return counts


def order(index):
    for edit in BITS:
        base = (0, 0, 1, 0, 0, 0, 1, edit, 0)
        for route in ("inline", "workspace"):
            miss = index[base, ("composed", 1, 0), route]
            require(miss["target"] == ("rain", "bird")[edit] and miss["text"] == "gold", "David")
        alice = index[base, ("composed", 0, 1), "workspace"]
        require(alice["target"] == "book" and alice["text"] == "star", "Alice")
    scores = {}
    for n, f in QUERIES:
        scores[f"{n}{f}"] = [
            sum(
                index[(0, a, 1, n, f, 0, 1, e, 0), ("composed", i, j), "workspace"]["bare"]
                for i, j, e in product(BITS, repeat=3)
            )
            for a in BITS
        ]
    require(scores == {"00": [4, 8], "10": [8, 5], "01": [8, 6], "11": [6, 8]}, "layouts")
    frame = set(recipients())
    missed = [
        (f, q)
        for (f, q, r), x in index.items()
        if r == "workspace" and f in frame and q[0] != "composed" and not x["bare"]
    ]
    require(missed == [((0, 1, 1, 0, 0, 0, 1, 0, 0), ("direct", 0, 1))], "component exception")
    keys = {}
    for k in donors():
        a = index[k]
        require(a["target"] == ("rain", "bird")[k[0][7]] and a["bare"] and a["ties"] == 1, "donor")
        keys["".join(map(str, k[0]))] = a["key"][:12]
    require(len(keys) == 8, "donor count")
    return {
        "layout_hits_of_eight": scores,
        "donor_key_prefixes": keys,
        "david_rule_disagreements_of_64": competing_rules(index),
    }


def with_tokenizer(path, index):
    sys.path.insert(0, str(ROOT / "scripts"))
    import v27_booth_panel as panel

    tasks, labels = panel.material(path)
    require(tasks.keys() == index.keys(), "tokenizer panel")
    for k, row in index.items():
        require(
            tasks[k]["key"] == row["key"] and labels[k]["answer"] == row["target"],
            "keys and targets",
        )
    # Aligned composed states only; the direct question is intentionally shorter.
    queries = {}
    frame = set(recipients()) | {k[0] for k in donors()}
    for f in frame:
        for i, j in QUERIES:
            t = tasks[(f, ("composed", i, j), "workspace")]
            m, q = t["memory_ids"], t["query_ids"]
            require(len(m) == 38 and len(q) == 32 and q[-1] == 4, "column map")
            require(queries.setdefault((i, j), q) == q, "same question across layouts")
    require(len(set(queries.values())) == 4, "distinct questions")
    varying = [c for c in range(32) if len({q[c] for q in queries.values()}) > 1]
    require(varying == [22, 29], "ordinal and visitor must be aligned")
    tok = panel.tokenizer(path)
    for (i, j), q in queries.items():
        literal = labels[next(recipients()), ("composed", i, j), "workspace"]["question"]
        require(tok.decode(list(q[19:31])).strip() == literal, "literal question span")
    base = next(recipients())
    require(len(tasks[base, ("direct", 1, 0), "workspace"]["query_ids"]) == 29, "direct template")

    # Illustrative support only: never a threshold for V28.
    pre = {}
    for k, row in index.items():
        f, q, r = k
        if f[7] or r != "workspace" or q[0] != "composed":
            continue
        ids = labels[k]["answer_ids"]
        logits = dict(row["logits"])
        best = max(logits[t] for t in ids)
        rival = max(
            row["best_outside"][1], max(value for t, value in logits.items() if t not in ids)
        )
        gap = best - rival
        require(row["ties"] != 1 or (gap > 0) == row["first"], "greedy sign")
        pre.setdefault(f, []).append(gap if row["ties"] == 1 else None)
    require(len(pre) == 256 and all(len(gs) == 4 for gs in pre.values()), "pre-edit denominator")
    close = sum(
        None not in gs and (min(gs) > 0 or max(gs) < 0) and max(gs) - min(gs) <= 0.5
        for gs in pre.values()
    )
    require(close == 0, "pre-edit support")
    return {"aligned_composed": len(frame) * 4, "within_half_logit_of_256": close}


def orbit():
    # Positions 0,1 and 2,3 are the two booths. Index 4 is never printed.
    boards = set(permutations(range(5)))
    edges = set()
    pairs = Counter()
    for u in boards:
        for edit in range(4):
            w = list(u)
            w[4], w[edit] = w[edit], w[4]
            v = tuple(w)
            require(v in boards and v != u, "inverse missing")
            pairs[edit, u[edit], v[edit]] += 1
            edges.add(tuple(sorted((u, v))))
            changes = []
            for link in BITS:
                answers = [2 * (i ^ link) + j for i, j in QUERIES]
                hits = [q for q, t in zip(QUERIES, answers, strict=True) if u[t] != v[t]]
                require(len(hits) == 1, "scope")
                changes.append(hits[0])
            (who, slot), other = changes
            require(other == (1 - who, slot), "reassigned question")
    require(len(pairs) == 4 * 5 * 4 and set(pairs.values()) == {6}, "word balance")
    require(len(edges) == 240, "inverse edge count")
    return {
        "boards": len(boards),
        "unordered_edges": len(edges),
        "composed_prompts": len(boards) * 2 * 4 * 4,
        "including_components": len(boards) * 2 * 4 * 10,
        "eight_answer_groups": len(edges) * 4 * 2,
        "sixteen_answer_groups": len(edges) * 4,
        "directed_contrasts": len(boards) * 2 * 4 * 4 * 4,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--tokenizer",
        type=Path,
        help="optional local pinned tokenizer.json for input and margin checks",
    )
    args = parser.parse_args()
    index = rows()
    print(
        json.dumps(
            {
                "archived_W": {**order(index), **shared_maxima(index)},
                "token_check": with_tokenizer(args.tokenizer, index)
                if args.tokenizer
                else "NOT_RUN",
                "anonymous_design_only": orbit(),
            },
            indent=2,
        )
    )
