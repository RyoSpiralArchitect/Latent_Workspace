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
    expected = json.loads(
        (HERE.parent / "v26_phase_b_training_terminal_20261203/TERMINAL_BINDING.json").read_bytes()
    )["arms"][f"arm_{arm}"]
    probe = """
import hashlib,json,pathlib,sys
d=pathlib.Path(sys.argv[1]).parent
assert (d/"main_squad.jsonl").is_file()
s=json.loads((d/"STARTED.json").read_bytes())
assert s["seal"]["source_commit"]=="861c8eac2bb78ef25c626c27afbe2006860ee94b"
r=json.loads((d/"RESTORE.json").read_bytes())
assert r["exact"] and r["arm"]==d.name and r["cut"]==int(sys.argv[2])
assert r["checkpoint"]["sha256"]==sys.argv[3] and r["checkpoint"]["state_sha256"]==sys.argv[4]
assert r["fingerprint"]["completed_steps"]==r["checkpoint"]["completed_steps"]==32
print(hashlib.file_digest(pathlib.Path(sys.argv[1]).open("rb"),"sha256").hexdigest())
"""

    def observed():
        return subprocess.check_output(
            [
                "spiral",
                "run",
                "--dir",
                REMOTE,
                "--",
                "python3",
                "-c",
                probe,
                path,
                str(expected["cut"]),
                expected["checkpoint"]["sha256"],
                expected["checkpoint"]["state_sha256"],
            ],
            text=True,
        ).strip()

    digest = observed()
    with TemporaryDirectory() as tmp:
        subprocess.run(["spiral", "pull", REMOTE + "/" + path, tmp], check=True)
        content = (Path(tmp) / "main_boolq.jsonl").read_bytes()
    require(hashlib.sha256(content).hexdigest() == digest == observed(), "closed stream transfer")
    result = summarize(original(), content, arm, digest)
    archive = HERE / "furnace" / "closed_main_boolq" / f"arm_{arm}.jsonl.gz"
    archive.parent.mkdir(exist_ok=True)
    if archive.exists():
        require(gzip.decompress(archive.read_bytes()) == content, "existing archive differs")
    else:
        with archive.open("xb") as f:
            f.write(gzip.compress(content, compresslevel=6, mtime=0))
    return result


def original():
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
    return base


def summarize(base, content, arm, digest):
    require(arm in ("A", "B"), "arm")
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
                k not in cells
                and labels.setdefault(id_, (x["label"], x["own_memory_tokens"]))
                == (x["label"], x["own_memory_tokens"]),
                "unique cell, consistent label and own memory length",
            )
            require(
                type(x["label"]) is int
                and x["label"] in (0, 1)
                and type(x["predicted"]) is int
                and x["predicted"] in (0, 1)
                and type(x["correct"]) is bool
                and x["correct"] == (x["predicted"] == x["label"]),
                "binary score identity",
            )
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

    def name(route, depth):
        return route + (f"@{depth}" if depth is not None else "")

    def right_alone(v):
        return bool(v["right", cut] and not (v["wrong", cut] or v["latent_empty", None]))

    def profile(obj):
        totals = {name(r, c): sum(v[r, c] for v in obj.values()) for r, c in kinds}
        # In this frozen forced choice, 1 is yes. For binary predictions the
        # gold label and correctness together uniquely recover the prediction.
        yes = {
            name(*k): sum(l1[i][0] if v[k] else 1 - l1[i][0] for i, v in obj.items()) for k in kinds
        }
        tp = {name(*k): sum(l1[i][0] * v[k] for i, v in obj.items()) for k in kinds}
        off = Counter((v["right", cut], v["wrong", cut]) for v in obj.values())
        return dict(
            correct=totals,
            gold_yes=sum(l1[i][0] for i in obj),
            predicted_yes=yes,
            true_yes=tp,
            false_yes={k: yes[k] - tp[k] for k in yes},
            right_only_correct=off[1, 0],
            wrong_only_correct=off[0, 1],
            right_correct_both_wrong_and_empty_incorrect=sum(right_alone(v) for v in obj.values()),
        )

    frozen, learned = profile(orig), profile(tuned)
    by_length = {}
    # Use Phase A's published <=128 training-envelope split, not a tuned cutoff.
    for short, stratum in ((True, "own_memory_le_128"), (False, "own_memory_gt_128")):
        selected = [i for i, (_, size) in l1.items() if (size <= 128) == short]
        old = profile({i: orig[i] for i in selected})
        new = profile({i: tuned[i] for i in selected})
        r, w = f"right@{cut}", f"wrong@{cut}"
        by_length[stratum] = dict(
            items=len(selected),
            base=old,
            trained=new,
            right_delta=new["correct"][r] - old["correct"][r],
            content_gain_net_correct=(new["correct"][r] - new["correct"][w])
            - (old["correct"][r] - old["correct"][w]),
        )
    require(sum(d["items"] for d in by_length.values()) == 3270, "length strata")
    for key, whole in (("base", frozen), ("trained", learned)):
        for stat in ("correct", "predicted_yes", "true_yes", "false_yes"):
            for k, count in whole[stat].items():
                require(sum(p[key][stat][k] for p in by_length.values()) == count, "strata totals")
    delta = {k: v - frozen["correct"][k] for k, v in learned["correct"].items()}
    gains = {}
    for k in sorted(kinds, key=str):
        transitions = Counter((orig[i][k], tuned[i][k]) for i in orig)
        gains[name(*k)] = dict(repaired=transitions[0, 1], lost=transitions[1, 0])
        require(transitions[0, 1] - transitions[1, 0] == delta[name(*k)], "matched net")
    require(
        sum(p["right_delta"] for p in by_length.values()) == delta[f"right@{cut}"]
        and sum(p["content_gain_net_correct"] for p in by_length.values())
        == delta[f"right@{cut}"] - delta[f"wrong@{cut}"],
        "length-matched net",
    )
    context_only = Counter((right_alone(orig[i]), right_alone(tuned[i])) for i in orig)
    strict = "right_correct_both_wrong_and_empty_incorrect"
    require(context_only[0, 1] - context_only[1, 0] == learned[strict] - frozen[strict], strict)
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
        right_alone_pattern_transitions={
            "gained_pattern": context_only[0, 1],
            "lost_pattern": context_only[1, 0],
        },
        fixed_length_split=by_length,
        content_gain_net_correct=delta[f"right@{cut}"] - delta[f"wrong@{cut}"],
    )


def replay(arm):
    require(arm in ("A", "B"), "arm")
    saved = json.loads((HERE / f"MAIN_BOOLQ_{arm}.json").read_bytes())
    content = gzip.decompress(
        (HERE / "furnace" / "closed_main_boolq" / f"arm_{arm}.jsonl.gz").read_bytes()
    )
    digest = hashlib.sha256(content).hexdigest()
    require(digest == saved["trained_file_sha256"], "saved bytes")
    require(summarize(original(), content, arm, digest) == saved, "saved report")


if __name__ == "__main__" and sys.argv[1:2] == ["--replay"]:
    replay(sys.argv[2])
    print("PASS: offline replay of the complete main BoolQ population")
elif __name__ == "__main__":
    out = results(sys.argv[1])
    with (HERE / f"MAIN_BOOLQ_{out['arm']}.json").open("x") as f:
        json.dump(out, f, indent=2, sort_keys=True)
        f.write("\n")
    print(out)
