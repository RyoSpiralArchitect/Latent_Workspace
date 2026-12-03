"""Are repaired right answers also repaired by the same FT without a passage?"""

import argparse
import gzip
import json
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

# Several evidence directories contain replay.py; never use the shared "replay" name.
_replay_path = Path(__file__).resolve().with_name("replay.py")
_spec = spec_from_file_location("v26_paired_boolq_20261203_replay", _replay_path)
if _spec is None or _spec.loader is None:
    raise ImportError(f"Cannot load the paired BoolQ replay from {_replay_path}")
bound = module_from_spec(_spec)
_spec.loader.exec_module(bound)


def change(old, new):
    return ("wrong_both", "repair", "loss", "correct_both")[2 * int(old) + int(new)]


def cross(ids, base, trained, cut):
    table = Counter()
    for i in ids:
        marks = []
        for route, k in (("right", cut), ("latent_empty", None), ("closed", None)):
            x, y = base[i, route, k], trained[i, route, k]
            bound.check(
                all(x[a] == y[a] for a in ("id", "label", "query_tokens", "memory_tokens")),
                "same input per transition",
            )
            marks.append(change(x["correct"], y["correct"]))
        table[tuple(marks)] += 1
    cells = [
        dict(right=r, empty=e, closed=c, questions=v) for (r, e, c), v in sorted(table.items())
    ]
    summed = {}
    for r in ("repair", "loss"):
        rows = [k for k in cells if k["right"] == r]

        def count(pred):
            return sum(k["questions"] for k in rows if pred(k))

        summed[r] = dict(
            n=count(lambda k: True),
            both_no_passage_anchors_wrong_before_and_after=count(
                lambda k: k["empty"] == k["closed"] == "wrong_both"
            ),
            both_anchor_predictions_unchanged=count(
                lambda k: all(k[a] in ("wrong_both", "correct_both") for a in ("empty", "closed"))
            ),
            same_transition_on_empty=count(lambda k: k["empty"] == r),
            same_transition_on_closed=count(lambda k: k["closed"] == r),
            same_transition_on_both=count(lambda k: k["empty"] == k["closed"] == r),
        )
    bound.check(sum(k["questions"] for k in cells) == len(ids), "full partition")
    return dict(own_cut=cut, right_transitions=summed, disjoint_cells=cells)


def run():
    data = bound.INPUTS.read_bytes()
    bound.check(bound.sha(data) == bound.PINS["input_gzip"], "original question and gold seal")
    items = json.loads(gzip.decompress(data))["boolq"]
    ids = [i["id"] for i in items]
    bound.check(len(ids) == len(set(ids)) == 3270, "unique identical questions")
    _, base = bound.load(bound.PHASE_A, "original", items)
    arms = {}
    for name, cut in (("A", 4), ("B", 8)):
        _, trained = bound.load(bound.PAIRED / f"arm_{name}.jsonl.gz", name, items)
        arms[name] = cross(ids, base, trained, cut)
        check = bound.contrast(
            [base[i, "right", cut] for i in ids], [trained[i, "right", cut] for i in ids]
        )
        for change_name, official in (("repair", "repaired"), ("loss", "lost")):
            bound.check(
                arms[name]["right_transitions"][change_name]["n"] == check["all"][official],
                "right joint counts",
            )
    return {
        "scope": "POSTHOC_MAIN_BOOLQ_ONLY",
        "question_count": len(ids),
        "pins": bound.PINS,
        "arms": arms,
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--record", action="store_true")
    args = ap.parse_args()
    report = (json.dumps(run(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    out = bound.HERE / "ANCHOR_TRANSITIONS.json"
    if args.record:
        with out.open("xb") as sink:
            sink.write(report)
    bound.check(out.read_bytes() == report, "byte-identical replay")
    print("PASS: right / empty / closed transitions")
