"""Build only training X; never inspect the held-out D bank or model outputs."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import permutations, product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import prepare_v27_selectivity_inputs as form  # noqa: E402
from prepare_v27_selectivity_inputs import need  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_ft_bridge01_20261218"
INSTRUCTION = "Use only the dispatch record. Answer with the direction word alone."
CODES = {"north": 6888, "east": 9773, "south": 7055, "west": 8403}
TITLES = {"North": 4732, "East": 6459, "South": 4426, "West": 4565}
WORDS = tuple(CODES)
MODES = ("unused", "before", "after", "stable")
ORD = ("first", "second")


def design():
    for block, (slot, edited, wording) in enumerate(product(range(2), repeat=3)):
        for j in range(4):
            group = 4 * block + j
            mode = j ^ (block % 4) ^ (3 * slot)
            aligned = 1 ^ (slot ^ edited ^ wording ^ (mode % 2))
            swap = slot ^ edited ^ (mode // 2)
            offsets = (0, *list(permutations((1, 2, 3)))[block % 6])
            a, b, c, d = (WORDS[(j + x) % 4] for x in offsets)
            cargo = (410 + 2 * group, 411 + 2 * group)
            lockers = (780 + 2 * group, 781 + 2 * group)
            links = [f"Cargo {x} uses locker {lockers[i ^ swap]}." for i, x in enumerate(cargo)]
            for layout, side, subject in product(range(2), repeat=3):
                values = [[d, d], [d, d]]
                values[edited ^ swap][slot] = (a, b)[side]
                values[1 ^ edited ^ swap][slot] = c
                if mode in (1, 2):
                    values[1 ^ edited ^ swap][1 - slot] = (a, b)[mode - 1]
                if mode == 3:
                    values[edited ^ swap][1 - slot] = c
                facts = [
                    f"Locker {x}: {v[0]}, {v[1]}." for x, v in zip(lockers, values, strict=True)
                ]
                # Aligned = the first cargo's locker is the first locker statement.
                reverse_facts = layout ^ swap ^ (1 - aligned)
                record = "\n".join(links[:: 1 - 2 * layout] + facts[:: 1 - 2 * reverse_facts])
                item = cargo[subject]
                question = (
                    f"What is the {ORD[slot]} direction in the locker used by cargo {item}?",
                    f"For cargo {item}, give the {ORD[slot]} direction listed for its locker.",
                )[wording]
                owner = subject ^ swap
                target = values[owner][slot]
                yield dict(
                    key=f"x/{group:02d}/{layout}{side}{subject}",
                    group=group,
                    layout=layout,
                    side=side,
                    subject=subject,
                    role="binding",
                    split="train",
                    language="en",
                    edited=edited,
                    slot=slot,
                    wording=wording,
                    aligned=aligned,
                    swap=swap,
                    nuisance=MODES[mode],
                    target=target,
                    neighbor=values[owner][1 - slot],
                    repeated_on_other=target in values[1 - owner],
                    record=record,
                    question=question,
                )


def tokenize(x, tok):
    def encode(s):
        return tok.encode(s, add_special_tokens=False).ids

    target = x["target"]
    ids = [CODES[target], 2]
    views = {}
    for route in ("inline", "workspace"):
        record = x["record"]
        prompt = form.render(INSTRUCTION, x["question"], record if route == "inline" else None)
        q = encode(prompt)
        m = encode("Record: " + record) if route == "workspace" else []
        need(
            encode(prompt + " " + target + "</s>") == q + ids
            and q[:2] == [1, 3]
            and q[-1] == 4
            and len(m) <= 128
            and len(q) + len(ids) + len(m) <= 256,
            "Exact chat target boundary",
        )
        views[route] = dict(query_ids=q, memory_ids=m)
    return x | dict(views=views, target_ids=ids)


def parse(x):
    """Solve from the visible strings, without consulting construction indices."""
    lines = x["record"].splitlines()
    links = [re.fullmatch(r"Cargo (\d+) uses locker (\d+)\.", s).groups() for s in lines[:2]]
    facts = [re.fullmatch(r"Locker (\d+): ([a-z]+), ([a-z]+)\.", s).groups() for s in lines[2:]]
    (ident,) = re.findall(r"cargo (\d+)", x["question"])
    (slot,) = re.findall("(first|second)", x["question"])
    box = dict(links)[ident]
    answers = {k: (a, b) for k, a, b in facts}
    idx = ORD.index(slot)
    (other,) = [k for k in answers if k != box]
    need(
        len(links) == len(set(dict(links).values())) == len(answers) == len(facts) == 2
        and len(set(answers[box])) == 2
        and answers[box][idx] == x["target"]
        and answers[box][1 - idx] == x["neighbor"]
        and (x["target"] in answers[other]) == x["repeated_on_other"],
        "Visible record",
    )
    return int(links[0][0] != ident), int(facts[0][0] != box), answers[other][idx], facts


def validate(rows):
    need(
        len(rows)
        == len({x["key"] for x in rows})
        == len({(x["record"], x["question"]) for x in rows})
        == 256,
        "Complete, unique bank",
    )
    groups = defaultdict(list)
    counts = Counter()
    positions = Counter()
    exposed = Counter()
    joint = Counter()
    matches = Counter()
    names = set()
    for i, x in enumerate(rows):
        g = x["group"]
        need(
            g == i // 8
            and x["key"] == f"x/{g:02d}/{i // 4 % 2}{i // 2 % 2}{i % 2}"
            and x["target_ids"] == [CODES[x["target"]], 2],
            "Window and word/EOS order",
        )
        a, b, other, facts = parse(x)
        need((a == b) == bool(x["aligned"]) and other != x["target"], "Unique requested slot")
        role = "edit" if x["subject"] == x["edited"] else "stable"
        counts[role, x["target"]] += 1
        positions[role, a, b, x["slot"]] += 1
        exposed[role, x["nuisance"], int(x["repeated_on_other"])] += 1
        joint[role, x["layout"], x["side"], x["wording"], x["target"]] += 1
        words = [w for _, u, v in facts for w in (u, v)]
        for j, word in enumerate(words):
            matches[f"absolute_{j}"] += int(x["target"] == word)
        matches["most_frequent_unique"] += int(words.count(x["target"]) > 1)
        matches["opposite_slot_same_locker"] += int(x["neighbor"] == x["target"])
        matches["other_locker_same_slot"] += int(other == x["target"])
        groups[g].append(x)
    for g, xs in groups.items():
        need(len(xs) == 8, "One unit per window")
        local = set(re.findall(r"\d+", xs[0]["record"]))
        need(len(local) == 4 and not local & names, "Disjoint group identities")
        names.update(local)
        for off in (0, 4):
            left = xs[off : off + 2]
            right = xs[off + 2 : off + 4]
            for side in (left, right):
                need(
                    side[0]["record"] == side[1]["record"]
                    and side[0]["question"] != side[1]["question"],
                    "Same record, different questions",
                )
            for x, y in zip(left, right, strict=True):
                need(
                    x["question"] == y["question"]
                    and (x["target"] != y["target"]) == (x["subject"] == x["edited"]),
                    "Edited and stable answers",
                )
                for route in ("inline", "workspace"):
                    u, v = x["views"][route], y["views"][route]
                    field = "query_ids" if route == "inline" else "memory_ids"
                    if route == "workspace":
                        need(u["query_ids"] == v["query_ids"], "No changed query")
                    diffs = [(a, b) for a, b in zip(u[field], v[field], strict=True) if a != b]
                    need(
                        len(diffs) == 1 and all(a in CODES.values() for a in diffs[0]),
                        "Single-token record edit",
                    )
        for x, y in zip(xs[:4], xs[4:], strict=True):
            lines = x["record"].splitlines()
            need(
                y["record"].splitlines() == [lines[i] for i in (1, 0, 3, 2)]
                and x["question"] == y["question"]
                and x["target"] == y["target"],
                "Order-only twin",
            )
    need(
        len(groups) == 32
        and len(counts) == 8
        and set(counts.values()) == {32}
        and len(positions) == 16
        and set(positions.values()) == {16}
        and len(joint) == 64
        and set(joint.values()) == {4},
        "Joint balance",
    )

    def cells(c):
        return [[*k, v] for k, v in sorted(c.items())]

    return dict(
        groups=len(groups),
        rows=len(rows),
        positions=2 * len(rows),
        role_label=cells(counts),
        role_source_value_slot=cells(positions),
        role_nuisance_repetition=cells(exposed),
        role_layout_side_wording_label=cells(joint),
        shortcuts=dict(matches),
        views={
            r: dict(
                memory_max=max(len(x["views"][r]["memory_ids"]) for x in rows),
                total_max=max(2 + sum(map(len, x["views"][r].values())) for x in rows),
            )
            for r in ("inline", "workspace")
        },
    )


def build(tokenizer):
    tok = form.tokenizer(tokenizer)
    for s, t in (CODES | TITLES).items():
        need(tok.encode(" " + s, add_special_tokens=False).ids == [t], "One token per alternative")
    rows = [tokenize(x, tok) for x in design()]
    summary = validate(rows)
    payload = b"".join(form.canonical(x) + b"\n" for x in rows)
    manifest = dict(
        schema="v27-binding-training-only-01",
        instruction=INSTRUCTION,
        template=form.TEMPLATE_HASH,
        tokenizer=form.TOKENIZER_HASH,
        body=form.sha(payload),
        generator=form.sha(Path(__file__).read_bytes()),
        design=form.sha((HERE / "DESIGN.md").read_bytes()),
        labels=CODES,
        capitalized=TITLES,
        summary=summary,
    )
    return rows, payload, (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()


def verify(tokenizer):
    rows, payload, manifest = build(tokenizer)
    need(
        payload == (HERE / "X.jsonl").read_bytes()
        and manifest == (HERE / "X_MANIFEST.json").read_bytes(),
        "Sealed X rows and manifest",
    )
    return [rows[i : i + 8] for i in range(0, len(rows), 8)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--freeze", action="store_true")
    args = ap.parse_args()
    if args.freeze:
        _, body, seal = build(args.tokenizer)
        with (HERE / "X.jsonl").open("xb") as f:
            f.write(body)
        with (HERE / "X_MANIFEST.json").open("xb") as f:
            f.write(seal)
    print(len(verify(args.tokenizer)), form.sha((HERE / "X_MANIFEST.json").read_bytes()))
