"""Station-02 order audit: four presentations of each pilot log, still input only."""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_v27_station as score  # noqa: E402
import v27_station_rectangle as s  # noqa: E402

MANIFEST = s.HERE / "STATION_ORDERS.json"


def layouts():
    blocks = defaultdict(dict)
    for orig in s.records():
        if not s.pilot(orig):
            continue
        lines = orig["record"].splitlines()
        for tr, fact in score.SLOTS:
            # Absolute order of the first train ID and logical edited fact.
            order = (tr ^ (orig["group"] % 2), fact ^ orig["line"])
            record = "\n".join(lines[:2][:: 1 - 2 * order[0]] + lines[2:][:: 1 - 2 * order[1]])
            key = f"tr{tr}." + orig["key"]
            if order[1]:
                key = s.twin(key, "line")
            blocks[f"{tr}{fact}"][key] = dict(
                orig, record=record, key=key, line=fact, pilot=s.physical(orig)
            )
    s.need(
        len(blocks) == 4
        and all(len(g) == 32 for g in blocks.values())
        and len({s.physical(x) for g in blocks.values() for x in g.values()}) == 128,
        "four physical orders",
    )
    return dict(sorted(blocks.items()))


def build(path):
    tok = s.tokenizer(path)
    base, old_labels = s.material(path)
    pinned = json.loads((s.HERE / "STATION_02.json").read_bytes())
    small, small_key = s.subset(base, old_labels)
    s.need(
        s.sha(small) == pinned["pilot"]["prompts"]
        and s.sha(small_key) == pinned["pilot"]["answer_key"],
        "pilot lineage",
    )
    by_id = {(item["route"], *score.at(item)): item for item in old_labels.values()}
    tasks = {}
    labels = {}

    def encode(x):
        return tok.encode(x, add_special_tokens=False).ids

    for block in layouts().values():
        for r in block.values():
            rid = s.physical(r)
            for kind, j, pos, q, g in s.questions(r):
                s.need(s.solve(r["record"], q) == g, "order changed label")
                inst = s.INST + (
                    "the single platform letter only."
                    if kind == "link"
                    else "the requested word alone."
                )
                for route in s.ROUTES:
                    orig = by_id[route, r["pilot"], kind, j, pos]
                    ref = base[orig["key"]]
                    inline = route == "inline"
                    prompt = s.render(inst, q, r["record"] if inline else None)
                    query = encode(prompt)
                    memory = [] if inline else encode("Record: " + r["record"])
                    s.need(
                        g == orig["answer"]
                        and (inline or query == ref["query_ids"])
                        and sorted(query + memory) == sorted(ref["query_ids"] + ref["memory_ids"])
                        and encode(prompt + " " + g + "</s>") == query + [orig["answer_id"], 2],
                        "order-only change",
                    )
                    key = s.signature(route, query, memory)
                    tasks[key] = dict(key=key, route=route, query_ids=query, memory_ids=memory)
                    labels[key] = dict(orig, key=key, record=rid)
    repeat = tasks.keys() & base.keys()
    s.need(len(tasks) == len(labels) == 2560 and len(repeat) == 1280, "pilot order intersection")
    s.need(
        all(tasks[k] == base[k] and labels[k] == old_labels[k] for k in repeat),
        "exact reuse identity",
    )
    p, keys = s.pack(tasks), s.pack(labels)
    return (
        p,
        keys,
        dict(
            status="INPUTS_ONLY",
            model_calls=0,
            records=128,
            prompts=s.sha(p),
            answer_key=s.sha(keys),
            generator=s.sha(Path(__file__).read_bytes()),
            station=s.sha((s.HERE / "STATION_02.json").read_bytes()),
            planned=2560,
            also_in_pilot=640,
            also_in_grid=len(repeat),
            unique_across_grid_and_orders=len(tasks.keys() | base.keys()),
        ),
    )


def evaluate(labels, answers, tok):
    gold, views = score.loaded(labels, answers, tok)
    blocks = layouts()
    report = {}
    for route, obs in views.items():
        cells = {}
        units = defaultdict(lambda: defaultdict(list))
        keys = defaultdict(dict)
        for name, block in blocks.items():
            cells[name] = score.edit_table(block, gold, obs)
            for _, _, pairs in score.edits(block, gold):
                modified = pairs[0][0][2][0]
                frame = next(r["pilot"] for r in block.values() if s.physical(r) == modified)
                for i, (a, b) in enumerate(pairs):
                    units[frame]["whole"].extend((a[2], b[2]))
                    units[frame]["all_components"].extend((*a, *b))
                    kind = "change" if i == 0 else "stable"
                    units[frame][kind].extend((a[2], b[2]))
            for r in block.values():
                for j, slot in score.SLOTS:
                    keys[r["pilot"], j, slot][name] = score.triple(r, j, slot)[2]

        s.need(
            len(units) == 16 and len(keys) == 128 and all(len(x) == 4 for x in keys.values()),
            "orders census",
        )
        all4 = {
            k: score.tally([tuple(v[k]) for v in units.values()], obs)
            for k in ("change", "stable", "whole", "all_components")
        }
        report[route] = dict(
            unique=score.flat(gold, obs),
            by_layout=cells,
            all_four_layouts=all4,
            correct_all_four=score.tally([tuple(order.values()) for order in keys.values()], obs),
            pairs={
                axis: score.tally(
                    [(layout[a], layout[b]) for layout in keys.values() for a, b in sides], obs
                )
                for axis, sides in (
                    ("train_order", (("00", "10"), ("01", "11"))),
                    ("fact_order", (("00", "01"), ("10", "11"))),
                )
            },
        )
    return dict(
        routes=report,
        planned=len(labels),
        observed=len(answers),
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        status="INCOMPLETE" if len(answers) < len(labels) else "SCORING_ONLY_NO_PROVENANCE_VERDICT",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--freeze-inputs", action="store_true")
    ap.add_argument("--export", type=Path)
    ap.add_argument("--answers", type=Path)
    ap.add_argument("--answers-sha256")
    ap.add_argument("--scores", type=Path)
    args = ap.parse_args()
    s.need(
        bool(args.answers) == bool(args.scores) == bool(args.answers_sha256),
        "answers, digest and scores together",
    )
    p, keys, info = build(args.tokenizer)
    data = (json.dumps(info, indent=2, sort_keys=True) + "\n").encode()
    if args.freeze_inputs:
        with MANIFEST.open("xb") as f:
            f.write(data)
    s.need(MANIFEST.read_bytes() == data, "frozen order audit")
    if args.answers:
        blob = args.answers.read_bytes()
        s.need(s.sha(blob) == args.answers_sha256, "response hash")
        scores = evaluate(
            score.index(map(json.loads, keys.splitlines())),
            list(map(json.loads, blob.splitlines())),
            s.tokenizer(args.tokenizer),
        )
        scores.update(manifest=s.sha(data), answers_sha256=s.sha(blob))
        with args.scores.open("x") as f:
            f.write(json.dumps(scores, sort_keys=True, indent=2) + "\n")
    if args.export:
        args.export.mkdir(exist_ok=False)
        for sub, blob in (("prompts", p), ("offline_only", keys)):
            d = args.export / sub
            d.mkdir()
            with (d / "rows.jsonl").open("xb") as f:
                f.write(blob)
    print(json.dumps(info, sort_keys=True))
