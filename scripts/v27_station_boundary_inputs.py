"""Materialize the existing BOUNDARY01 proposal with a separate offline answer key."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_v27_station_boundary as protocol  # noqa: E402
import v27_station_boundary_split as design  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

inp, st = design.inp, design.st
BITS, GAPS = inp.BITS, design.GAPS
HERE = protocol.PLAN.parent


def build(path):
    # A second implementation on token IDs: no parsing of generated answers.
    plan = protocol.PLAN.read_bytes()
    need(plan == design.FILE.read_bytes() and sha(plan) == protocol.PLAN_SHA, "exact prior design")
    pin = json.loads(plan)
    need(pin["generator"] == sha(Path(design.__file__).read_bytes()), "proposal source")
    squares, old, latest = inp.squares(path)
    raw, _, _ = inp.panel.orders.build(path)
    parents = inp.score.index(map(json.loads, raw.splitlines()))
    parents.update(latest)
    tok = st.tokenizer(path)
    pairs = []
    tasks = {}
    labels = {}
    by_gap = {gap: [] for gap in GAPS}
    lf = pin["lf"]
    for u in squares:
        rt = u["route"]
        new = {gap: {} for gap in GAPS}
        for mask in BITS:
            k = u["keys"][mask]
            parent = parents[k]
            q, m = parent["query_ids"], parent["memory_ids"]
            ids = m or q
            loc = [i + 1 for i, x in enumerate(ids) if x == lf]
            need(
                len(loc) == (3 if m else 7) and rt == parent["route"] == old[k]["route"],
                "original input",
            )
            slots = loc[:2] if m else loc[2:4]
            dest = {}
            for gap, index in zip(GAPS, slots, strict=True):
                fresh = ids[:index] + [lf] + ids[index:]
                x, y = (q, fresh) if m else (fresh, [])
                key = st.signature(rt, x, y)
                need(key not in parents and key not in tasks, "novel unique prompt")
                tasks[key] = dict(route=rt, key=key, query_ids=x, memory_ids=y)
                text = tok.decode(fresh, skip_special_tokens=False)
                rec = text.split("Record: ")[1].split("\n\nQuestion: ")[0]
                plain = rec.replace("\n\n", "\n")
                need(
                    st.physical(dict(record=plain)) == old[k]["record"]
                    and design.add_gap(plain, gap) == rec,
                    "gap-only change",
                )
                labels[key] = dict(old[k], key=key, record=st.physical(dict(record=rec)))
                new[gap][mask] = dest[gap] = key
            pairs.append(
                dict(
                    parent=k,
                    nd=inp.position(mask, u["train_first_before"]),
                    site=u["site"],
                    route=rt,
                    keys=dest,
                )
            )
        for gap in GAPS:
            by_gap[gap].append(dict(u, keys=new[gap]))
    need(
        len(labels) == len(tasks) == protocol.COUNT
        and len({(x["route"], *inp.score.at(x)) for x in labels.values()}) == protocol.COUNT
        and {p["parent"] for p in pairs} == old.keys()
        and sha(st.pack(tasks)) == pin["prompts"] == protocol.PROMPTS
        and sha(b"".join(map(encoded, pairs))) == pin["paired_indices"],
        "frozen tasks and pairs",
    )
    return by_gap, labels, tasks, pairs


def files(path):
    _, labels, tasks, pairs = build(path)
    return {
        "prompts/rows.jsonl": st.pack(tasks),
        "offline_only/matches.jsonl": b"".join(map(encoded, pairs)),
        "offline_only/answers.jsonl": st.pack(labels),
        "BOUNDARY_SPLIT.json": protocol.PLAN.read_bytes(),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    blobs = files(args.tokenizer)
    if not args.verify_only:
        args.out.mkdir(mode=0o700, exist_ok=False)
        for name, blob in blobs.items():
            dest = args.out / name
            dest.parent.mkdir(mode=0o700, exist_ok=True)
            with dest.open("xb") as handle:
                handle.write(blob)
    for name, blob in blobs.items():
        need((args.out / name).read_bytes() == blob, "input receipt mismatch")
    print(json.dumps({k: sha(v) for k, v in blobs.items()}, sort_keys=True))
