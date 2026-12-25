"""Frozen 3-way overlap controls. This module builds inputs only, never model outputs."""

import argparse
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_card_name_content_panel as base  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_card_overlap01_20261217"
PLAN = HERE / "INPUT_SEAL.json"
INLINE = HERE / "INLINE.jsonl"
WS = HERE / "WORKSPACE.jsonl"
OWNERS = ("Belrin", "Corven", "Melvar", "Talvin")
LEVELS = ("none", "gold", "neighbor")
PLANNED = 1152
TERMINALS = ("V27_OVERLAP_INLINE_COMPLETE", "V27_OVERLAP_WORKSPACE_COMPLETE")
BODY = "2fc18fdc85987d587e1d818d488c0b392834a577ad9ab58a96c9b4f0480ef593"
form = base.form


def design():
    # For a fixed owner + (neighbor, gold) only one permutation of the two
    # remaining colors is used. Opposite parity reverses their roles across owners.
    colors = tuple(base.PALETTE)
    for i, owner in enumerate(OWNERS):
        for perm in itertools.permutations(range(4)):
            inversions = sum(a > b for a, b in itertools.combinations(perm, 2))
            if inversions % 2 != i % 2:
                continue
            n, g, neutral, anchor = (colors[j] for j in perm)
            for name, line, at in itertools.product(range(2), repeat=3):
                card, distractor = base.CARDS[name], base.CARDS[1 - name]
                group = f"ov{i}.{perm[0]}{perm[1]}.n{name}l{line}a{at}"
                question = f"What is the second code on {owner}'s {card}?"
                for level, color in zip(LEVELS, (neutral, g, n), strict=True):
                    other = [anchor, anchor]
                    other[at] = color
                    lines = [
                        f"{owner}'s {card}: {n}, {g}.",
                        f"{owner}'s {distractor}: {other[0]}, {other[1]}.",
                    ]
                    record = "\n".join(lines[::-1] if line else lines)
                    rid = f"{group}.{level}"
                    yield dict(
                        id=rid,
                        triplet=group,
                        owner=owner,
                        card=card,
                        line=line + 1,
                        other_slot=at + 1,
                        overlap=level,
                        record=record,
                        question=question,
                        gold=g,
                        neighbor=n,
                        neutral=neutral,
                        anchor=anchor,
                        target_ids=[base.PALETTE[g], 2],
                        join_sha256=sha(
                            form.canonical([rid, base.INSTRUCTION, record, question, g, n])
                        ),
                    )


def validate(rows):
    """Independently re-parse both cards and check every paired intervention."""
    need(
        len(rows) == len({r["id"] for r in rows}) == PLANNED
        and len({(r["record"], r["question"]) for r in rows}) == PLANNED,
        "unique census",
    )
    groups = defaultdict(dict)
    balance = Counter()
    for r in rows:
        owner, card = r["owner"], r["card"]
        n, g = r["neighbor"], r["gold"]
        lines = r["record"].splitlines()
        need(
            len(lines) == 2 and r["line"] in (1, 2) and r["other_slot"] in (1, 2),
            "exact two-line address",
        )
        active, other = lines[r["line"] - 1], lines[2 - r["line"]]
        need(
            active == f"{owner}'s {card}: {n}, {g}."
            and base.visible_answer(r["record"], r["question"]) == g
            and base.visible_answer(r["record"], r["question"].replace("second", "first")) == n,
            "visible target address",
        )
        payload = other.split(": ")[1].removesuffix(".").split(", ")
        need(
            {g, n, r["neutral"], r["anchor"]} == set(base.PALETTE)
            and payload[2 - r["other_slot"]] == r["anchor"]
            and payload[r["other_slot"] - 1]
            == dict(none=r["neutral"], gold=g, neighbor=n)[r["overlap"]],
            "other card",
        )
        groups[r["triplet"]][r["overlap"]] = r
        balance[owner, card, r["line"], r["other_slot"], r["overlap"], n, g] += 1
    expected = itertools.product(
        OWNERS, base.CARDS, (1, 2), (1, 2), LEVELS, base.PALETTE, base.PALETTE
    )
    need(
        balance == Counter(k for k in expected if k[-1] != k[-2]) and len(groups) == 384, "balance"
    )
    for group in groups.values():
        need(set(group) == set(LEVELS), "complete matched triple")
        rows3 = [group[k] for k in LEVELS]
        need(
            len(
                {
                    (
                        x["question"],
                        x["line"],
                        x["gold"],
                        x["neighbor"],
                        x["other_slot"],
                        x["neutral"],
                        x["anchor"],
                    )
                    for x in rows3
                }
            )
            == 1,
            "constant address",
        )
        for key in ("query_ids", "deferred_memory"):
            columns = list(zip(*(x[key] for x in rows3), strict=True))
            changed = [c for c in columns if len(set(c)) > 1]
            need(
                changed
                == [tuple(base.PALETTE[rows3[0][k]] for k in ("neutral", "gold", "neighbor"))],
                "exact one-token intervention",
            )
        need(
            all(x["deferred_query"] == rows3[0]["deferred_query"] for x in rows3),
            "question stream constant",
        )


