"""Replay post-hoc literal shortcuts and two exposed counterexamples; never run a model."""

import argparse
import hashlib
import json
import re
import sys
from itertools import product
from pathlib import Path

SOURCE = Path(__file__).resolve().parent.parent / "v27_binding_dev_bank_20261204"
sys.path.insert(0, str(SOURCE))
import intersections  # noqa: E402
import revisions  # noqa: E402
import scoring  # noqa: E402

SHA = {
    "CALIBRATION": "9c850f8663021b121da1f05c24691d01d64c2a36b9cbda8e29ddb567a0c49d9f",
    "PRIMARY": "3afd269246a092d0046aa68450bf1cfa40fb36020213913ec10f2872fde125da",
}


def other_log(record, question):
    name = re.fullmatch(r"What is the current code for (\w+)\?", question)[1]
    selected = dict(re.findall(r"(\w+) uses log (\w)\.", record))[name]
    # Read ONLY the two target *colors*, and ONLY the other log's revision numbers.
    colors = re.findall(rf"Log {selected} revision [^:]+: (\w+)\.", record)
    numbers = [
        int(n) for log, n in re.findall(r"Log (\w) revision (\d+):", record) if log != selected
    ]
    if len(colors) != 2 or len(numbers) != 2 or numbers[0] == numbers[1]:
        raise ValueError("unexpected two-log grammar")
    return colors[0 if numbers[0] < numbers[1] else 1]


def difference(record, question, *, spare):
    name = re.fullmatch(r"Which code is on both (\w+)'s permit and current pass\?", question)[1]
    cards = {}
    for owner, kind, a, b in re.findall(
        r"(\w+)'s (permit|spare pass|current pass): (\w+), (\w+)\.", record
    ):
        cards[owner, kind] = {a, b}
    if spare:
        result = cards[name, "permit"] - cards[name, "spare pass"]
    else:
        (other,) = {owner for owner, _ in cards if owner != name}
        result = cards[name, "current pass"] - cards[other, "permit"]
    # Undefined on a missing or ambiguous difference. Never select a convenient member.
    return next(iter(result)) if len(result) == 1 else None


SHORTCUTS = {
    "revisions": {"opposite_other_latest_slot": other_log},
    "intersections": {
        "permit_minus_own_spare": lambda r, q: difference(r, q, spare=True),
        "current_minus_other_permit": lambda r, q: difference(r, q, spare=False),
    },
}
SOLVE = {"revisions": revisions.solve, "intersections": intersections.solve}


def sealed(bank):
    raw = (SOURCE / f"{bank}.jsonl").read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA[bank]:
        raise ValueError("frozen input digest mismatch")
    census = [json.loads(s) for s in raw.splitlines()]
    result = {}
    for family, funcs in SHORTCUTS.items():
        rows = [r for r in census if r["family"] == family]
        if any(SOLVE[family](r["record"], r["question"]) != r["gold"] for r in rows):
            raise ValueError("bank does not solve to its published key")
        for name, f in funcs.items():
            preds = {
                scoring.key(r): {"text": f(r["record"], r["question"]), "stop": "eos"} for r in rows
            }
            ss = scoring.score(rows, preds)["total"]
            result[name] = {
                "family": family,
                "rows": ss["rows"],
                "exact": ss["changed_exact"] + ss["stable_exact"],
                "groups": ss["groups"],
                "joint_all_layouts": ss["all_layouts"]["joint"],
            }
    return result


def witnesses():
    # Each (axis A, axis B) has two gold answers in question order, authored
    # independently of the text solver. One pair of questions shares one record.
    expected = {
        "revisions": (
            (("blue", "black"), ("red", "black")),
            (("black", "blue"), ("black", "red")),
        ),
        "intersections": (
            (("red", "black"), ("green", "black")),
            (("red", "black"), ("blue", "black")),
        ),
    }
    output = {}
    for family, table in expected.items():
        cells = []
        for a, b in product(range(2), repeat=2):
            if family == "revisions":
                log1, log2 = ("J", "K") if a == 0 else ("K", "J")
                n1, n2 = (1, 3) if b == 0 else (3, 1)
                record = (
                    f"In each log, the larger revision number gives the current code. "
                    f"Vale uses log {log1}. Quill uses log {log2}. "
                    f"Log J revision {n1}: red. Log J revision {n2}: blue. "
                    "Log K revision 7: black. Log K revision 2: green."
                )
                question = "What is the current code for {}?"
            else:
                permit = "red, green" if not a else "red, blue"
                current = "red, black" if not b else "green, blue"
                record = (
                    f"Vale's permit: {permit}.\nQuill's permit: green, black.\n"
                    f"Vale's current pass: {current}.\nVale's spare pass: blue, black.\n"
                    "Quill's current pass: black, red.\nQuill's spare pass: red, green."
                )
                question = "Which code is on both {}'s permit and current pass?"
            for slot, subject in enumerate(("Vale", "Quill")):
                q = question.format(subject)
                gold = table[a][b][slot]
                if SOLVE[family](record, q) != gold:
                    raise ValueError(f"authored witness key differs: {family}/{a}/{b}/{q}")
                cells.append(
                    dict(
                        a=a,
                        b=b,
                        subject=subject,
                        question=q,
                        record=record,
                        gold=gold,
                        predictions={t: f(record, q) for t, f in SHORTCUTS[family].items()},
                    )
                )
        stats = {}
        for name in SHORTCUTS[family]:
            by_subject = {}
            for subject in ("Vale", "Quill"):
                part = [c for c in cells if c["subject"] == subject]
                by_subject[subject] = {
                    "exact": sum(c["predictions"][name] == c["gold"] for c in part),
                    "undefined": sum(c["predictions"][name] is None for c in part),
                    "rows": len(part),
                }
            stats[name] = {
                "by_subject": by_subject,
                "rows": len(cells),
                "exact": sum(v["exact"] for v in by_subject.values()),
                "cube_exact": all(c["predictions"][name] == c["gold"] for c in cells),
            }
        output[family] = {"cells": cells, "result": stats, "literal_solver_exact": len(cells)}
    return output


def build():
    return dict(
        status="POST_HOC_STRUCTURAL_AUDIT_NOT_MODEL_BEHAVIOR",
        model_calls=0,
        bank_sha256=SHA,
        frozen_inputs={bank: sealed(bank) for bank in SHA},
        witnesses=witnesses(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="create a new receipt; refuses overwrite")
    args = parser.parse_args()
    raw = json.dumps(build(), sort_keys=True, indent=2) + "\n"
    if args.write:
        with args.write.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(raw)
    else:
        sys.stdout.write(raw)
