"""Authoring fixture for V27. Local tokenizer only; no model, launcher, or threshold."""

import argparse
import hashlib
import itertools
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as prior  # noqa: E402

ANCHORS = ("09:00, gate A", "09:00, gate B", "11:00, gate A")
QUESTIONS = tuple(
    "At " + a.split(", ")[0] + ", was " + a.split(", ")[1] + " open?" for a in ANCHORS
)
STATES = {"Y": "was open", "N": "was not open", "U": "was inspected"}
LABELS = {"Y": "Yes", "N": "No", "U": "Unknown"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def make_cases():
    rows = []
    for order in itertools.permutations(range(3)):
        for states in itertools.permutations(STATES):
            record = " ".join(f"At {ANCHORS[i]} {STATES[states[i]]}." for i in order)
            for q, question in enumerate(QUESTIONS):
                rows.append(
                    dict(
                        order="".join(map(str, order)),
                        states="".join(states),
                        q=q,
                        question=question,
                        record=record,
                        label=LABELS[states[q]],
                    )
                )
    return rows


def audit(rows):
    index = {(r["order"], r["states"], r["q"]): r for r in rows}
    require(len(rows) == len(index) == 108, "duplicate or missing cells")
    labels = sorted(LABELS.values())
    bags = set()
    for r in rows:
        gold = LABELS[r["states"][r["q"]]]
        require(r["question"] == QUESTIONS[r["q"]] and r["label"] == gold, "question/gold mismatch")
        clauses = r["record"].split(". ")
        require(len(clauses) == 3 and r["record"].endswith("."), "three records required")
        for clause, i in zip(clauses, map(int, r["order"]), strict=True):
            require(
                clause.removesuffix(".") == f"At {ANCHORS[i]} {STATES[r['states'][i]]}",
                "record binding mismatch",
            )
        bags.add(tuple(sorted(re.findall(r"\w+|[^\w\s]", r["record"].casefold()))))
    require(len(bags) == 1, "record vocabulary shortcut")
    for q in range(3):
        require(
            Counter(r["label"] for r in rows if r["q"] == q) == dict.fromkeys(labels, 12),
            "question-only label imbalance",
        )
    for record in {r["record"] for r in rows}:
        require(
            sorted(r["label"] for r in rows if r["record"] == record) == labels,
            "record-only label imbalance",
        )
    pairs = {k: [] for k in ("YN", "YU", "NU")}
    for order, swap in itertools.product(itertools.permutations("012"), pairs):
        (unchanged,) = set(STATES) - set(swap)
        for fixed in range(3):
            left = [""] * 3
            u, v = [i for i in range(3) if i != fixed]
            left[u], left[v], left[fixed] = *swap, unchanged
            right = left.copy()
            right[u], right[v] = right[v], right[u]
            key = "".join(order)
            records = set()
            for q, transition in (
                (u, tuple(LABELS[x] for x in swap)),
                (v, tuple(LABELS[x] for x in reversed(swap))),
                (fixed, (LABELS[unchanged], LABELS[unchanged])),
            ):
                a, b = index[key, "".join(left), q], index[key, "".join(right), q]
                require(
                    a["question"] == b["question"] and (a["label"], b["label"]) == transition,
                    "same-question contrast",
                )
                records.add((a["record"], b["record"]))
            require(len(records) == 1, "all three questions must see the same record edit")
            pairs[swap].append([key, "".join(left), "".join(right)])
    return pairs


def digest(x):
    return hashlib.sha256(prior.canonical(x)).hexdigest()


def build(tok):
    rows = make_cases()
    pairs = audit(rows)
    raw = prior.FREE.read_bytes()
    require(prior.sha(raw) == prior.FREE_HASH, "free instruction drift")
    inst = json.loads(raw)["fact_instruction"]
    tokens, lengths, bags, words = [], {}, set(), {}
    for r in rows:
        text = {
            "workspace_query": prior.render(inst, r["question"]),
            "memory": "Record: " + r["record"],
            "inline_query": prior.render(inst, r["question"], r["record"]),
        }
        ids = {k: tok.encode(t, add_special_tokens=False).ids for k, t in text.items()}
        for k, seq in ids.items():
            require(0 < len(seq) <= (128 if k == "memory" else 256), "truncation not permitted")
            if k != "memory":
                require(seq[:2] == [1, 3] and seq[-1:] == [4], "native chat framing")
            lengths.setdefault(k, set()).add(len(seq))
        bags.add(tuple(sorted(ids["memory"])))
        for label in LABELS.values():
            # Joint encoding, not an assumption that a bare English word is one token.
            for k in ("workspace_query", "inline_query"):
                joined = tok.encode(text[k] + " " + label, add_special_tokens=False).ids
                n = len(ids[k])
                require(joined[:n] == ids[k] and len(joined) > n, "label prefix boundary drift")
                words.setdefault(label, set()).add(tuple(joined[n:]))
        tokens.append(ids)
    require(len(bags) == 1 and all(len(s) == 1 for s in lengths.values()), "BPE imbalance")
    require(all(len(s) == 1 for s in words.values()), "surface label continuation drift")
    return dict(
        status="DESIGN_ONLY_NO_EXECUTION",
        family="gate-log",
        families=1,
        questions=3,
        records=36,
        record_question_cells=len(rows),
        gold=dict(Counter(r["label"] for r in rows)),
        edits_using_same_108_cells={k: len(edges) for k, edges in pairs.items()},
        record_multisets=1,
        memory_id_multisets=len(bags),
        concrete_example=dict(order="012", before="YNU", after="NYU"),
        literals_sha256=digest(rows),
        edit_keys_sha256=digest(pairs),
        token_inputs_sha256=digest(tokens),
        tokenizer_sha256=prior.TOKENIZER_HASH,
        instruction_file_sha256=prior.FREE_HASH,
        token_lengths={k: sorted(s) for k, s in lengths.items()},
        appended_surface_tokens={k: list(next(iter(s))) for k, s in words.items()},
        model_calls=0,
        training_updates=0,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", required=True, type=Path)
    g = p.add_mutually_exclusive_group()
    g.add_argument("--write-receipt", type=Path)
    g.add_argument("--check", type=Path)
    args = p.parse_args()
    doc = build(prior.tokenizer(args.tokenizer))
    data = (json.dumps(doc, indent=2, sort_keys=True) + "\n").encode()
    if args.write_receipt:
        with args.write_receipt.open("xb") as f:
            f.write(data)
    elif args.check:
        require(args.check.read_bytes() == data, "receipt changed")
    else:
        print(data.decode(), end="")
