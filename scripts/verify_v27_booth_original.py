"""Reproduce original-only Booth contrasts from the pinned compact projection; no model."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_booth_original as contrast  # noqa: E402
import score_v27_booth_original as grading  # noqa: E402
import v27_booth_exchange as secondary  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens, sha  # noqa: E402

HERE = Path(__file__).resolve().parents[1] / "provenance/engineering/v27_booth01_original_20261226"
SOURCE = "cb8d515a97f2e45987534dd887539341caf4209b"
TREE = "277e3ef7a987b84ddd906954c878ab3c8d905c39"
EVIDENCE = "86ecce345e6e618825639bf7b6e7f329261e1bc7a807eed206d941625183d793"


def verify_row(tok, labels, idx, row):
    k, (kind, i, pos), route = idx
    y = labels[idx]
    ids = row["token_ids"]
    need(
        type(ids) is list
        and all(type(t) is int and 0 <= t < 32768 for t in ids)
        and row["stop"] in ("eos", "cap"),
        "native suffix",
    )
    suffix = output_tokens(
        tok, dict(token_ids=ids, stop_reason="eos" if row["stop"] == "eos" else "length"), 24
    )
    spelled, alternate = y["answer_ids"]
    other = ("opposite",) if pos is None else ("sibling", "other_same", "other_crossed")
    rivals = [(1 - i, None)] if pos is None else [(i, 1 - pos), (1 - i, pos), (1 - i, 1 - pos)]
    origins = {"target": y["answer_ids"]}
    for name, (j, ordinal) in zip(other, rivals, strict=True):
        origins[name] = labels[k, (kind, j, ordinal), route]["answer_ids"]
    known = {t: where for where, tokens in origins.items() for t in tokens}
    z = dict(row["logits"])
    outside, high = row["best_outside"]
    need(
        list(z) == sorted(known)
        and len(z) == len(row["logits"])
        and all(math.isfinite(v) for v in z.values())
        and type(outside) is int
        and 0 <= outside < 32768
        and outside not in z
        and math.isfinite(high),
        "candidate and outside projection",
    )
    top = max(*z.values(), high)
    winners = row["winner_set"]
    need(
        type(winners) is list
        and winners
        and all(type(t) is int and 0 <= t < 32768 for t in winners)
        and winners == sorted(set(winners))
        and winners[0] == ids[0]
        and type(row["ties"]) is int
        and len(winners) == row["ties"]
        and set(winners).intersection(z) == {t for t, v in z.items() if v == top}
        and min(set(winners).difference(z), default=None) == (outside if high == top else None),
        "greedy and ties",
    )
    eos = ids[-1] == 2
    text = suffix["text"]
    origin = known.get(ids[0], "outside")
    need(
        row["text"] == text
        and row["origin"] == origin
        and row["key"] == y["key"]
        and row["first"] is (origin == "target")
        and row["exact_first"] is (ids[0] == spelled)
        and row["bare"]
        is (eos and text in (y["answer"], tok.decode([alternate], skip_special_tokens=False)))
        and row["exact"] is (eos and text == y["answer"])
        and row["canonical"] is (ids == [spelled, 2])
        and row["immediate_eos"] is (eos and len(ids) == 2),
        "literal or decision score",
    )
    d = row["step2_eos_deficit"]
    need(
        (
            d is None
            if len(ids) == 1
            else (
                math.isfinite(d)
                and d >= 0
                and (not row["immediate_eos"] or d == 0)
                and (ids[1] <= 2 or d > 0)
            )
        ),
        "EOS gap",
    )

    def total(tokens):
        a, b = (z[t] for t in tokens)
        return max(a, b) + math.log1p(math.exp(-abs(a - b)))

    peer = origins[other[0]]
    need(
        math.isclose(
            row["margin"], total([spelled, alternate]) - total(peer), rel_tol=0, abs_tol=1e-12
        )
        and z[spelled] - z[alternate] == row["requested_case_gap"]
        and max(z[spelled], z[alternate]) - high == row["best_vs_outside"],
        "projected contrasts",
    )
    # We know every named score and the maximum outside. The complete normalizer
    # is NOT derivable from this projection; bound the stored mass instead.
    mass = sum(math.exp(z[t] - top) for t in [spelled, alternate, *peer])
    known_sum = sum(math.exp(v - top) for v in z.values())
    largest_extra = math.exp(high - top)
    lo = mass / (known_sum + (32768 - len(z)) * largest_extra)
    hi = mass / (known_sum + largest_extra)
    need(lo - 1e-12 <= row["pair_mass"] <= hi + 1e-12, "infeasible pair probability")
    return dict(key=row["key"], token_ids=ids, stop_reason=suffix["stop_reason"])


def verify(path, folder=HERE):
    receipt = (folder / "EVIDENCE.json").read_bytes()
    need(sha(receipt) == EVIDENCE, "pinned evidence receipt")
    evidence = json.loads(receipt)
    pins = evidence["products"]

    def product(name):
        b = (folder / name).read_bytes()
        need(sha(b) == pins[name], "product drift: " + name)
        return b

    end = json.loads(product("FINISHED.json"))
    read = json.loads(product("READBACK.json"))
    need(
        end["source"] == read["source"] == SOURCE
        and end["tree"] == TREE
        and pins["FINISHED.json"] == read["terminal"] == evidence["terminal"]
        and end["completed"] == read["decisions"] == 10240
        and end["updates"] == read["missing"] == read["invalid"] == read["forced"] == 0
        and end["status"] == grading.RUN.STATUS
        and all(end[k] == v for k, v in grading.RUN.lineage().items()),
        "receipt lineage",
    )
    tok = panel.tokenizer(path)
    tasks, labels = panel.material(path)
    dev = json.loads(grading.RUN.LOCK.read_bytes())["development"]
    need(encoded(panel.audit(tasks, labels)) == encoded(dev["views"]), "native input grid")
    decisions = contrast.load_decisions(
        folder / "DECISIONS.jsonl", tasks, labels, pins["DECISIONS.jsonl"]
    )
    need(
        list(decisions) == sorted(tasks, key=lambda a: (a[2], tasks[a]["key"])), "native sort order"
    )
    replies = [verify_row(tok, labels, k, x) for k, x in decisions.items()]
    need(
        b"".join(map(encoded, replies)) == product("REPLIES.jsonl")
        and pins["REPLIES.jsonl"] == read["replies_sha256"]
        and sum(len(x["token_ids"]) for x in replies) == read["forwards"],
        "suffix table",
    )
    views, frozen, edits = grading.decisions(labels, decisions)
    need(
        product("STRATUM.jsonl") == b"".join(map(encoded, frozen))
        and product("EDIT_CELLS.jsonl") == b"".join(map(encoded, edits)),
        "joint census and controls",
    )

    need(
        product("SCORES.json")
        == encoded(
            dict(
                views=views,
                readback=read,
                design=grading.RUN.PIN,
                strata=dict(Counter(x["controls_24"] for x in frozen)),
            )
        ),
        "score totals",
    )
    computed = contrast.build(
        SimpleNamespace(
            decisions=folder / "DECISIONS.jsonl",
            sha256=pins["DECISIONS.jsonl"],
            tokenizer=path,
            stratum=folder / "STRATUM.jsonl",
        )
    )
    need(all(product(k) == v for k, v in computed.items()), "contrasts or ordinal pairs")
    need(
        product("EXCHANGE.json")
        == secondary.build(path, folder / "DECISIONS.jsonl", pins["DECISIONS.jsonl"]),
        "assignment and tie checks",
    )
    for name in pins:
        product(name)
    return dict(
        terminal=read["terminal"],
        rows=len(replies),
        strata=len(frozen),
        edit_rows=len(edits),
        observed_forwards=read["forwards"],
        scope="compact only; no reconstruction of the full normalizer or later logits",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    args = ap.parse_args()
    print(json.dumps(verify(args.tokenizer), sort_keys=True))
