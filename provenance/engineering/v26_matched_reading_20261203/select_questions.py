"""Input-only choice of eight matched reading cases; never loads a model output."""

import argparse
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
INPUT = HERE.parent / "v26_generation_delta_20261203/PHASE_A_MAIN_INPUTS.json.gz"
MANIFEST = ROOT / "configs/v26/depth_sweep_20261201/MANIFEST.json"
SALT = "ltws-v26-squad-paired-reading-v1"


def digest(b):
    return hashlib.sha256(b).hexdigest()


def rank(*parts):
    return digest(json.dumps([SALT, *parts], ensure_ascii=True, separators=(",", ":")).encode())


def inputs():
    blob = INPUT.read_bytes()
    pinned = json.loads(MANIFEST.read_bytes())["files"]["INPUTS.json.gz"]
    if digest(blob) != pinned["sha256"] or len(blob) != pinned["bytes"]:
        raise ValueError("Wrong Phase A inputs")
    return json.loads(gzip.decompress(blob))["squad"], pinned["sha256"]


def selected():
    rows, pin = inputs()
    by_group = defaultdict(list)
    for r in rows:
        by_group[r["group"]].append(r["id"])
    if len(rows) != 1000 or len(by_group) != 48 or len({r["id"] for r in rows}) != 1000:
        raise ValueError("Wrong question/article census")
    groups = sorted(by_group, key=lambda g: (rank("article", g), g))[:8]
    picks = []
    for g in groups:
        i = min(by_group[g], key=lambda id_: (rank("question", g, id_), id_))
        picks.append(
            dict(
                article=g,
                id=i,
                article_rank=rank("article", g),
                question_rank=rank("question", g, i),
            )
        )
    return dict(
        algorithm="lowest SHA-256, salt and domain-separated labels; UTF-8 compact JSON array",
        salt=SALT,
        input_sha256=pin,
        article_population=len(by_group),
        question_population=len(rows),
        selection=picks,
    )


def frozen(record=False):
    s = selected()
    data = (json.dumps(s, sort_keys=True, indent=2) + "\n").encode()
    target = HERE / "SELECTION.json"
    if record:
        with target.open("xb") as f:
            f.write(data)
    if target.read_bytes() != data:
        raise ValueError("Selection changed")
    return s


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--record-selection", action="store_true")
    print(json.dumps(frozen(p.parse_args().record_selection)))
