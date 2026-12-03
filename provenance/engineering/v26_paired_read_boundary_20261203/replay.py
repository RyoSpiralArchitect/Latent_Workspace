"""Post-hoc same-body read-depth intervention; no new model calls or tuning."""

import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw/boolq/cells.jsonl.gz"
FT = HERE.parent / "v26_passage_eval01_20261203/furnace/closed_main_boolq/arm_A.jsonl.gz"
PINS = (
    "c9356c8f8ddccffb990274d05c3d003e55ff913b5d10135f133bc805fff3e8c2",
    "c1dba6b00d3a3b633e19ef1f4bc99de740d7a57b2e7d70658aa0128c91b8df0a",
)


def matrix(path, digest, n):
    blob = gzip.decompress(path.read_bytes())
    assert hashlib.sha256(blob).hexdigest() == digest and len(blob.splitlines()) == n
    result = {}
    for line in blob.splitlines():
        r = json.loads(line)
        if r["route"] not in ("right", "wrong") or r["cut"] not in (4, 8):
            continue
        row = result.setdefault(r["id"], {})
        k = (r["route"], r["cut"])
        assert k not in row and type(r["correct"]) is bool and r["predicted"] in (0, 1)
        assert r["correct"] == (r["predicted"] == r["label"])
        row[k] = r
    assert len(result) == 3270 and all(len(v) == 4 for v in result.values())
    return result


def report():
    base, ft = matrix(BASE, PINS[0], 55590), matrix(FT, PINS[1], 22890)
    assert set(base) == set(ft)
    summary = {}
    for route in ("right", "wrong"):
        ranks = {}
        effects = {}
        for role, obj in (("frozen", base), ("trained_cut4", ft)):
            c = Counter()
            for id_, v in obj.items():
                shallow, deep = v[route, 4], v[route, 8]
                assert all(
                    shallow[k] == deep[k] == base[id_][route, 4][k]
                    for k in ("label", "query_tokens", "memory_tokens")
                )
                c[int(shallow["correct"]), int(deep["correct"])] += 1
            ranks[role] = {
                "both_correct": c[1, 1],
                "only_cut4": c[1, 0],
                "only_cut8": c[0, 1],
                "neither": c[0, 0],
            }
            effects[role] = c[1, 0] - c[0, 1]
        paired = Counter()
        for i, v in base.items():

            def effect(rows):
                return int(rows[route, 4]["correct"]) - int(rows[route, 8]["correct"])

            paired[effect(ft[i]) - effect(v)] += 1
        net = sum(d * n for d, n in paired.items())
        assert net == effects["trained_cut4"] - effects["frozen"]
        summary[route] = dict(
            table=ranks,
            cut4_minus_cut8_correct=effects,
            paired_change_histogram={str(k): paired[k] for k in range(-2, 3)},
            ft_minus_base_net=net,
        )
    return {
        "scope": "SAME_CUT4_BODY_TWO_READ_BOUNDARIES_NOT_CUT8_TRAINING_OR_LAYER_MEDIATION",
        "matched_questions": 3270,
        "base_sha256": PINS[0],
        "trained_sha256": PINS[1],
        "routes": summary,
    }


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2))
