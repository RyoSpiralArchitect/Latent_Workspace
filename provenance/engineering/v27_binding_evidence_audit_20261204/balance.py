"""Exposed post-review footprint collisions. No model, tokenization, or new evaluation bank."""

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

import audit


def bag(record):
    """A literal word-and-punctuation multiset, NOT a BPE or position fingerprint."""
    return tuple(sorted(re.findall(r"\w+|[^\w\s]", record)))


def name_count(record, question):
    if question == "Which code is on both Quill's permit and current pass?":
        return "black"
    if question != "Which code is on both Vale's permit and current pass?":
        raise ValueError("published shortcut is defined only for the two witness names")
    freq = Counter(bag(record))
    return "red" if freq["red"] == 4 else "green" if freq["green"] == 4 else "blue"


def card_record(permits, currents, spares):
    lines = []
    for kind, cards in (("permit", permits), ("current pass", currents), ("spare pass", spares)):
        for owner, (a, b) in zip(("Vale", "Quill"), cards, strict=True):
            lines.append(f"{owner}'s {kind}: {a}, {b}.")
    return "\n".join(lines)


def fixtures():
    r, g, b, k = "red", "green", "blue", "black"
    spares = ((b, k), (r, g))
    # Current assignments swap; the other subject's permit intersects either current card at blue.
    fixed = ((r, g), (b, k))
    swapped = ((r, b), (g, b))
    # For the third pair only, a spare in the *other* subject absorbs the bag change.
    # This makes even a rule using the target current AND other permit (and full bag)
    # observationally identical between sides, without claiming a pure one-field perturbation.
    named_rule_pair = (
        card_record(((r, b), (b, k)), ((r, g), (b, r)), ((b, k), (g, k))),
        card_record(((g, b), (b, k)), ((r, g), (b, r)), ((b, k), (r, k))),
    )
    revision_cells = audit.witnesses()["revisions"]["cells"]
    records = tuple(
        next(c["record"] for c in revision_cells if c["a"] == 0 and c["b"] == s) for s in (0, 1)
    )
    return {
        "current_assignment": (
            "intersections",
            (card_record(fixed, swapped, spares), card_record(fixed, swapped[::-1], spares)),
            ((r, b), (g, b)),
            "all_literal_lines_except_both_current_passes",
        ),
        "permit_assignment": (
            "intersections",
            (card_record(swapped, fixed, spares), card_record(swapped[::-1], fixed, spares)),
            ((r, b), (g, b)),
            "all_literal_lines_except_both_permits",
        ),
        "permit_with_other_spare_compensation": (
            "intersections",
            named_rule_pair,
            ((r, b), (g, b)),
            "all_literal_lines_except_vale_permit_and_quill_spare",
        ),
        "version_numbers_only": (
            "revisions",
            records,
            ((b, k), (r, k)),
            "all_text_with_only_target_log_revision_numbers_masked",
        ),
    }


def visible(record, projection):
    if projection == "all_text_with_only_target_log_revision_numbers_masked":
        return re.sub(r"Log J revision \d+:", "Log J revision #:", record)
    patterns = {
        "all_literal_lines_except_both_current_passes": r"^\w+'s current pass:",
        "all_literal_lines_except_both_permits": r"^\w+'s permit:",
        "all_literal_lines_except_vale_permit_and_quill_spare": (
            r"^(Vale's permit:|Quill's spare pass:)"
        ),
    }
    return "\n".join(
        line for line in record.splitlines() if not re.match(patterns[projection], line)
    )


def pair_result(family, records, expected, projection):
    if (
        records[0] == records[1]
        or bag(records[0]) != bag(records[1])
        or visible(records[0], projection) != visible(records[1], projection)
    ):
        raise ValueError("counterpair does not collide in the claimed projection")
    if expected[0][0] == expected[1][0] or expected[0][1] != expected[1][1]:
        raise ValueError("wrong edited/stable labels")
    signatures = defaultdict(Counter)
    cells = []
    for side, record in enumerate(records):
        for i, subject in enumerate(("Vale", "Quill")):
            q = (
                f"What is the current code for {subject}?"
                if family == "revisions"
                else f"Which code is on both {subject}'s permit and current pass?"
            )
            gold = audit.SOLVE[family](record, q)
            if gold != expected[side][i]:
                raise ValueError("visible solver disagrees with independently assigned truth")
            signatures[q, bag(record), visible(record, projection)][gold] += 1
            pred = {s: f(record, q) for s, f in audit.SHORTCUTS[family].items()}
            if family == "intersections":
                pred["published_name_and_color_count"] = name_count(record, q)
            cells.append(
                {
                    "side": side,
                    "subject": subject,
                    "question": q,
                    "gold": gold,
                    "shortcut_outputs": pred,
                }
            )
    limit = sum(max(t.values()) for t in signatures.values())
    if limit != 3 or len(signatures) != 2:
        raise ValueError("expected a genuine target-label conflict, not just different inputs")
    return {
        "records": records,
        "cells": cells,
        "projection": projection,
        "visible_text_shared": visible(records[0], projection),
        "full_lexical_bag_equal": True,
        "question_plus_bag_plus_projection_max_exact": limit,
        "rows": 4,
        "shortcut_exact": {
            s: sum(c["shortcut_outputs"][s] == c["gold"] for c in cells)
            for s in cells[0]["shortcut_outputs"]
        },
    }


def build():
    reviewed = Path(__file__).with_name("AUDIT.json")
    data = json.loads(reviewed.read_bytes())
    if data != audit.build():
        raise ValueError("reviewed audit receipt does not replay")
    old = data["witnesses"]["intersections"]["cells"]
    exact = sum(name_count(c["record"], c["question"]) == c["gold"] for c in old)
    if len(old) != 8 or exact != 8:
        raise ValueError("reviewer's original name-and-count shortcut did not reproduce")
    return {
        "status": "EXPOSED_POST_HOC_IDENTIFIABILITY_FIXTURES_ONLY",
        "model_calls": 0,
        "reviewed_audit_sha256": hashlib.sha256(reviewed.read_bytes()).hexdigest(),
        "original_name_count_rule": {"rows": len(old), "exact": exact},
        "pairs": {k: pair_result(*fixture) for k, fixture in fixtures().items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, help="optional new receipt, never overwrite")
    args = parser.parse_args()
    raw = json.dumps(build(), indent=2, sort_keys=True) + "\n"
    if args.write:
        with args.write.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(raw)
    else:
        print(raw, end="")
