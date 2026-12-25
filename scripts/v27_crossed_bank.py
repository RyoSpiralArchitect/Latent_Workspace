"""Independent, train-only crossed witness material. No model or held-out files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_binding_bank as x1  # noqa: E402
from prepare_v27_selectivity_inputs import canonical, need, sha  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_ft_address02_20261218"
# edited pair, stable pair, replacement at slot 0, replacement at slot 1.
# Fixed by balance of visible labels only. Never use model scores.
TABLE = (
    (1, 0, 0, 2, 2, 3),
    (3, 2, 1, 3, 0, 1),
    (0, 1, 2, 0, 3, 2),
    (2, 3, 3, 1, 1, 0),
)
WORDS = x1.WORDS


def design():
    for block in range(8):
        for family, row in enumerate(TABLE):
            ix = block * 4 + family
            # Schedule both routes on the same pre-declared sequence.
            bits = block ^ (family * 3 % 8)
            link, tag, slot = (bits >> 2, (bits >> 1) & 1, bits & 1)
            wording = family // 2
            a, b, c, d, u, v = (WORDS[i] for i in row)
            cargo = (520 + family * 2, 521 + family * 2)
            boxes = (930 + family * 2, 931 + family * 2)
            # Permute which logical fact is printed first.
            order = family % 2
            for layout, side, subject in product(range(2), repeat=3):
                links = [f"Cargo {n} uses locker {boxes[i ^ link]}." for i, n in enumerate(cargo)]
                name, ordinal = cargo[subject], x1.ORD[slot]
                qs = (
                    f"What is the {ordinal} direction in the locker used by cargo {name}?",
                    f"For cargo {name}, give the {ordinal} direction listed for its locker.",
                )
                values = [[a, b], [c, d]]
                if side:
                    values[0][slot] = (u, v)[slot]
                facts = [f"Locker {boxes[i ^ tag]}: {p}, {q}." for i, (p, q) in enumerate(values)]
                record = "\n".join(links[:: 1 - 2 * layout] + facts[:: 1 - 2 * (layout ^ order)])
                edited = link ^ tag
                pos = subject ^ edited
                y = values[pos][slot]
                yield dict(
                    key=f"x/cross/{ix:02d}/{layout}{side}{subject}",
                    group=ix,
                    cluster=family,
                    link=link,
                    tag=tag,
                    slot=slot,
                    layout=layout,
                    side=side,
                    subject=subject,
                    wording=wording,
                    edited=edited,
                    role="binding",
                    split="train",
                    language="en",
                    target=y,
                    neighbor=values[pos][1 - slot],
                    repeated_on_other=y in values[pos ^ 1],
                    question=qs[wording],
                    record=record,
                )


def project(x):
    q = x["question"]
    link0, link1, f0, f1 = x["record"].splitlines()
    tokens = {k: tuple(sorted(v["query_ids"] + v["memory_ids"])) for k, v in x["views"].items()}
    return dict(
        complete=(q, x["record"]),
        question=q,
        record=x["record"],
        q_memory_bag=(q, tuple(sorted(x["views"]["workspace"]["memory_ids"]))),
        q_inline_bag=(q, tokens["inline"]),
        q_no_links=(q, f0, f1),
        q_no_fact_labels=(q, link0, link1, f0.split(": ")[1], f1.split(": ")[1]),
        q_no_values=(q, link0, link1, f0.split(": ")[0], f1.split(": ")[0]),
        no_ordinal=(x["record"], re.sub(r"first|second", "_", q)),
        no_query_name=(x["record"], re.sub(r"\d+", "_", q)),
    )


def ceilings(rows):
    buckets = defaultdict(lambda: defaultdict(Counter))
    for x in rows:
        for name, pr in project(x).items():
            buckets[name][pr][x["target"]] += 1
    return {
        k: dict(
            classes=len(b),
            ambiguous=sum(len(c) > 1 for c in b.values()),
            rows_at_ambiguous_keys=sum(sum(c.values()) for c in b.values() if len(c) > 1),
            achievable=sum(max(c.values()) for c in b.values()),
            n=len(rows),
        )
        for k, b in buckets.items()
    }


def entry(x):
    return tuple(x[k] for k in ("cluster", "link", "tag", "slot", "layout", "side", "subject"))


def different(a, b):
    return [(x, y) for x, y in zip(a, b, strict=True) if x != y]


def twin(x, index, field):
    return index[entry(x | {field: 1 - x[field]})]


def check_twins(x, index):
    links = x["record"].splitlines()
    for field in ("link", "tag", "subject", "side", "slot", "layout"):
        if field == "slot" and x["side"]:
            continue
        y = twin(x, index, field)
        want = field != "layout" and (field != "side" or x["subject"] == x["edited"])
        need((x["target"] != y["target"]) == want, f"Endpoint {field}")
        a, b = x["views"], y["views"]
        changed = different(a["inline"]["query_ids"], b["inline"]["query_ids"])
        question = different(a["workspace"]["query_ids"], b["workspace"]["query_ids"])
        memory = different(a["workspace"]["memory_ids"], b["workspace"]["memory_ids"])
        if field in ("subject", "slot"):
            need(
                x["record"] == y["record"]
                and not memory
                and changed == question
                and len(changed) == 1,
                f"Query {field}",
            )
        else:
            need(
                x["question"] == y["question"] and not question and changed == memory,
                f"Record {field}",
            )
        if field in ("link", "tag"):
            name = "q_no_links" if field == "link" else "q_no_fact_labels"
            need(
                project(x)[name] == project(y)[name]
                and len(memory) == 2
                and memory[0] == memory[1][::-1],
                f"Assignment {field}",
            )
            need(
                all(project(x)[key] == project(y)[key] for key in ("q_memory_bag", "q_inline_bag")),
                "Same token bags",
            )
        elif field == "layout":
            need(y["record"].splitlines() == [links[i] for i in (1, 0, 3, 2)], "Joint order")
        elif field == "side":
            need(len(memory) == 1 and set(memory[0]) <= set(x1.CODES.values()), "One field edit")


def validate(rows):
    index = {entry(x): x for x in rows}
    need(len(index) == len(rows) == 256 and len({x["key"] for x in rows}) == 256, "Complete X2")
    seen = set()
    labels, positions, roles, repeats, slots, absolutes = (Counter() for _ in range(6))
    for x, expected in zip(rows, design(), strict=True):
        need(
            {k: x[k] for k in expected} == expected
            and x["target_ids"] == [x1.CODES[x["target"]], 2],
            "Fixed X2 order and supervision",
        )
        need((x["question"], x["record"]) not in seen, "Distinct prompts")
        seen.add((x["question"], x["record"]))
        i, j, other, facts = x1.parse(x)
        need(other != x["target"], "Ambiguous address")
        role = "edit" if x["subject"] == x["edited"] else "stable"
        labels[role, x["layout"], x["side"], x["wording"], x["target"]] += 1
        positions[role, i, j, x["slot"]] += 1
        roles[role, x["target"]] += 1
        repeats[role, int(x["repeated_on_other"])] += 1
        slots[role, x["slot"], x["side"], x["target"]] += 1
        for loc, w in enumerate(w for _, u, v in facts for w in (u, v)):
            absolutes[loc] += int(w == x["target"])
        check_twins(x, index)
    for counter, k, n in [
        (roles, 8, 32),
        (positions, 16, 16),
        (labels, 64, 4),
        (repeats, 4, 64),
        (slots, 32, 8),
    ]:
        need(len(counter) == k and set(counter.values()) == {n}, "Joint balance")
    audit = ceilings(rows)
    need(
        audit["complete"]["achievable"] == 256 and audit["no_ordinal"]["achievable"] == 192,
        "Full and ordinal views",
    )
    for k in (
        "no_query_name",
        "q_inline_bag",
        "q_memory_bag",
        "q_no_links",
        "q_no_fact_labels",
        "record",
    ):
        need(audit[k]["achievable"] == 128 and audit[k]["rows_at_ambiguous_keys"] == 256, k)

    def cells(x):
        return [[*k, v] for k, v in sorted(x.items())]

    return dict(
        groups=32,
        independent_id_sets=4,
        rows=len(rows),
        positions=2 * len(rows),
        ceiling=audit,
        absolutes=dict(absolutes),
        role_repeated=cells(repeats),
        role_layout_side_wording_label=cells(labels),
        role_source_value_slot=cells(positions),
        role_slot_side_label=cells(slots),
    )


def build(tokenizer):
    old = [x for g in x1.verify(tokenizer) for x in g]
    tok = x1.form.tokenizer(tokenizer)
    rows = [x1.tokenize(x, tok) for x in design()]
    need(
        not {n for x in old for n in re.findall(r"\d+", x["record"])}
        & {n for x in rows for n in re.findall(r"\d+", x["record"])},
        "New ID sets",
    )
    summary = validate(rows)
    body = b"".join(canonical(x) + b"\n" for x in rows)
    info = dict(
        schema="v27-crossed-training-only-02",
        body=sha(body),
        generator=sha(Path(__file__).read_bytes()),
        parent_generator=sha(Path(x1.__file__).read_bytes()),
        parent_manifest=sha((x1.HERE / "X_MANIFEST.json").read_bytes()),
        design=sha((HERE / "DESIGN.md").read_bytes()),
        tokenizer=x1.form.TOKENIZER_HASH,
        template=x1.form.TEMPLATE_HASH,
        instruction=x1.INSTRUCTION,
        labels=x1.CODES,
        capitalized=x1.TITLES,
        parent_ceiling=ceilings(old),
        summary=summary,
    )
    return rows, body, (json.dumps(info, sort_keys=True, indent=2) + "\n").encode()


def verify(tokenizer):
    rows, body, info = build(tokenizer)
    need(
        body == (HERE / "X.jsonl").read_bytes() and info == (HERE / "X_MANIFEST.json").read_bytes(),
        "Sealed X2 rows and manifest",
    )
    return [rows[i : i + 8] for i in range(0, len(rows), 8)]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--freeze", action="store_true")
    args = ap.parse_args()
    if args.freeze:
        _, body, info = build(args.tokenizer)
        for name, raw in [("X.jsonl", body), ("X_MANIFEST.json", info)]:
            with (HERE / name).open("xb") as f:
                f.write(raw)
    print(len(verify(args.tokenizer)), sha((HERE / "X_MANIFEST.json").read_bytes()))
