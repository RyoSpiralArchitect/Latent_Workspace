"""Freeze or replay inputs only. No Transformers, model, remote access or dispatch."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

import intersections
import revisions
import scoring

BUNDLE = Path(__file__).resolve().parent
sys.path.insert(0, str(BUNDLE.parents[2] / "scripts"))
import prepare_v27_selectivity_inputs as form  # noqa: E402

INSTRUCTION = "Use only the record. Answer with the code word alone."
CAP = 24
MODULES = (revisions, intersections)
FILES = ("PRIMARY.jsonl", "CALIBRATION.jsonl", "CONTROLS.json", "PREFLIGHT.json")


def wordbag(text):
    return tuple(sorted(re.findall(r"\w+|[^\w\s]", text)))


def ceiling(rows, signature):
    """Best possible exact-cell count for a deterministic mapping of this visible feature."""
    groups = defaultdict(Counter)
    for row in rows:
        groups[signature(row)][row["gold"]] += 1
    return sum(max(hist.values()) for hist in groups.values())


def lexicon_and_factors(rows, groups_expected):
    cells = {scoring.key(r): r for r in rows}
    groups = sorted({(r["family"], r["group_id"]) for r in rows})
    form.need(len(groups) == groups_expected and len(rows) == len(cells), "group/row identity")
    all_cells = {
        (f, g, s, q, a, b)
        for (f, g), s, q, a, b in product(
            groups, range(2), ("changed", "stable"), range(2), range(2)
        )
    }
    form.need(set(cells) == all_cells, "missing or unexpected factor cell")
    form.need(
        len({(r["record"], r["question"]) for r in rows}) == len(rows), "duplicate literal input"
    )
    for (f, g), a, b in product(groups, range(2), range(2)):
        before, after, stable = (
            cells[f, g, s, q, a, b]["gold"]
            for s, q in ((0, "changed"), (1, "changed"), (0, "stable"))
        )
        form.need(len({before, after, stable}) == 3, "identity collapse")
        for s, q in product(range(2), ("changed", "stable")):
            r = cells[f, g, s, q, a, b]
            twin = cells[f, g, 1 - s, q, a, b]
            ref = cells[f, g, s, q, 0, 0]
            form.need(r["record"] == cells[f, g, s, "stable", a, b]["record"], "query-only edit")
            form.need(r["question"] == ref["question"] == twin["question"], "query text drift")
            form.need(wordbag(r["record"]) == wordbag(ref["record"]), "layout changed words")
            form.need(r["record"] != twin["record"], "side edit missing")
            form.need(wordbag(r["record"]) == wordbag(twin["record"]), "side lexical shortcut")
            form.need(r["gold"] == ref["gold"], "order altered the answer")
            if q == "stable":
                form.need(r["gold"] == twin["gold"], "bystander changed")
    return cells


def route_view(tok, r):
    def ids(text):
        return tok.encode(text, add_special_tokens=False).ids

    target = ids(" " + r["gold"]) + [2]
    form.need(len(target) == 2, "answer must have one lexical token plus EOS")
    queries = []
    mem = ids("Record: " + r["record"])
    for route in ("inline", "workspace"):
        prompt = form.render(INSTRUCTION, r["question"], r["record"] if route == "inline" else None)
        q = ids(prompt)
        form.need(
            q[:2] == [1, 3]
            and q[-1:] == [4]
            and ids(prompt + " " + r["gold"] + "</s>") == q + target,
            "mismatched actual target at chat boundary",
        )
        m = [] if route == "inline" else mem
        form.need(len(m) <= 128 and len(q) + len(m) + CAP <= 256, "overflow; no truncation")
        queries.append(q)
    return mem, *queries, target


def build_split(tok, primary):
    rows = []
    for mod in MODULES:
        items = mod.make_rows() if primary else mod.make_calibration_rows()
        form.need(
            all(mod.solve(r["record"], r["question"]) == r["gold"] for r in items),
            "independent literal solve",
        )
        rows.extend(items)
    rows.sort(key=scoring.key)
    lexicon_and_factors(rows, 16 if primary else 4)
    lengths = defaultdict(list)
    by_family = {}
    vocab = {}
    for family in sorted({r["family"] for r in rows}):
        part = [r for r in rows if r["family"] == family]
        hist = {}
        for s, role in product(range(2), ("changed", "stable")):
            h = Counter(r["gold"] for r in part if r["side"] == s and r["question_role"] == role)
            if primary:
                form.need(len(h) == 4 and set(h.values()) == {8}, "unbalanced label role")
            hist[f"{s}_{role}"] = dict(sorted(h.items()))
        by_family[family] = dict(
            groups=len(set(r["group_id"] for r in part)),
            rows=len(part),
            labels_by_side_role=hist,
            twins_with_equal_wordbag=sum(
                wordbag(a["record"]) == wordbag(b["record"])
                for a, b in zip(
                    (r for r in part if r["side"] == 0),
                    (r for r in part if r["side"] == 1),
                    strict=True,
                )
            ),
            row_exact_upper_bound_without_record=ceiling(part, lambda r: r["question"]),
            row_exact_upper_bound_without_question=ceiling(part, lambda r: r["record"]),
            row_exact_upper_bound_bag_plus_question=ceiling(
                part, lambda r: (wordbag(r["record"]), r["question"])
            ),
        )
    for r in rows:
        m, qi, qw, target = route_view(tok, r)
        vocab[r["gold"]] = target
        # A future executor can render both views from these literals and compare all three digests.
        r["input_ids_sha256"] = {
            k: form.sha(form.canonical(v))
            for k, v in (("inline_query", qi), ("workspace_query", qw), ("workspace_memory", m))
        }
        r["target_ids"] = target
        for k, v in (("inline_query", qi), ("workspace_query", qw), ("workspace_memory", m)):
            lengths[k].append(len(v))
        lengths["workspace_combined"].append(len(qw) + len(m))
    return rows, dict(
        families=by_family,
        single_code_plus_eos=vocab,
        lengths_min_max={k: [min(v), max(v)] for k, v in lengths.items()},
    )


def literal_shortcut(r):
    """Correct subject, deliberately skip the decisive operation; use printable inputs only."""
    if r["family"] == "revisions":
        name = re.fullmatch(r"What is the current code for (\w+)\?", r["question"])[1]
        log = re.search(rf"\b{name} uses log ([A-Z])\.", r["record"])[1]
        return re.findall(rf"\bLog {log} revision \d+: ([a-z]+)\.", r["record"])[-1]
    name = re.fullmatch(r"Which code is on both (\w+)'s permit and current pass\?", r["question"])[
        1
    ]
    return re.search(rf"^{name}'s current pass: ([a-z]+),", r["record"], re.MULTILINE)[1]


def controls(rows):
    result = {}
    for strategy in ("oracle", "current_changed", "side0", "subject_position"):
        preds = (
            {scoring.key(r): {"text": literal_shortcut(r), "stop": "eos"} for r in rows}
            if strategy == "subject_position"
            else scoring.synthetic_predictions(rows, strategy)
        )
        score = scoring.score(rows, preds)
        result[strategy] = {"total": score["total"], "families": score["families"]}
    return dict(status="DETERMINISTIC_SCORE_CONTROLS_NOT_MODEL_GENERATIONS", strategies=result)


def pretty(obj):
    return (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()


def artifacts(tok):
    primary, p = build_split(tok, True)
    calib, c = build_split(tok, False)
    for field in ("group_id", "record", "question"):
        form.need(
            {r[field] for r in primary}.isdisjoint(r[field] for r in calib),
            f"calibration/primary overlap: {field}",
        )
    data = {
        name: b"".join(form.canonical(r) + b"\n" for r in rows)
        for name, rows in zip(FILES[:2], (primary, calib), strict=True)
    }
    data["CONTROLS.json"] = pretty(controls(primary))
    receipt = dict(
        status="INPUTS_AND_SYNTHETIC_SCORING_ONLY",
        model_calls=0,
        weight_updates=0,
        instruction=INSTRUCTION,
        tokenizer_sha256=form.TOKENIZER_HASH,
        source_template_sha256=form.TEMPLATE_HASH,
        max_new_tokens=CAP,
        primary=p,
        calibration=c,
        data_sha256={k: form.sha(v) for k, v in data.items()},
        primary_planned_replies={
            "per_body_route": len(primary),
            "body_routes": 6,
            "total": len(primary) * 6,
        },
        calibration_planned_separately={
            "base_inline": len(calib),
            "base_workspace_if_admitted": len(calib),
        },
    )
    data[FILES[-1]] = pretty(receipt)
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("action", choices=("write", "verify"))
    args = parser.parse_args()
    out = artifacts(form.tokenizer(args.tokenizer))
    if args.action == "write":
        form.need(not any((BUNDLE / n).exists() for n in out), "refuse to replace artifacts")
    for name, raw in out.items():
        if args.action == "write":
            with (BUNDLE / name).open("xb") as f:
                f.write(raw)
        else:
            form.need((BUNDLE / name).read_bytes() == raw, f"failed byte replay: {name}")
        print(form.sha(raw), name)


if __name__ == "__main__":
    main()
