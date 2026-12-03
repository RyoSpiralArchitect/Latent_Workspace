"""Single-task projection of the registered BoolQ statistics plus descriptive controls."""

import argparse
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from latent_workspace import depth_decision as dd  # noqa: E402
from latent_workspace import phase_b_evidence as pe  # noqa: E402

PHASE_A = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw/boolq/cells.jsonl.gz"
PAIRED = HERE.parent / "v26_passage_eval01_20261203/furnace/closed_main_boolq"
INPUTS = HERE.parent / "v26_generation_delta_20261203/PHASE_A_MAIN_INPUTS.json.gz"
CRITERION = ROOT / "configs/v26/PHASE_B_CRITERION_01.json"
PINS = {
    "original": "c9356c8f8ddccffb990274d05c3d003e55ff913b5d10135f133bc805fff3e8c2",
    "A": "c1dba6b00d3a3b633e19ef1f4bc99de740d7a57b2e7d70658aa0128c91b8df0a",
    "B": "59d413e413c8466f409531964e5f795c407a5b746fb26cf96187ab4028ed401a",
    "input_gzip": "1d3ed93ba5ca1cca7ffd2af3a633e9af314d4d009670e6ace53570fc659ee30f",
    "criterion": "6db9dd93a7738ddcf6fbae45ebbd1bd367a1f8d68fd3ff9480db45c9648f4202",
}
SEVEN = {(r, c) for r in ("right", "wrong") for c in (4, 8)} | {
    (r, None) for r in ("closed", "inline", "latent_empty")
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(cond, reason):
    if not cond:
        raise ValueError(reason)


def load(path, role, items):
    raw = gzip.decompress(path.read_bytes())
    check(sha(raw) == PINS[role], "original raw stream hash: " + role)
    lines = raw.splitlines()
    check(len(lines) == (55590 if role == "original" else 22890), "stream census")
    rows = [v for line in lines if ((v := json.loads(line))["route"], v["cut"]) in SEVEN]
    cells = pe.index(rows)
    check(len(cells) == len(rows) == len(items) * 7, "unique paired cells")
    for item in items:
        for r, c in SEVEN:
            v = cells[item["id"], r, c]
            check(type(v["label"]) is int and v["label"] == item["label"], "gold")
            check(v["predicted"] == int(v["logit_yes"] > v["logit_no"]), "native answer")
            check(v["correct"] == (v["label"] == v["predicted"]), "scoring")
    return rows, cells


def contrast(old, new):
    check(len(old) == len(new) == 3270, "paired sizes")
    out = {}
    for label in (None, 0, 1):
        cs = Counter()
        for a, b in zip(old, new, strict=True):
            check(a["id"] == b["id"] and a["label"] == b["label"], "matched item")
            if label is None or b["label"] == label:
                cs.update({(a["correct"], b["correct"]): 1})
        old_correct, new_correct = (
            cs[True, True] + cs[True, False],
            cs[True, True] + cs[False, True],
        )
        out[{None: "all", 1: "gold_yes", 0: "gold_no"}[label]] = dict(
            n=sum(cs.values()),
            old_correct=old_correct,
            new_correct=new_correct,
            repaired=cs[False, True],
            lost=cs[True, False],
            net_correct=new_correct - old_correct,
        )
    check(
        out["all"]["net_correct"] == out["gold_yes"]["net_correct"] + out["gold_no"]["net_correct"],
        "gold split",
    )
    return out


def run():
    ib, cb = INPUTS.read_bytes(), CRITERION.read_bytes()
    check(sha(ib) == PINS["input_gzip"] and sha(cb) == PINS["criterion"], "bound criterion and IDs")
    items = json.loads(gzip.decompress(ib))["boolq"]
    criterion = json.loads(cb)
    ids, groups = [v["id"] for v in items], pe.clusters(items)
    check(len(set(ids)) == len(ids) == 3270 and len(set(groups)) == 2938, "complete main BoolQ")
    ds = {
        role: load(path, role, items)
        for role, path in (
            ("original", PHASE_A),
            ("A", PAIRED / "arm_A.jsonl.gz"),
            ("B", PAIRED / "arm_B.jsonl.gz"),
        )
    }
    for key, v in ds["original"][1].items():
        check(
            all(
                ds[r][1][key][k] == v[k]
                for r in ("A", "B")
                for k in ("label", "query_tokens", "memory_tokens", "own_memory_tokens")
            ),
            "fixed inputs",
        )
    f = pe.frozen_block(ds["original"][0], ids, "accuracy", (4, 8))
    arms = {r: pe.arm_block(ds[r][0], ids, "accuracy", k) for r, k in (("A", 4), ("B", 8))}
    st = dd.task_statistics(
        f, arms, groups, 8, criterion, [criterion["bootstrap"]["seed"], dd.TASKS.index("boolq")]
    )
    check(not st["unscaled"] and st["n"] == len(ids), "published scaling")

    def col(role, r, c):
        return [ds[role][1][i, r, c] for i in ids]

    pairs = {}
    for route, cut in sorted(SEVEN, key=str):
        for old, new in (("original", "A"), ("original", "B"), ("A", "B")):
            name = f"{new}-minus-{old}/{route}" + ("" if cut is None else f"@{cut}")
            pairs[name] = contrast(col(old, route, cut), col(new, route, cut))
    for route in ("right", "wrong"):
        pairs[f"B8-minus-A4/{route}"] = contrast(col("A", route, 4), col("B", route, 8))
        for role in ds:
            pairs[f"read8-minus-read4/{role}/{route}"] = contrast(
                col(role, route, 4), col(role, route, 8)
            )
    return {
        "scope": "CLOSED_MAIN_BOOLQ_ONLY_NOT_A_G0_OR_QUALITY_VERDICT",
        "denominator": 3270,
        "passages": len(set(groups)),
        "source_sha256": PINS,
        "published_statistics": st,
        "registered_in_percentage_points": {
            name: {k: 100 * st["G"] * a for k, a in point.items()}
            for name, point in st["stats"].items()
        },
        "descriptive_paired_counts": pairs,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true")
    ns = ap.parse_args()
    b = (json.dumps(run(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    p = HERE / "RESULT.json"
    if ns.record:
        with p.open("xb") as f:
            f.write(b)
    check(p.read_bytes() == b, "exact offline replay")
    print("PASS: paired BoolQ result")
