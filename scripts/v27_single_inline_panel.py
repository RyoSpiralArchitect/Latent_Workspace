"""Fresh, single-owner V27 inline diagnostic. No historical bank, Workspace or FT."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as form  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

FOLDER = ROOT / "provenance/engineering/v27_single_inline01_20261204"
PLAN = FOLDER / "INPUT_SEAL.json"
ROWS = FOLDER / "INPUTS.jsonl"
INSTRUCTION = "Use only the record. Answer with the code word alone."
PALETTE = {"red": 3528, "blue": 5813, "green": 6112, "black": 3455}
CAP = 24
POLICY = dict(seed=47, temperature=0, top_p=1, cap=CAP, eos=2)
REV_RULE = "The larger revision number is current."
GROUPS = {
    "rev-1": ("Nellor", (3, 8), ("red", "blue")),
    "rev-2": ("Pevan", (9, 4), ("green", "black")),
    # Exactly one named document varies between worlds; neither alone suffices on both groups.
    "int-1": ("Tavrin", (("red", "blue"), ("red", "blue")), (("green", "red"), ("blue", "black"))),
    "int-2": (
        "Ostel",
        (("green", "red"), ("blue", "black")),
        (("black", "green"), ("black", "green")),
    ),
}


def visible_answer(record, question):
    """Derive the answer from literal public text only, without row IDs, authored gold or order."""
    lines = record.splitlines()
    if lines[0] == REV_RULE:
        entries = [re.fullmatch(r"(\w+), revision (\d+): (\w+)\.", line) for line in lines[1:]]
        need(len(entries) == 2 and all(entries), "two literal revision entries")
        owner = entries[0][1]
        values = {int(e[2]): e[3] for e in entries}
        need(all(e[1] == owner for e in entries) and len(values) == 2, "one owner, two revisions")
        if question == f"What is {owner}'s current code?":
            return values[max(values)]
        q = re.fullmatch(r"What code is listed at revision (\d+) for (\w+)\?", question)
        need(q and q[2] == owner, "literal revision address")
        return values[int(q[1])]
    entries = [re.fullmatch(r"(\w+)'s (permit|current pass): (\w+), (\w+)\.", s) for s in lines]
    need(len(entries) == 2 and all(entries), "two literal documents")
    owner = entries[0][1]
    cards = {e[2]: (e[3], e[4]) for e in entries}
    need(all(e[1] == owner for e in entries) and set(cards) == {"permit", "current pass"}, "cards")
    if question == f"Which code is on both {owner}'s permit and current pass?":
        shared = set(cards["permit"]) & set(cards["current pass"])
        need(len(shared) == 1, "unique intersection")
        return shared.pop()
    q = re.fullmatch(
        r"What is the (first|second) code on (\w+)'s (permit|current pass)\?", question
    )
    need(q and q[2] == owner, "literal document address")
    return cards[q[3]][int(q[1] == "second")]


def cases(group, world, layout):
    name, a, b = GROUPS[group]
    if group.startswith("rev"):
        nums = a[::-1] if world else a
        lines = [f"{name}, revision {n}: {c}." for n, c in zip(nums, b, strict=True)]
        record = "\n".join([REV_RULE, *(lines[::-1] if layout else lines)])
        direct = [
            (f"revision-{n}", f"What code is listed at revision {n} for {name}?", b[nums.index(n)])
            for n in sorted(nums)
        ]
        composed = (f"What is {name}'s current code?", b[nums.index(max(nums))])
        return "revisions", record, direct, composed
    docs = {"permit": a[world], "current pass": b[world]}
    lines = [f"{name}'s {d}: {x}, {y}." for d, (x, y) in docs.items()]
    direct = [
        (f"{d.replace(' ', '-')}-{pos}", f"What is the {pos} code on {name}'s {d}?", values[i])
        for d, values in docs.items()
        for i, pos in enumerate(("first", "second"))
    ]
    gold = {"int-1": ("red", "blue"), "int-2": ("green", "black")}[group][world]
    return (
        "intersections",
        "\n".join(lines[::-1] if layout else lines),
        direct,
        (f"Which code is on both {name}'s permit and current pass?", gold),
    )


def make(tok):
    rows = []
    for group in GROUPS:
        for world in (0, 1):
            for layout in (0, 1):
                family, record, direct, composed = cases(group, world, layout)
                unit = f"{group}.w{world}.l{layout}"
                required = [f"{unit}.{address}" for address, _, _ in direct]
                for address, question, gold in [*direct, ("compose", *composed)]:
                    need(
                        gold == visible_answer(record, question) and gold in PALETTE, "literal gold"
                    )
                    prompt = form.render(INSTRUCTION, question, record)
                    ids = tok.encode(prompt, add_special_tokens=False).ids
                    with_target = tok.encode(
                        prompt + " " + gold + "</s>", add_special_tokens=False
                    ).ids
                    need(with_target == ids + [PALETTE[gold], 2], "contextual color and EOS IDs")
                    need(ids[:2] == [1, 3] and ids[-1:] == [4] and len(ids) + CAP <= 256, "bounds")
                    rows.append(
                        dict(
                            id=f"{unit}.{address}",
                            family=family,
                            group=group,
                            world=world,
                            layout=layout,
                            unit=unit,
                            address=address,
                            role="compose" if address == "compose" else "direct",
                            record=record,
                            question=question,
                            gold=gold,
                            query_ids=ids,
                            memory_ids=[],
                            target_ids=[PALETTE[gold], 2],
                            query_sha256=sha(form.canonical(ids)),
                            required_direct=required if address == "compose" else [],
                        )
                    )
    need(
        len({r["id"] for r in rows})
        == len({(r["record"], r["question"]) for r in rows})
        == len(rows)
        == 64,
        "64 unique cells",
    )
    return rows


def freeze(tok):
    rows = make(tok)
    raw = b"".join(map(encoded, rows))
    seal = dict(
        schema="v27-single-owner-inline-01",
        status="INPUTS_ONLY",
        tokenizer_sha256=form.TOKENIZER_HASH,
        template_sha256=form.TEMPLATE_HASH,
        instruction=INSTRUCTION,
        route="original_inline",
        memory_ids=[],
        policy=POLICY,
        groups=list(GROUPS),
        source_groups=4,
        record_layout_units=16,
        counts=dict(sorted(Counter(f"{r['family']}:{r['role']}" for r in rows).items())),
        gold_counts={
            f"{f}:{k}": dict(
                Counter(r["gold"] for r in rows if r["family"] == f and r["role"] == k)
            )
            for f in ("revisions", "intersections")
            for k in ("direct", "compose")
        },
        planned=len(rows),
        input_sha256=sha(raw),
        row_order=[r["id"] for r in rows],
    )
    return rows, raw, encoded(seal)


def verified(tok):
    rows, raw, seal = freeze(tok)
    need(
        ROWS.read_bytes() == raw and PLAN.read_bytes() == seal, "frozen literal/token/endpoint seal"
    )
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["freeze", "verify"])
    p.add_argument("--tokenizer", type=Path, required=True)
    a = p.parse_args()
    tok = form.tokenizer(a.tokenizer)
    if a.action == "freeze":
        _, raw, seal = freeze(tok)
        need(not ROWS.exists() and not PLAN.exists(), "cannot replace existing panel")
        for path, data in [(ROWS, raw), (PLAN, seal)]:
            with path.open("xb") as f:
                f.write(data)
    print(
        json.dumps(
            {
                "planned": len(verified(tok)),
                "input_sha256": sha(ROWS.read_bytes()),
                "seal_sha256": sha(PLAN.read_bytes()),
            },
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