def artifacts(tok):
    rows = []
    for r in design():
        q, rec = r["question"], r["record"]
        full = form.render(base.INSTRUCTION, q, rec)
        short = form.render(base.INSTRUCTION, q)
        x, y, m = [base.ids_for(tok, v) for v in (full, short, "Record: " + rec)]
        need(
            "Record:" not in short
            and not any(k in short for k in base.PALETTE)
            and 0 < len(m) <= 128
            and max(len(x), len(y) + len(m)) + base.CAP <= 256
            and all(v[:2] == [1, 3] and v[-1] == 4 for v in (x, y)),
            "packing",
        )
        rows.append(dict(**r, query_ids=x, memory_ids=[], deferred_query=y, deferred_memory=m))
    validate(rows)
    need(all(base.ids_for(tok, k) == [v] for k, v in base.ALTERNATIVES.items()), "single tokens")
    rows.sort(key=lambda r: sha(("v27-overlap01:" + r["id"]).encode()))
    deferred = []
    for row in rows:
        y, m = row.pop("deferred_query"), row.pop("deferred_memory")
        deferred.append(
            dict(
                id=row["id"],
                join_sha256=row["join_sha256"],
                record=row["record"],
                question=row["question"],
                query_ids=y,
                memory_ids=m,
            )
        )
    need(len({tuple(x["query_ids"]) for x in deferred}) == 8, "fixed questions")
    a, b = (b"".join(map(encoded, items)) for items in (rows, deferred))
    return {
        INLINE: a,
        WS: b,
        PLAN: encoded(
            dict(
                schema="v27-card-overlap-01",
                planned=PLANNED,
                triplets=384,
                order=list(LEVELS),
                instruction=base.INSTRUCTION,
                policy=base.POLICY,
                cut=4,
                tokenizer=form.TOKENIZER_HASH,
                template=form.TEMPLATE_HASH,
                inline=sha(a),
                workspace=sha(b),
                protocol=sha((HERE / "PLAN.md").read_bytes()),
            )
        ),
    }


def verified(tok, workspace=False):
    for path, raw in artifacts(tok).items():
        need(path.read_bytes() == raw, f"sealed bytes: {path.name}")
    return list(map(json.loads, (WS if workspace else INLINE).read_bytes().splitlines()))


def role(workspace, former=None, terminal=None):
    contract = SimpleNamespace(
        PLAN=PLAN,
        WS=WS,
        form=form,
        INSTRUCTION=base.INSTRUCTION,
        PLANNED=PLANNED,
        CAP=base.CAP,
        POLICY=base.POLICY,
        FINISHED=TERMINALS[int(workspace)],
        verified=lambda tok: verified(tok, workspace),
    )
    if workspace:
        need(
            sha((former / "furnace/BODY_BEFORE.json").read_bytes()) == BODY
            and sha((former / "furnace/FINISHED.json").read_bytes()) == terminal,
            "verified preceding inline terminal and model",
        )
        contract.FORMER = former
        contract.TERM = terminal
        contract.ROUTE = "original_workspace_cut4"
        contract.CUT = 4
        contract.WORKSPACE_INPUTS = sha(WS.read_bytes())
    return contract


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", required=True, type=Path)
    ap.add_argument("--freeze", action="store_true")
    args = ap.parse_args()
    pin = form.tokenizer(args.tokenizer)
    if args.freeze:
        data = artifacts(pin)
        need(not any(p.exists() for p in data), "new bank only")
        for p, raw in data.items():
            with p.open("xb") as f:
                f.write(raw)
    verified(pin)
    print(PLAN.read_text().strip())
