"""Build the untouched-order counterfactual, not an inference or a training entry."""

import argparse
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_card_overlap as prev  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402
from v27_swap_panel import PINS  # noqa: E402

REV = {"gold": "neighbor", "neighbor": "gold", "none": "none"}
BASE = prev.base


def flip(row):
    """Reverse the requested line and no other bytes of the record."""
    g, n = row["gold"], row["neighbor"]
    lines = row["record"].splitlines()
    i = row["line"] - 1
    head = f"{row['owner']}'s {row['card']}: "
    need(lines[i] == head + f"{n}, {g}.", "Source address")
    lines[i] = head + f"{g}, {n}."
    rec = "\n".join(lines)
    need(BASE.visible_answer(rec, row["question"]) == n, "Visible reversal")
    level = REV[row["overlap"]]
    rid = f"mirror.{row['triplet']}.{level}"
    return dict(
        id=rid,
        parent=row["id"],
        same_level_parent=row["triplet"] + "." + level,
        triplet=row["triplet"],
        gold=n,
        neighbor=g,
        owner=row["owner"],
        card=row["card"],
        other_slot=row["other_slot"],
        question=row["question"],
        record=rec,
        line=row["line"],
        neutral=row["neutral"],
        anchor=row["anchor"],
        overlap=level,
        target_ids=[BASE.PALETTE[n], 2],
    )


def two_only(old, new, g, n):
    p = BASE.PALETTE
    changed = [(a, b) for a, b in zip(old, new, strict=True) if a != b]
    need(changed == [(p[n], p[g]), (p[g], p[n])], "Exactly two opponent tokens reversed")


def inputs(tok):
    inline = prev.verified(tok)
    ws = {r["id"]: r for r in prev.verified(tok, True)}
    records = {(a["question"], a["record"]): a for a in inline}
    seen = set()
    out = []
    for a in inline:
        b = flip(a)
        key = b["question"], b["record"]
        need(key not in seen, "No duplicate twin")
        seen.add(key)
        prior = records.get(key)
        need((prior is not None) == (b["overlap"] == "none"), "Only neutral cases can be reused")
        b["reuse"] = prior["id"] if prior is not None else None
        full = prev.form.render(BASE.INSTRUCTION, *key)
        q = BASE.ids_for(tok, full)
        short = prev.form.render(BASE.INSTRUCTION, key[0])
        qs = BASE.ids_for(tok, short)
        m = BASE.ids_for(tok, "Record: " + key[1])
        old = ws[a["id"]]
        need(
            qs == old["query_ids"]
            and len(m) <= 128
            and max(len(q), len(qs) + len(m)) + BASE.CAP <= 256,
            "Unchanged native question and limits",
        )
        two_only(a["query_ids"], q, a["gold"], a["neighbor"])
        two_only(old["memory_ids"], m, a["gold"], a["neighbor"])
        if prior is not None:
            need(
                prior["other_slot"] != b["other_slot"]
                and prior["target_ids"] == b["target_ids"]
                and prior["query_ids"] == q
                and ws[b["reuse"]]["query_ids"] == qs
                and ws[b["reuse"]]["memory_ids"] == m,
                "Exact existing neutral twin",
            )
        for prompt, tokens in ((full, q), (short, qs)):
            for word in [b["gold"], b["gold"].title(), b["neighbor"], b["neighbor"].title()]:
                need(
                    BASE.ids_for(tok, prompt + " " + word + "</s>")
                    == tokens + [BASE.ALTERNATIVES[word], 2],
                    "Exact opponent and EOS boundary",
                )
        b.update(
            inline=dict(query_ids=q, memory_ids=[]), workspace=dict(query_ids=qs, memory_ids=m)
        )
        out.append(b)

    need(
        len({x["id"] for x in out}) == len(out) == 1152
        and {x["parent"] for x in out} == {x["same_level_parent"] for x in out} == set(ws)
        and len({x["triplet"] for x in out}) == 384,
        "Bijections, no dropped orientations",
    )
    out.sort(key=lambda x: sha(("v27-mirror01:" + x["id"]).encode()))
    return out


def reversal_score(a, b, g, n):
    """Only parsed bare word + EOS successes. Never promote an explanatory suffix."""

    def decode(r):
        ids, stop = r["token_ids"], r["stop_reason"]
        need(
            0 < len(ids) <= BASE.CAP
            and 2 not in ids[:-1]
            and all(type(t) is int and 0 <= t < 32768 for t in ids)
            and (
                (stop == "length" and len(ids) == BASE.CAP and ids[-1] != 2)
                or (stop == "eos" and ids[-1] == 2)
            ),
            "Complete reply",
        )
        if len(ids) != 2 or stop != "eos":
            return None
        return next((s.lower() for s, i in BASE.ALTERNATIVES.items() if ids[0] == i), None)

    need(g in BASE.PALETTE and n in BASE.PALETTE and g != n, "Color pair")
    pair = decode(a), decode(b)
    return {
        (g, n): "both_correct",
        (n, g): "both_neighbor",
        (g, g): "constant_" + g,
        (n, n): "constant_" + n,
    }.get(pair, "off_pair")


def freeze(tok):
    rs = inputs(tok)
    raw = b"".join(map(encoded, rs))
    return raw, encoded(
        dict(
            schema="v27-order-only-mirror-01",
            source=sha(Path(__file__).read_bytes()),
            parent=sha(prev.PLAN.read_bytes()),
            parent_terminals=list(PINS),
            cut=4,
            policy=BASE.POLICY,
            rows=len(rs),
            triples=384,
            reuse_per_route=384,
            additional_replies_if_admitted=1536,
            executed=0,
            per_color=Counter(x["gold"] for x in rs),
            sha256=sha(raw),
            exact_record_edge="parent",
            same_relative_overlap_edge="same_level_parent",
            split="exposed_diagnostic_only_never_train",
        )
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    a = parser.parse_args()
    raw, seal = freeze(prev.form.tokenizer(a.tokenizer))
    a.out.mkdir(exist_ok=False)
    for name, data in [("ROWS.jsonl", raw), ("SEAL.json", seal)]:
        with (a.out / name).open("xb") as f:
            f.write(data)
    print(seal.decode())
