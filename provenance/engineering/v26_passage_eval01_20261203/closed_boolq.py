"""Source-bound complete BoolQ stream while the other tasks run; never a verdict.

Read an irreversibly closed substream (next file exists) and compare all 3,270
identical items with the frozen host. No model, resampling or selection by outcome.
"""

import gzip
import hashlib
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REMOTE = (
    "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203"
)


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def results(arm):
    require(arm in ("A", "B"), "arm")
    path = f"raw/arm_{arm}/main_boolq.jsonl"
    probe = """
import hashlib,json,pathlib,sys
d=pathlib.Path(sys.argv[1]).parent
assert (d/"main_squad.jsonl").is_file()
s=json.loads((d/"STARTED.json").read_bytes())
assert s["seal"]["source_commit"]=="861c8eac2bb78ef25c626c27afbe2006860ee94b"
assert json.loads((d/"RESTORE.json").read_bytes())["exact"]
print(hashlib.file_digest(pathlib.Path(sys.argv[1]).open("rb"),"sha256").hexdigest())
"""

    def observed():
        return subprocess.check_output(
            ["spiral", "run", "--dir", REMOTE, "--", "python3", "-c", probe, path], text=True
        ).strip()

    digest = observed()
    with TemporaryDirectory() as tmp:
        subprocess.run(["spiral", "pull", REMOTE + "/" + path, tmp], check=True)
        content = (Path(tmp) / "main_boolq.jsonl").read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest == observed(), "closed stream transfer")
    baseline = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
    term = (baseline / "FINISHED.json").read_bytes()
    require(
        hashlib.sha256(term).hexdigest()
        == "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64",
        "Phase A terminal",
    )
    base = gzip.decompress((baseline / "boolq/cells.jsonl.gz").read_bytes())
    require(
        hashlib.sha256(base).hexdigest()
        == json.loads(term)["files"]["boolq/cells.jsonl"]["sha256"],
        "original bytes",
    )
    kinds = {
        ("closed", None),
        ("inline", None),
        ("latent_empty", None),
        *((r, c) for r in ("right", "wrong") for c in (4, 8)),
    }

    def index(data, expected):
        obj = {}
        labels = {}
        lines = data.splitlines()
        require(len(lines) == expected, "complete original cell census")
        for line in lines:
            x = json.loads(line)
            k = (x["route"], x["cut"])
            if k not in kinds:
                continue
            id_ = x["id"]
            cells = obj.setdefault(id_, {})
            require(
                k not in cells and labels.setdefault(id_, x["label"]) == x["label"],
                "unique cell, consistent label",
            )
            require(x["correct"] == (x["predicted"] == x["label"]), "score identity")
            cells[k] = int(x["correct"])
        require(
            len(obj) == 3270 and all(set(c) == kinds for c in obj.values()),
            "complete paired routes",
        )
        return obj, labels

    orig, l1 = index(base, 55590)
    tuned, l2 = index(content, 22890)
    require(l1 == l2, "identical evaluation IDs and labels")
    cut = {"A": 4, "B": 8}[arm]

    def profile(obj):
        totals = {
            r + (f"@{c}" if c is not None else ""): sum(v[r, c] for v in obj.values())
            for r, c in kinds
        }
        off = Counter((v["right", cut], v["wrong", cut]) for v in obj.values())
        return dict(correct=totals, right_only_correct=off[1, 0], wrong_only_correct=off[0, 1])

    frozen, learned = profile(orig), profile(tuned)
    delta = {k: v - frozen["correct"][k] for k, v in learned["correct"].items()}
    gains = {}
    for k in sorted(kinds, key=str):
        transitions = Counter((orig[i][k], tuned[i][k]) for i in orig)
        gains[k[0] + (f"@{k[1]}" if k[1] else "")] = dict(
            repaired=transitions[0, 1], lost=transitions[1, 0]
        )
    return dict(
        status="COMPLETE_MAIN_BOOLQ_ONLY_NOT_DEPTH_OR_QUALITY_VERDICT",
        arm=arm,
        own_cut=cut,
        items=3270,
        trained_file_sha256=digest,
        base=frozen,
        trained=learned,
        correct_delta=delta,
        transitions=gains,
        content_gain_net_correct=delta[f"right@{cut}"] - delta[f"wrong@{cut}"],
    )


if __name__ == "__main__":
    out = results(sys.argv[1])
    with (HERE / f"MAIN_BOOLQ_{out['arm']}.json").open("x") as f:
        json.dump(out, f, indent=2, sort_keys=True)
        f.write("\n")
    print(out)
