"""Freeze the 160 layouts, test old support without reading new data."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_relay as prior  # noqa: E402
import run_v27_station_tail as run  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

ROOT = run.PLAN.parent
OPS = [(k, c, j) for k in (0, 1) for c in (0, 1) for j in (0, 1)]


def ledger():
    old = (prior.ROOT / "OBSERVATIONS.jsonl").read_bytes()
    prior_groups = (prior.ROOT / "GROUPS.jsonl").read_bytes()
    need(
        sha(old) == prior.COMPACT
        and sha(prior_groups) == run.relay.SELECTION
        and sha((prior.ROOT / "FINISHED.json").read_bytes()) == run.TERMINAL == prior.TERMINAL,
        "history",
    )
    history = list(map(json.loads, old.splitlines()))
    groups = list(map(json.loads, prior_groups.splitlines()))
    need(len(history) == 12480 and len(groups) == 80, "prior size")
    grid = list(run.probe.operations())
    keep = {}
    for i, rec in enumerate(history):
        ix, x, seq, stop, ref, tail, _ = rec
        _, _, r, _ = grid[i % len(grid)]
        key = groups[i // len(grid)]["keys"][r]
        need(ix == i and x[0] == seq[0], "old order")
        if i == ref:
            need((key, x[0]) not in keep and [v[0] for v in tail] == seq[1:], "unique owner")
            keep[key, x[0]] = i
        need(keep[key, x[0]] == ref and history[ref][2:4] == [seq, stop], "old exact tail")
    need(len(keep) == 625, "old coverage")
    return groups, history, keep


def support():
    groups, history, keep = ledger()
    layouts = []
    for i, g in enumerate(groups):
        for gap in range(2):
            one, two = g["words"]
            prefixes = [run.probe.IDS[w] for w in (one, one.title(), two, two.title())]
            keys = g["keys"][gap * 2 : gap * 2 + 2]
            refs = [keep.get((keys[j], prefixes[2 * k + c])) for k, c, j in OPS]
            common = [
                [c for c in (0, 1) if all(refs[4 * k + 2 * c + j] is not None for j in (0, 1))]
                for k in (0, 1)
            ]
            layouts.append(
                dict(
                    layout=len(layouts),
                    block=i,
                    log=g["log"],
                    platform=g["platform"],
                    nd=g["nd"],
                    row=prior.SIDES[int(g["side"])],
                    cohort=prior.cohort(g),
                    gap="AB"[gap],
                    words=g["words"],
                    keys=keys,
                    first_repeated=g["distinct"] == 3,
                    prefixes=prefixes,
                    refs=refs,
                    matched_forms=common,
                    covered=all(common),
                )
            )
    need(
        len(layouts) == 160
        and sum(r["covered"] for r in layouts) == 91
        and all(r["matched_forms"][1] for r in layouts)
        and sum(x is not None for r in layouts for x in r["refs"]) == 625
        and len({x for r in layouts for x in r["refs"] if x is not None}) == 625,
        "original 91 and 69",
    )
    return layouts, history


def verify_prompts(path, folder):
    tok = run.pilot.form.tokenizer(path)
    rows = run.parent(folder, tok)
    layouts, history = support()
    counts = Counter()
    for a, (_, pair) in zip(layouts, run.groups(rows), strict=True):
        m = pair[0]["memory_ids"]
        s = int(a["row"] == "lower")
        i, j = 29 + 8 * s, 29 + 8 * (1 - s)
        other = {m[j], m[j + 2]}
        need(
            run.prefix_ids(pair) == tuple(a["prefixes"])
            and [x["key"] for x in pair] == a["keys"]
            and (m[i] in other) == a["first_repeated"]
            and m[i + 2] not in other,
            "physical match",
        )
        for ref, (x, k) in zip(a["refs"], run.cells(pair), strict=True):
            if ref is None:
                counts["new"] += 1
            elif k == x["token_ids"][0]:
                need(x["token_ids"] == history[ref][2], "clean prior")
                counts["clean"] += 1
            else:
                counts["pulse_only"] += 1
    need(counts == dict(new=655, clean=320, pulse_only=305), "observed and new")
    return b"".join(map(encoded, layouts)), counts


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--parent", type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    blob, counts = verify_prompts(args.tokenizer, args.parent)
    file = ROOT / "SUPPORT.jsonl"
    if not args.verify_only:
        with file.open("xb") as f:
            f.write(blob)
    need(file.read_bytes() == blob, "layout ledger")
    print(json.dumps(dict(sha256=sha(blob), **counts)))
