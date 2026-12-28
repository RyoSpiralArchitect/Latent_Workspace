"""First-token-only diagnostic on archived Booth-O. No model or route tuning."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import sys
import zlib
from collections import defaultdict
from fractions import Fraction
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import route_bounds as bounds  # noqa: E402

original, panel, need = bounds.original, bounds.panel, bounds.need
PIN = "ac7f6eea209e828f1a07ae9b333f76bdca29b34e957ea9db16224ad81326aaf7"
COMPACT = "02c6cee81a6bb03216679d170b31fdbcc40034974b4cee4be2e9b15f0554fd3b"
VOCAB = 32768


def decode(line, index, score):
    row = json.loads(line)
    need(
        row["key"] == score["key"]
        and row["route"] == score["route"] == bounds.ROUTES[index // 5120]
        and row["index"] == index
        and row["token_ids"] == score["token_ids"],
        "Original join",
    )
    src = row["first"]
    compressed = base64.b64decode(src["vector"], validate=True)
    stream = zlib.decompressobj()
    raw = stream.decompress(compressed, VOCAB * 4 + 1)
    need(
        stream.eof
        and not stream.unused_data
        and not stream.unconsumed_tail
        and len(raw) == VOCAB * 4
        and original.sha(raw) == src["sha256"] == score["first_sha256"],
        "Raw vector",
    )
    v = np.frombuffer(raw, dtype="<f4")
    need(
        src["native_dtype"] == "torch.bfloat16"
        and np.isfinite(v).all()
        and not np.any(v.view("<u4") & 0xFFFF),
        "Native representation",
    )
    ids = np.flatnonzero(v == v.max()).tolist()
    need(
        ids == score["winner_set"]
        and ids[0] == src["argmax_id"] == score["token_ids"][0]
        and len(ids) == src["top_ties"] == score["ties"],
        "Native winners",
    )
    out = v.copy()
    for j, value in score["logits"]:
        need(float(v[j]) == value, "Projection value")
        out[j] = -np.inf
    need([int(out.argmax()), float(out.max())] == score["best_outside"], "Projection outside")
    return v


def witness(a, b, displayed):
    """Score-free: exact maximizing non-displayed IDs and mean."""
    need(
        a.shape == b.shape
        and a.ndim == 1
        and len(set(displayed)) == len(displayed) < a.size
        and all(0 <= j < a.size for j in displayed),
        "Joint vocabulary",
    )
    v = np.add(a, b, dtype=np.float64) * 0.5
    need(np.isfinite(v).all(), "Finite mean")
    full = np.flatnonzero(v == v.max()).tolist()
    v[list(displayed)] = -np.inf
    score = float(v.max())
    outsiders = np.flatnonzero(v == score).tolist()
    # Binary64 addition is monotone. Require exact addition for *every*
    # rounded maximizer to exclude a spurious tie or the wrong ordering.
    for i in set(full + outsiders):
        exact = (Fraction(float(a[i])) + Fraction(float(b[i]))) / 2
        need(exact == Fraction(float((float(a[i]) + float(b[i])) / 2)), "Non-exact maximum")
    return dict(outside=outsiders, score=score, winners=full)


def replay(extra, a, b):
    left, right = (dict(y["logits"]) for y in (a, b))
    ids = extra["outside"]
    score = extra["score"]
    need(
        left.keys() == right.keys()
        and type(ids) is list
        and ids
        and ids == sorted(set(ids))
        and all(type(j) is int and 0 <= j < VOCAB and j not in left for j in ids)
        and math.isfinite(score),
        "Outside witness",
    )
    (i, u), (j, v) = a["best_outside"], b["best_outside"]
    cap = (Fraction(u) + Fraction(v)) / 2
    need(
        score <= cap
        and (score < cap or min(ids) >= max(i, j))
        and (i != j or (ids[0] == i and score == cap)),
        "Witness vs route maxima",
    )
    scores = {k: (Fraction(left[k]) + Fraction(right[k])) / 2 for k in left}
    scores.update(dict.fromkeys(ids, Fraction(score)))
    best = max(scores.values())
    winners = sorted(k for k, v in scores.items() if v == best)
    need(
        extra["winners"] == winners and all(type(k) is int for k in extra["winners"]),
        "Mean winners",
    )
    return winners


def originals(path):
    body = (HERE / "BOUNDS.json").read_bytes()
    need(original.sha(body) == COMPACT, "Fixed compact findings")
    obj, base = bounds.build(path)
    raw = b"".join(map(original.encoded, base))
    obj["cells_sha256"] = original.sha(raw)
    need(
        json.loads(body) == obj and raw == (HERE / "ROW_BOUNDS.jsonl").read_bytes(), "Bounds replay"
    )
    _, labels = panel.material(path)
    decisions = {}
    for x in map(json.loads, (original.HERE / "DECISIONS.jsonl").read_bytes().splitlines()):
        decisions[x["key"]] = x
    need(len(decisions) == 10240, "No duplicate original decisions")
    return base, labels, decisions


def witnesses(path, base, decisions):
    info = json.loads((original.HERE / "FINISHED.json").read_bytes())["files"]["PULSES.jsonl"]
    need(info["sha256"] == PIN and path.stat().st_size == info["bytes"], "Private file identity")
    with path.open("rb") as stream:
        need(hashlib.file_digest(stream, "sha256").hexdigest() == PIN, "Original file")
    left = {}
    out = {}
    joint = {k: i for i, x in enumerate(base) for k in x["keys"]}
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for n, (line, decision) in enumerate(zip(f, decisions.values(), strict=True)):
            digest.update(line)
            vector = decode(line, n, decision)
            i = joint[decision["key"]]
            if n < 5120:
                need(i not in left, "Unique left")
                left[i] = vector
            else:
                need(i in left and i not in out, "Exact partner")
                extra = witness(left.pop(i), vector, list(dict(decision["logits"])))
                out[i] = dict(keys=base[i]["keys"], **extra)
    need(
        not left and len(out) == len(base) == 5120 and digest.hexdigest() == PIN, "Complete replay"
    )
    return [out[i] for i in range(len(base))]


def tabulate(items):
    def view(sub):
        return dict(
            n=len(sub),
            hits=sum(x["hit"] for x in sub),
            outside=sum(x["outside"] for x in sub),
            tie=sum(x["tied"] for x in sub),
            new_id=sum(x["winner"] not in x["first_ids"] for x in sub),
        )

    groups = defaultdict(list)
    for x in items:
        groups["".join(str(int(z)) for z in x["first"])].append(x)
    return dict(
        **view(items),
        first_state={s: view(groups[s]) for s in ("00", "01", "10", "11")},
        vs_route={
            name: dict(
                gains=sum(x["hit"] and not x["first"][i] for x in items),
                losses=sum(not x["hit"] and x["first"][i] for x in items),
            )
            for i, name in enumerate(bounds.ROUTES)
        },
    )


def controls_result(rows, index):
    def entry(x):
        key, (_, person, position) = x["factors"], x["query"]
        lookup = index[key, ("link", person, None)]
        direct = index[key, ("direct", person ^ key[1], position)]
        other = index[key, ("composed", person, 1 - position)]
        need(x["target_ids"] == direct["target_ids"], "Matched direct target")

        def observed(endpoint):
            return {
                "link": all(lookup[endpoint]),
                "direct": all(direct[endpoint]),
                "both": all(lookup[endpoint] + direct[endpoint]),
                "other_ordinal": all(other[endpoint]),
                "component_either_route": any(
                    a and b for a, b in zip(lookup[endpoint], direct[endpoint], strict=True)
                ),
            }

        return {"origin": x["origins"][0], "first": observed("first"), "bare": observed("bare")}

    items = [entry(x) for x in rows if x["wrong"] == "same_id"]

    def joint(sub, f):
        return {
            k: sum(m[f][k] for m in sub)
            for k in ("link", "direct", "both", "other_ordinal", "component_either_route")
        }

    def view(sub):
        return dict(n=len(sub), first=joint(sub, "first"), bare=joint(sub, "bare"))

    return dict(
        **view(items),
        by_origin={
            k: view([x for x in items if x["origin"] == k])
            for k in sorted({x["origin"] for x in items})
        },
    )


def bundles(rows, double):
    fixed = {
        tuple(x["before"]): x["controls_24"] == "right"
        for x in map(json.loads, (original.HERE / "STRATUM.jsonl").read_bytes().splitlines())
    }
    assigned = defaultdict(list)
    for x in rows:
        base = x["factors"]
        if base[7]:
            base = panel.flip(base, "edit")
        if double and base[1]:
            base = panel.flip(base, "link")
        assigned[base].append(x)
    flags = []
    for base, cells in sorted(assigned.items()):
        need(len(cells) == (16 if double else 8), "Joint denominator")
        c = fixed[base] and (not double or fixed[panel.flip(base, "link")])
        good = all(x["hit"] for x in cells)
        oracle = all(any(x["first"]) for x in cells)
        native = [all(x["first"][i] for x in cells) for i in (0, 1)]
        need(
            all(x["mix"]["low"] for x in cells) <= good <= all(x["mix"]["high"] for x in cells),
            "Bundle bounds",
        )
        flags.append((base, c, good, oracle, native))

    def stat(items):
        return dict(
            n=len(items),
            success=sum(a for _, _, a, _, _ in items),
            vs_selection={
                s: sum(str(int(b)) + str(int(a)) == s for _, _, a, b, _ in items)
                for s in ("00", "01", "10", "11")
            },
            vs_route={
                name: dict(
                    gains=sum(a and not n[i] for _, _, a, _, n in items),
                    losses=sum(not a and n[i] for _, _, a, _, n in items),
                )
                for i, name in enumerate(bounds.ROUTES)
            },
            successes=[base for base, _, a, _, _ in items if a],
        )

    controlled = [x for x in flags if x[1]]
    need(
        len(flags) == (128 if double else 256) and len(controlled) == (9 if double else 34),
        "Pinned strata",
    )
    return dict(
        all=stat(flags),
        controlled=stat(controlled),
        groups=[stat([x for x in flags if x[0][0] == g]) for g in (0, 1)],
    )


def score(base, labels, decisions, extras):
    rows = []
    for cell, extra in zip(base, extras, strict=True):
        need(cell["keys"] == extra["keys"], "Question join")
        a, b = (decisions[k] for k in cell["keys"])
        winners = replay(extra, a, b)
        top = winners[0]
        target = labels[cell["factors"], cell["query"], "inline"]["answer_ids"]
        hit = top in target
        outside = top not in dict(a["logits"])
        mix = cell["mix"]
        need(
            mix["low"] <= hit <= mix["high"]
            and (mix["state"] == "unresolved" or (mix["state"] == "outside") == outside)
            and (outside or top == mix["candidate"]),
            "Bounds contain full mean",
        )
        if cell["first_ids"][0] == cell["first_ids"][1]:
            need(top == cell["first_ids"][0], "Shared argmax preserved")
        rows.append(
            dict(
                **cell,
                winner=top,
                hit=hit,
                outside=outside,
                tied=len(winners) > 1,
                target_ids=target,
            )
        )
    index = {(x["factors"], x["query"]): x for x in rows}
    report = {}
    for kind in panel.KINDS:
        items = [x for x in rows if x["query"][0] == kind]
        record = dict(
            all=tabulate(items),
            groups=[tabulate([x for x in items if x["factors"][0] == g]) for g in (0, 1)],
        )
        if kind != "link":
            ordinal = [[x for x in items if x["query"][2] == k] for k in (0, 1)]
            record.update(
                ordinals=[tabulate(sub) for sub in ordinal],
                crossed={
                    f"{g}:{j}": tabulate([x for x in sub if x["factors"][0] == g])
                    for j, sub in enumerate(ordinal)
                    for g in (0, 1)
                },
            )
        if kind == "composed":
            record.update(
                common_wrong=[controls_result(sub, index) for sub in ordinal],
                edit=bundles(items, False),
                assignment=bundles(items, True),
            )
        report[kind] = record
    return dict(
        rows=report,
        compact_sha256=COMPACT,
        pulses_sha256=PIN,
        supplement_sha256=original.sha((HERE / "FULL_VECTOR_PLAN.md").read_bytes()),
        model_calls=0,
        new_sequences=0,
        training_updates=0,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        scope="Original Booth only; mean first-token arithmetic, no continuation",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--pulses", type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    table = HERE / "MEAN_WITNESSES.jsonl"
    target = HERE / "MEAN.json"
    if args.write:
        need(args.pulses and not table.exists() and not target.exists(), "Exclusive write from raw")
    base, labels, decisions = originals(args.tokenizer)
    extras = (
        witnesses(args.pulses, base, decisions)
        if args.pulses
        else list(map(json.loads, table.read_bytes().splitlines()))
    )
    obj = score(base, labels, decisions, extras)
    data = b"".join(map(original.encoded, extras))
    obj["table_sha256"] = original.sha(data)
    body = (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if args.write:
        for file, value in ((table, data), (target, body)):
            with file.open("xb") as f:
                f.write(value)
    need(table.read_bytes() == data and target.read_bytes() == body, "Mean replay")
    print(
        json.dumps(
            {
                "replay": "private vectors" if args.pulses else "public witnesses",
                "first": {k: v["all"]["hits"] for k, v in obj["rows"].items()},
                "sha256": original.sha(body),
            }
        )
    )


if __name__ == "__main__":
    main()
