"""Prospective crossed name, content, line and slot panel. Prepare both routes; run only inline."""

import argparse
import itertools
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as form  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402
from v27_single_inline_panel import CAP, INSTRUCTION, PALETTE, POLICY, visible_answer  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_card_name_content01_20261204"
ROWS, WS, EDGES, PLAN = (
    HERE / n
    for n in ("INLINE_INPUTS.jsonl", "WORKSPACE_PAIRS.jsonl", "MATCHES.jsonl", "INPUT_SEAL.json")
)
PLANNED = 256
FINISHED = "V27_CARD_NAME_CONTENT_ORIGINAL_INLINE_COMPLETE"
CARDS = ("permit", "current pass")
POSITIONS = ("first", "second")
BANKS = ("X", "Y")
GROUPS = (
    ("Darsen", ("red", "blue"), ("green", "red")),
    ("Kelvar", ("green", "blue"), ("black", "blue")),
    ("Nerith", ("green", "black"), ("green", "red")),
    ("Selven", ("red", "black"), ("black", "blue")),
)
ALTERNATIVES = {**PALETTE, "Red": 4458, "Blue": 9604, "Green": 7016, "Black": 5545}
AXES = ("name", "content", "line", "slot")
BIT = dict(name="n", content="b", line="l", slot="s")


def token_hash(ids):
    return sha(form.canonical(ids))


def ids_for(tok, text):
    return tok.encode(text, add_special_tokens=False).ids


def build(tok):
    rs = []
    pairs = {}
    for g, (owner, bx, by) in enumerate(GROUPS, 1):
        for x, y, n, b, loc, s in itertools.product(range(2), repeat=6):
            banks = [bx[::-1] if x else bx, by[::-1] if y else by]

            def line(k):
                return f"{owner}'s {CARDS[n ^ k]}: " + ", ".join(banks[b ^ k]) + "."

            record = line(loc) + "\n" + line(1 ^ loc)
            question = f"What is the {POSITIONS[s]} code on {owner}'s {CARDS[n]}?"
            twin_question = f"What is the {POSITIONS[1 ^ s]} code on {owner}'s {CARDS[n]}?"
            target, neighbor = banks[b][s], banks[b][1 ^ s]
            need(
                (visible_answer(record, question), visible_answer(record, twin_question))
                == (target, neighbor),
                "independently parsed answer or neighbor",
            )
            other = set(banks[1 ^ b]) - set(banks[b])
            absent = set(PALETTE) - set(banks[0]) - set(banks[1])
            need(len(other) == len(absent) == 1, "disjoint color roles")
            rid = f"nc{g}.x{x}y{y}.n{n}b{b}l{loc}s{s}"
            itext = form.render(INSTRUCTION, question, record)
            wtext = form.render(INSTRUCTION, question)
            iids = ids_for(tok, itext)
            wids = ids_for(tok, wtext)
            mids = ids_for(tok, "Record: " + record)
            need(
                "Record:" not in wtext
                and not any(c in wtext for c in PALETTE)
                and 0 < len(mids) <= 128
                and max(len(iids), len(wids) + len(mids)) + CAP <= 256
                and all(v[:2] == [1, 3] and v[-1:] == [4] for v in (iids, wids)),
                "route packing",
            )
            for text, ids in ((itext, iids), (wtext, wids)):
                for word, tokid in ALTERNATIVES.items():
                    need(
                        ids_for(tok, text + " " + word + "</s>") == ids + [tokid, 2],
                        "unstable next-token spelling",
                    )
            join = sha(form.canonical([rid, INSTRUCTION, record, question, target, neighbor]))
            base = dict(
                id=rid,
                group=f"g{g}",
                owner=owner,
                x=x,
                y=y,
                n=n,
                b=b,
                l=loc,
                s=s,
                card=CARDS[n],
                content=BANKS[b],
                card_line=POSITIONS[loc],
                position=POSITIONS[s],
                record=record,
                question=question,
                gold=target,
                neighbor=neighbor,
                other_only=other.pop(),
                absent=absent.pop(),
                gold_shared=target in banks[1 ^ b],
                query_ids=iids,
                query_sha256=token_hash(iids),
                memory_ids=[],
                target_ids=[PALETTE[target], 2],
                join_sha256=join,
            )
            rs.append(base)
            pairs[rid] = dict(
                id=rid,
                join_sha256=join,
                instruction=INSTRUCTION,
                record=record,
                question=question,
                gold=target,
                neighbor=neighbor,
                target_ids=base["target_ids"],
                inline_query_sha256=base["query_sha256"],
                query_ids=wids,
                memory_ids=mids,
                query_sha256=token_hash(wids),
                memory_sha256=token_hash(mids),
            )
    rs.sort(key=lambda r: sha(("v27-card-name-content-order01:" + r["id"]).encode()))
    ws = [pairs[r["id"]] for r in rs]
    need(
        len(rs) == len(pairs) == len({(r["record"], r["question"]) for r in rs}) == PLANNED
        and len({r["record"] for r in rs}) == 64
        and len({r["question"] for r in rs}) == 16,
        "factorial shapes",
    )
    need(
        all(
            v == 16 for v in Counter(tuple(r[k] for k in ("n", "b", "l", "s")) for r in rs).values()
        )
        and all(
            Counter(r["gold"] for r in rs if r["b"] == b) == dict.fromkeys(PALETTE, 32)
            for b in (0, 1)
        ),
        "balanced cells and palette",
    )
    need(
        len({w["query_sha256"] for w in ws}) == 16 and len({w["memory_sha256"] for w in ws}) == 64,
        "uncontaminated workspace inputs",
    )
    return rs, ws


