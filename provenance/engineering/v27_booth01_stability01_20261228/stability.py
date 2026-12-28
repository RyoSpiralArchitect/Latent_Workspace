"""Post-hoc stability of the same 256 Booth edits, from sealed decisions only."""

import argparse
import hashlib
import json
import statistics
from collections import Counter
from itertools import product
from math import isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAIR = HERE.parent / "v27_booth01_pair01_20261228"
AUDIT = "fa22d39051d6b1ff89c7d5abb45d6efb74456d094ae928efefe7b8639ff6bcc3"
MODELS = ("I", "W")
QUESTIONS = tuple(product((0, 1), repeat=2))
UNITS = tuple(product((0, 1), repeat=8))  # drop the edit bit, keep case


def require(value, reason):
    if not value:
        raise ValueError(reason)


def checked(path, digest):
    raw = path.read_bytes()
    require(hashlib.sha256(raw).hexdigest() == digest, path.name)
    return raw


def load():
    proof = json.loads(checked(PAIR / "CROSSCHECK.json", AUDIT))
    data = {}
    for m in MODELS:
        name = PAIR / "compact" / f"{m}_DECISIONS.jsonl"
        blob = checked(name, proof["raw"][m]["decisions_sha256"])
        rows = {}
        for line in blob.splitlines():
            row = json.loads(line)
            kind, person, slot = row["question_id"]
            if kind != "composed" or row["route"] != "workspace":
                continue
            bits = tuple(row["factors"])
            key = (bits[:7] + bits[8:], (person, slot), bits[7])
            require(key not in rows, "duplicate question")
            require(isfinite(row["margin"]), "nonfinite margin")
            require(
                row["bare"]
                == (row["text"].lower() == row["target"].lower() and row["stop"] == "eos"),
                "bare reply",
            )
            rows[key] = row
        require(set(rows) == set(product(UNITS, QUESTIONS, (0, 1))), "incomplete panel")
        data[m] = rows
    for k, a in data["I"].items():
        b = data["W"][k]
        require((a["key"], a["target"]) == (b["key"], b["target"]), "mismatched question")
    return data


def split(rows, unit):
    changed = [q for q in QUESTIONS if rows[unit, q, 0]["target"] != rows[unit, q, 1]["target"]]
    require(len(changed) == 1, "not a single word edit")
    person, slot = changed[0]
    return {
        "edited": changed,
        "neighbor": [(person, 1 - slot)],
        "other": [(1 - person, j) for j in (0, 1)],
    }


def flow(pairs):
    counts = Counter(pairs)
    return {
        "n": counts.total(),
        "both": counts[True, True],
        "neither": counts[False, False],
        "gain": counts[False, True],
        "loss": counts[True, False],
    }


def compare(data):
    groups = {u: split(data["I"], u) for u in UNITS}

    def keys(unit, group):
        sides = groups[unit]
        if group == "stable":
            return sides["neighbor"] + sides["other"]
        if group == "joint":
            return QUESTIONS
        return sides[group]

    def passed(m, u, group, endpoint):
        return all(data[m][u, q, b][endpoint] for q in keys(u, group) for b in (0, 1))

    matched = [u for u in UNITS if all(passed(m, u, "edited", "bare") for m in MODELS)]
    out = {}

    for label, cohort in (("all", UNITS), ("both_edited_bare", matched)):
        units = {}
        for group in ("joint", "edited", "stable", "neighbor", "other"):
            units[group] = {
                kind: flow(
                    (passed("I", u, group, kind), passed("W", u, group, kind)) for u in cohort
                )
                for kind in ("bare", "first")
            }
        questions = {}
        for group in ("stable", "neighbor", "other"):
            pairs = [(u, q) for u in cohort for q in keys(u, group)]
            questions[group] = {
                m: stability([(data[m][u, q, 0], data[m][u, q, 1]) for u, q in pairs])
                for m in MODELS
            }
        out[label] = {"units": units, "question_pairs": questions}

    events = []
    for u in UNITS:
        i, w = [passed(m, u, "joint", "bare") for m in MODELS]
        if i == w:
            continue
        changes = []
        for group in ("edited", "neighbor", "other"):
            for q in keys(u, group):
                for b in (0, 1):
                    a, z = [data[m][u, q, b] for m in MODELS]
                    if a["bare"] != z["bare"]:
                        changes.append(
                            {
                                "group": group,
                                "question": q,
                                "edit": b,
                                "key": a["key"],
                                "target": a["target"],
                                "text_I": a["text"],
                                "text_W": z["text"],
                                "first_I": a["first"],
                                "first_W": z["first"],
                                "ties_I": a["ties"],
                                "ties_W": z["ties"],
                            }
                        )
        events.append(
            {
                "before": "".join(map(str, u[:7] + (0,) + u[7:])),
                "gain": w,
                "both_edited_bare": u in matched,
                "changes": changes,
            }
        )
    out["joint_transitions"] = events
    # One common exclusion mask, using both models and all eight first vectors.
    for cohort, subset in (("all", UNITS), ("both_edited_bare", matched)):
        strict = [
            u
            for u in subset
            if all(data[m][u, q, b]["ties"] == 1 for m, q, b in product(MODELS, QUESTIONS, (0, 1)))
        ]
        out[cohort]["strict_first_maxima_joint"] = {
            endpoint: flow(
                (passed("I", u, "joint", endpoint), passed("W", u, "joint", endpoint))
                for u in strict
            )
            for endpoint in ("bare", "first")
        }
    return out


def stability(pairs):
    gaps = [abs(b["margin"] - a["margin"]) for a, b in pairs]

    def same(a, b):
        return a["token_ids"][0] == b["token_ids"][0]

    return {
        "n": len(pairs),
        "bare_pair": sum(a["bare"] and b["bare"] for a, b in pairs),
        "first_pair": sum(a["first"] and b["first"] for a, b in pairs),
        "same_wrong_id": sum(same(a, b) and not (a["first"] or b["first"]) for a, b in pairs),
        "different_id": sum(not same(a, b) for a, b in pairs),
        "different_text": sum(a["text"] != b["text"] for a, b in pairs),
        "ties_either": sum(max(a["ties"], b["ties"]) > 1 for a, b in pairs),
        "mean_abs_margin_change": round(statistics.mean(gaps), 8),
        "median_abs_margin_change": round(statistics.median(gaps), 8),
    }


def render():
    return json.dumps(compare(load()), indent=2, sort_keys=True, allow_nan=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--print", action="store_true", help="emit the recomputation instead of checking it"
    )
    args = parser.parse_args()
    summary = render()
    if args.print:
        print(summary, end="")
    else:
        require(summary.encode() == (HERE / "SUMMARY.json").read_bytes(), "summary mismatch")
        print("PASS: sealed Workspace decisions, 256 edits and both cohort summaries")
