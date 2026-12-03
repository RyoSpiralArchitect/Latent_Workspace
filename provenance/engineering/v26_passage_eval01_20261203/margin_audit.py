"""Post-hoc, threshold-free BoolQ check on the already archived score lines."""

import gzip
import hashlib
import json
import math
from itertools import groupby
from statistics import median

import closed_boolq as reader


def auc(cells):
    """Mann–Whitney concordance of gold Yes vs No, giving half credit to ties."""
    neg = pos = twice_pairs = 0
    for _, pairs in groupby(sorted(cells), key=lambda x: x[0]):
        labels = [y for _, y in pairs]
        p, n = sum(labels), labels.count(0)
        twice_pairs += p * (2 * neg + n)
        neg += n
        pos += p
    return twice_pairs / (2 * pos * neg)


def audit(arm):
    assert arm in ("A", "B")
    report = json.loads((reader.HERE / f"MAIN_BOOLQ_{arm}.json").read_bytes())
    ft = gzip.decompress(
        (reader.HERE / f"furnace/closed_main_boolq/arm_{arm}.jsonl.gz").read_bytes()
    )
    assert hashlib.sha256(ft).hexdigest() == report["trained_file_sha256"]
    models = []
    for data in (reader.original(), ft):
        cols = {}
        for line in data.splitlines():
            r = json.loads(line)
            cut = r["cut"]
            if cut is not None and cut not in (4, 8):
                continue
            route = r["route"] + (f"@{cut}" if cut is not None else "")
            col = cols.setdefault(route, {})
            m = r["logit_yes"] - r["logit_no"]
            assert math.isfinite(m) and r["id"] not in col and int(m > 0) == r["predicted"]
            col[r["id"]] = (m, r["label"])
        models.append(cols)
    routes = {}
    for key in sorted(report["base"]["correct"]):
        a, b = (model[key] for model in models)
        assert a.keys() == b.keys() and len(a) == report["items"]
        assert all(a[i][1] == b[i][1] for i in a)
        for col, arm_role in [(a, "base"), (b, "trained")]:
            assert (
                sum((m > 0) == bool(y) for m, y in col.values()) == report[arm_role]["correct"][key]
            )
        routes[key] = {
            "base_auc": auc(a.values()),
            "trained_auc": auc(b.values()),
            "median_paired_margin_shift_by_gold": {
                str(y): median(b[i][0] - m for i, (m, label) in a.items() if label == y)
                for y in (0, 1)
            },
        }
    return dict(
        arm=arm,
        n=report["items"],
        gold_yes=report["base"]["gold_yes"],
        ft_cells_sha256=report["trained_file_sha256"],
        routes=routes,
    )


if __name__ == "__main__":
    import sys

    assert auc([(0, 0), (1, 1)]) == 1 and auc([(0, 0), (0, 1)]) == 0.5
    assert auc([(1, 0), (0, 1)]) == 0
    print(json.dumps(audit(sys.argv[1]), sort_keys=True, indent=2))
