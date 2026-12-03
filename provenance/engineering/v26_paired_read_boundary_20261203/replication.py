"""Report the closed follow-up panel without imputing an unobserved original-model score."""

import hashlib
import json
import sys
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parent.parent / "v26_passage_eval01_20261203/furnace"


def report(arm):
    assert arm in ("arm_A", "arm_B")
    r = ROOT / arm / "raw" / arm
    end = json.loads((r / "FINISHED.json").read_bytes())
    assert end["status"] == f"V26_PASSAGE_{arm.upper()}_COMPLETE" and end["new_sequences"] == 7000
    result = {}
    for dataset, count, metrics in (
        ("boolq", 742, ("correct", "predicted")),
        ("squad", 1000, ("exact", "contains", "f1")),
    ):
        name = f"replication_{dataset}.jsonl"
        raw = (r / name).read_bytes()
        assert end["files"][name] == {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
        cells = {}
        for line in raw.splitlines():
            row = json.loads(line)
            assert row["cut"] == {"arm_A": 4, "arm_B": 8}[arm] and row["route"] in (
                "right",
                "wrong",
            )
            i = (row["id"], row["route"])
            assert i not in cells
            cells[i] = row
        ids = sorted({i for i, k in cells})
        assert len(ids) == count and len(cells) == 2 * count
        result[dataset] = {"n": count, "routes": {}}
        for k in ("right", "wrong"):
            result[dataset]["routes"][k] = {m: fmean(cells[i, k][m] for i in ids) for m in metrics}
    return {
        "arm": arm,
        "scope": "SEPARATE_REPLICATION_ENDPOINT_NO_SAME_ITEM_BASE_GAIN",
        "endpoints": result,
    }


if __name__ == "__main__":
    print(json.dumps(report(sys.argv[1]), sort_keys=True, indent=2))
