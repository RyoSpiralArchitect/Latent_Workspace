"""Materialize the locked diagnostic subset; never send labels to the probe."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_v27_station_boundary as prior  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

BITS = prior.BITS


def inputs(tok):
    root = prior.PLAN
    first = (root / "FIRST_METRICS.jsonl").read_bytes()
    rows, _ = prior.restore(root, tok, first)
    panels = prior.a.paired.align(rows)
    tasks = prior.a.inp.build(tok)[2]
    items = []
    key_set = set()
    for block in panels:
        d = block["10"]

        def loss(b):
            x, y = [d["workspace"][b][g] for g in (prior.A, prior.B)]
            return x["bare"] and not y["bare"]

        if not any(map(loss, BITS)):
            continue
        for b in BITS:
            for side in "01":
                targets = [block[side + j]["target"] for j in "01"]
                ordered = [
                    block[side + j]["workspace"][b][g] for g in (prior.A, prior.B) for j in "01"
                ]
                keys = [x["key"] for x in ordered]
                key_set.update(keys)
                items.append(
                    dict(
                        log=d["log"],
                        entity=d["entity"],
                        platform=d["platform"],
                        frame=d["frame"],
                        nd=b,
                        side=side,
                        lower_loss=loss(b),
                        keys=keys,
                        words=targets,
                        distinct=d["distinct"],
                    )
                )
    need(
        len(items) == 80 and len(key_set) == 320 and sum(x["lower_loss"] for x in items) == 40,
        "all selected platforms, positions and ordinals",
    )
    need(len({x["log"] for x in items}) == 8, "eight source logs")
    return tasks, items


def build(tok, folder):
    p = folder / "furnace"
    rec = (p / "FINISHED.json").read_bytes()
    need(sha(rec) == prior.TERMINAL, "exact parent")
    tasks, items = inputs(tok)
    keys = [k for x in items for k in x["keys"]]
    keep = set(keys)
    selected = {}
    import hashlib

    h = hashlib.sha256()
    with (p / "PULSES.jsonl").open("rb") as f:
        for line in f:
            h.update(line)
            x = json.loads(line)
            if x["key"] not in keep:
                continue
            need(x["key"] not in selected and x["route"] == "workspace", "unique route")
            selected[x["key"]] = dict(
                tasks[x["key"]],
                expected=x["first"]["sha256"],
                token_ids=x["token_ids"],
                stop_reason=x["stop_reason"],
            )
    need(
        h.hexdigest() == json.loads(rec)["files"]["PULSES.jsonl"]["sha256"]
        and selected.keys() == keep,
        "locked historical observations",
    )
    return {
        "rows.jsonl": b"".join(encoded(selected[k]) for k in keys),
        "groups.jsonl": b"".join(map(encoded, items)),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("tokenizer", "parent", "out"):
        ap.add_argument("--" + k, type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    fs = build(a.tokenizer, a.parent)
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
        for name, data in fs.items():
            with (a.out / name).open("xb") as f:
                f.write(data)
    need(all((a.out / k).read_bytes() == x for k, x in fs.items()), "exact re-export")
    print(json.dumps({name: sha(data) for name, data in fs.items()}, sort_keys=True))