def matches(rows):
    keys = ("group", "x", "y", "n", "b", "l", "s")
    idx = {tuple(r[k] for k in keys): r for r in rows}
    need(len(idx) == len(rows) == PLANNED, "unique full grid")
    edges = []
    for axis, key in BIT.items():
        for a in (r for r in rows if r[key] == 0):
            b = idx[tuple(1 if k == key else a[k] for k in keys)]
            qeq = a["question"] == b["question"]
            req = a["record"] == b["record"]
            av = a["record"].splitlines()
            bv = b["record"].splitlines()

            def labels(v):
                return [s.split(": ")[0] for s in v]

            def colors(v):
                return [s.split(": ")[1] for s in v]

            if axis == "name":
                need(
                    not qeq
                    and labels(av) == labels(bv)[::-1]
                    and colors(av) == colors(bv)
                    and a["gold"] == b["gold"]
                    and a["neighbor"] == b["neighbor"],
                    "relabel same two payloads",
                )
            elif axis == "content":
                need(
                    qeq and not req and labels(av) == labels(bv) and colors(av) == colors(bv)[::-1],
                    "exchange complete contents",
                )
            elif axis == "line":
                need(
                    qeq
                    and av == bv[::-1]
                    and a["gold"] == b["gold"]
                    and a["neighbor"] == b["neighbor"]
                    and Counter(a["query_ids"]) == Counter(b["query_ids"]),
                    "whole-line reversal",
                )
            else:
                need(
                    req and not qeq and (a["gold"], a["neighbor"]) == (b["neighbor"], b["gold"]),
                    "same record, other slot",
                )
            edges.append(dict(axis=axis, a=a["id"], b=b["id"], gold_changes=a["gold"] != b["gold"]))
        applied = [e for e in edges if e["axis"] == axis]
        need(
            len(applied) == 128
            and Counter(i for e in applied for i in (e["a"], e["b"]))
            == Counter(r["id"] for r in rows),
            "every endpoint exactly once per axis",
        )
    return edges


def artifacts(tok):
    rows, ws = build(tok)
    edges = matches(rows)
    data = [b"".join(map(encoded, items)) for items in (rows, ws, edges)]
    seal = dict(
        schema="v27-card-name-content-01",
        status="INPUTS_ONLY",
        planned=PLANNED,
        inline_model="original Mistral-7B-Instruct-v0.3",
        workspace="FROZEN_NOT_EXECUTED",
        policy=POLICY,
        tokenizer_sha256=form.TOKENIZER_HASH,
        template_sha256=form.TEMPLATE_HASH,
        input_sha256=sha(data[0]),
        workspace_sha256=sha(data[1]),
        matches_sha256=sha(data[2]),
        first_step_alternatives=ALTERNATIVES,
        axes=AXES,
        order="sha256(v27-card-name-content-order01:<id>)",
        units=dict(owner_content_sets=4, records=64, questions=16, per_name_content_line_slot=16),
    )
    return rows, ws, [*data, encoded(seal)]


def verified(tok):
    rows, _, buf = artifacts(tok)
    need(
        all(p.read_bytes() == v for p, v in zip((ROWS, WS, EDGES, PLAN), buf, strict=True)),
        "frozen route files or edges differ",
    )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["freeze", "verify"])
    p.add_argument("--tokenizer", type=Path, required=True)
    a = p.parse_args()
    tok = form.tokenizer(a.tokenizer)
    if a.mode == "freeze":
        _, _, buf = artifacts(tok)
        need(not any(p.exists() for p in (ROWS, WS, EDGES, PLAN)), "exclusive input freeze")
        for path, v in zip((ROWS, WS, EDGES, PLAN), buf, strict=True):
            with path.open("xb") as f:
                f.write(v)
    print(json.dumps(dict(rows=len(verified(tok)), seal_sha256=sha(PLAN.read_bytes()))))
