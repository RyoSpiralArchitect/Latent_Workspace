"""Freeze/verify fresh 2x2x2 card-order interventions and their exact endpoint joins."""

import argparse
import json
import re
import sys
from collections import Counter
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as form  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402
from v27_single_inline_panel import CAP, INSTRUCTION, PALETTE, POLICY, visible_answer  # noqa: E402

FOLDER = ROOT / "provenance/engineering/v27_card_slot_order01_20261204"
ROWS, EDGES, PLAN = (FOLDER / n for n in ("INPUTS.jsonl", "EDGES.jsonl", "INPUT_SEAL.json"))
PLANNED = 128
FINISHED = "V27_CARD_SLOT_ORDER_ORIGINAL_INLINE_COMPLETE"
GROUPS = (
    ("Veslin", ("red", "blue"), ("green", "red")),
    ("Torvek", ("green", "blue"), ("black", "blue")),
    ("Anrel", ("green", "black"), ("green", "red")),
    ("Mivra", ("red", "black"), ("black", "blue")),
)
CARDS = ("permit", "current pass")
POSITIONS = ("first", "second")
AXES = ("queried_swap", "other_swap", "line_swap")


def build(tok):
    rows = []
    for i, (name, p0, c0) in enumerate(GROUPS, 1):
        for line, p, c in product(range(2), repeat=3):
            cards = [p0[::-1] if p else p0, c0[::-1] if c else c0]
            ss = [f"{name}'s {card}: {a}, {b}." for card, (a, b) in zip(CARDS, cards, strict=True)]
            record = "\n".join(ss[::-1] if line else ss)
            for d, j in product(range(2), repeat=2):
                card, pos = CARDS[d], POSITIONS[j]
                question = f"What is the {pos} code on {name}'s {card}?"
                gold, neighbor = cards[d][j], cards[d][1 - j]
                peer_question = f"What is the {POSITIONS[1 - j]} code on {name}'s {card}?"
                need(
                    (visible_answer(record, question), visible_answer(record, peer_question))
                    == (gold, neighbor),
                    "independent literal addresses",
                )
                other = set(cards[1 - d]) - set(cards[d])
                absent = set(PALETTE) - set(cards[d]) - set(cards[1 - d])
                need(
                    len(other) == len(absent) == 1 and len(set(cards[d]) & set(cards[1 - d])) == 1,
                    "four disjoint color roles",
                )
                prompt = form.render(INSTRUCTION, question, record)
                ids = tok.encode(prompt, add_special_tokens=False).ids
                target = [PALETTE[gold], 2]
                need(
                    tok.encode(prompt + " " + gold + "</s>", add_special_tokens=False).ids
                    == ids + target
                    and ids[:2] == [1, 3]
                    and ids[-1:] == [4]
                    and len(ids) + CAP <= 256,
                    "literal answer/token bounds",
                )
                unit = f"g{i}.l{line}p{p}c{c}"
                rows.append(
                    dict(
                        id=f"{unit}.{('p', 'c')[d]}{j + 1}",
                        unit=unit,
                        group=f"g{i}",
                        owner=name,
                        line=line,
                        permit_flip=p,
                        pass_flip=c,
                        card=card,
                        position=pos,
                        card_line="first" if d == line else "second",
                        question=question,
                        record=record,
                        gold=gold,
                        neighbor=neighbor,
                        other_only=other.pop(),
                        absent=absent.pop(),
                        gold_shared=gold in cards[1 - d],
                        query_ids=ids,
                        query_sha256=sha(form.canonical(ids)),
                        memory_ids=[],
                        target_ids=target,
                    )
                )
    need(
        len(rows)
        == len({r["id"] for r in rows})
        == len({(r["record"], r["question"]) for r in rows})
        == PLANNED,
        "unique census",
    )
    return rows


def make_edges(rows):
    bits = ("line", "permit_flip", "pass_flip")

    def key(r):
        return (r["group"], r["card"], r["position"], *(r[k] for k in bits))

    idx = {key(r): r for r in rows}
    edges = []
    for r in rows:
        q, o = (
            ("permit_flip", "pass_flip") if r["card"] == "permit" else ("pass_flip", "permit_flip")
        )
        for axis, bit in zip(AXES, (q, o, "line"), strict=True):
            if r[bit]:
                continue
            t = idx[key(r | {bit: 1})]
            need(
                t["question"] == r["question"]
                and t["record"] != r["record"]
                and Counter(re.findall(r"\w+|[^\w\s]", t["record"]))
                == Counter(re.findall(r"\w+|[^\w\s]", r["record"]))
                and Counter(t["query_ids"]) == Counter(r["query_ids"]),
                "matched literal and full input-ID multisets",
            )
            changed = axis == "queried_swap"
            need(
                (t["gold"], t["neighbor"])
                == ((r["neighbor"], r["gold"]) if changed else (r["gold"], r["neighbor"])),
                "target vs stable control",
            )
            edges.append(
                dict(
                    axis=axis,
                    changed_gold=changed,
                    a=r["id"],
                    b=t["id"],
                    group=r["group"],
                    card=r["card"],
                    position=r["position"],
                )
            )
    for axis in AXES:
        es = [e for e in edges if e["axis"] == axis]
        need(
            len(es) == 64
            and Counter(i for e in es for i in (e["a"], e["b"])) == Counter(r["id"] for r in rows),
            "each endpoint exactly once per contrast",
        )
    return edges


def artifacts(tok):
    rows = build(tok)
    edges = make_edges(rows)
    rr = b"".join(map(encoded, rows))
    ee = b"".join(map(encoded, edges))
    s = dict(
        schema="v27-card-slot-order-01",
        status="INPUTS_ONLY",
        route="original_inline",
        memory_ids=[],
        groups=4,
        records=32,
        planned=PLANNED,
        policy=POLICY,
        instruction=INSTRUCTION,
        tokenizer_sha256=form.TOKENIZER_HASH,
        template_sha256=form.TEMPLATE_HASH,
        input_sha256=sha(rr),
        edges_sha256=sha(ee),
        comparisons=Counter(e["axis"] for e in edges),
        gold_counts=Counter(r["gold"] for r in rows),
        neighbor_counts=Counter(r["neighbor"] for r in rows),
        gold_shared=sum(r["gold_shared"] for r in rows),
        row_order=[r["id"] for r in rows],
    )
    return rows, edges, (rr, ee, encoded(s))


def verified(tok):
    rows, _, buffers = artifacts(tok)
    need(
        all(p.read_bytes() == b for p, b in zip((ROWS, EDGES, PLAN), buffers, strict=True)),
        "frozen inputs/edges/seal",
    )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["freeze", "verify"])
    p.add_argument("--tokenizer", type=Path, required=True)
    a = p.parse_args()
    tok = form.tokenizer(a.tokenizer)
    if a.mode == "freeze":
        _, _, buffers = artifacts(tok)
        need(all(not p.exists() for p in (ROWS, EDGES, PLAN)), "no replacement")
        for path, b in zip((ROWS, EDGES, PLAN), buffers, strict=True):
            with path.open("xb") as f:
                f.write(b)
    print(
        json.dumps(
            dict(rows=len(verified(tok)), seal_sha256=sha(PLAN.read_bytes())), sort_keys=True
        )
    )
