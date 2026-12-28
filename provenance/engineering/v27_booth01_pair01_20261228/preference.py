"""Descriptive decomposition of unforced first-step NLL. No fitting or model calls."""

import argparse
import hashlib
import json
import math
from itertools import product
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27_booth01_original_20261226"
MODELS = ("O", "I", "W")
CHANGES = (("O", "I"), ("O", "W"), ("I", "W"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def cost(item):
    def loss(gap):
        return max(0.0, -gap) + math.log1p(math.exp(-abs(gap)))

    row = -math.log(item["pair_mass"])
    slot = loss(item["margin"])
    case = loss(item["requested_case_gap"])
    result = dict(row=row, slot=slot, case=case, word=row + slot, printed=row + slot + case)
    if not all(math.isfinite(x) and x >= -1e-10 for x in result.values()):
        raise ValueError("invalid first cost")
    return result


def display(item):
    k = item["factors"]
    kind, i, pos = item["question_id"]
    letter = i if kind == "direct" else i ^ k[1]
    return f"{letter ^ k[1] ^ k[3]}{letter ^ k[2] ^ k[4]}:{pos + 1}"


def measure(cases):
    answer = {"n": len(cases), "bodies": {}, "paired": {}}

    def values(x):
        return {
            key: math.fsum(item[x][1][key] for item in cases) / len(cases)
            for key in ("row", "slot", "case", "word", "printed")
        }

    answer["bodies"] = {x: values(x) for x in MODELS}
    for x, y in CHANGES:

        def diff(rows, key):
            d = [item[y][1][key] - item[x][1][key] for item in rows]
            return dict(
                n=len(d),
                lower=sum(z < 0 for z in d),
                higher=sum(z > 0 for z in d),
                equal=d.count(0),
                mean=math.fsum(d) / len(d) if d else None,
                median=median(d) if d else None,
            )

        same = [item for item in cases if item[x][0] == item[y][0]]
        tab = {k: diff(cases, k) for k in answer["bodies"][x]}
        tab["same_first_word_cost"] = diff(same, "word")
        answer["paired"][x + "_to_" + y] = tab
    return answer


def report(tables):
    out = {}
    for path, kind in product(("inline", "workspace"), ("direct", "composed")):
        groups = {f"{i}{j}:{k}": [] for i, j, k in product((0, 1), (0, 1), (1, 2))}
        for key, row in tables["O"].items():
            if row["route"] != path or row["question_id"][0] != kind:
                continue
            group = {}
            for m, table in tables.items():
                sample = table[key]
                if not all(
                    sample[a] == row[a] for a in ("route", "question_id", "factors", "target")
                ):
                    raise ValueError("unmatched")
                group[m] = (sample["token_ids"][0], cost(sample))
            groups[display(row)].append(group)
        if any(len(part) != 256 for part in groups.values()):
            raise ValueError("ordinal census")
        out[path + "/" + kind] = {
            **{name: measure(part) for name, part in groups.items()},
            "all": measure([item for part in groups.values() for item in part]),
            **{
                str(j): measure(
                    [
                        item
                        for name, part in groups.items()
                        if name.endswith(str(j))
                        for item in part
                    ]
                )
                for j in (1, 2)
            },
        }
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    pins = json.loads((HERE / "compact/READBACK.json").read_bytes())["files"]
    files = {
        "O": OLD / "DECISIONS.jsonl",
        **{m: HERE / "compact" / (m + "_DECISIONS.jsonl") for m in "IW"},
    }
    sums = {m: digest(f) for m, f in files.items()}
    if sums["O"] != "c1ad672c1b4035a6056debeb32e223751b726f4ba1ef1a6fa0be22d8029668be" or any(
        sums[m] != pins[files[m].name] for m in "IW"
    ):
        raise ValueError("not verified decisions")

    decisions = {
        m: {v["key"]: v for v in map(json.loads, f.read_bytes().splitlines())}
        for m, f in files.items()
    }
    if not all(len(d) == 10240 and d.keys() == decisions["O"].keys() for d in decisions.values()):
        raise ValueError("unmatched replies")
    data = dict(
        decisions=sums,
        scope="First-step costs only, nats; destinations minus sources",
        cells=report(decisions),
    )
    result = (json.dumps(data, sort_keys=True, allow_nan=False, indent=2) + "\n").encode()
    path = HERE / "PREFERENCE.json"
    if args.write:
        with path.open("xb") as fp:
            fp.write(result)
    if path.read_bytes() != result:
        raise ValueError("drift")
    print(digest(path))
