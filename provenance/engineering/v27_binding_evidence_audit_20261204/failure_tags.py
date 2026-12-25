"""Post-score descriptions of literal wrong answers, not an inference about their causes."""

import sys
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "v27_binding_dev_bank_20261204"))
import scoring  # noqa: E402

COLORS = frozenset({"red", "blue", "green", "black"})
TAGS = (
    "exact",
    "other_subject_current",
    "target_pre_edit",
    "overlap_other_current_and_target_pre_edit",
    "other_wrong_color",
    "non_color_word",
    "off_format",
    "cap",
    "invalid",
    "missing",
)


def classify(pred, *, gold, other_current, pre_edit_target):
    """For one explicitly aligned world/question, or one designated oriented edge.

    Use None when an alternative is inapplicable; do not infer an edge from guessed
    chronology in a four-world design. An exact word at EOS always wins, even if
    some other contextual value happens to equal it. Tags describe coincidence.
    """
    if gold not in COLORS or any(
        v is not None and v not in COLORS for v in (other_current, pre_edit_target)
    ):
        raise ValueError("invalid contextual code; use None for an inapplicable alternative")
    if pred is None:
        return "missing"
    if not isinstance(pred, Mapping) or not isinstance(pred.get("text"), str):
        return "invalid"
    if pred.get("stop") == "cap":
        return "cap"
    if pred.get("stop") != "eos":
        return "invalid"
    text = pred["text"]
    if text == gold:
        return "exact"
    if text not in COLORS:
        return "non_color_word" if scoring.WORD.fullmatch(text) else "off_format"
    if text == other_current and text == pre_edit_target:
        return "overlap_other_current_and_target_pre_edit"
    if text == other_current:
        return "other_subject_current"
    if text == pre_edit_target:
        return "target_pre_edit"
    return "other_wrong_color"


def _counts(tags):
    count = Counter(tags)
    return {name: count[name] for name in TAGS}


def describe_binary_bank(rows, predictions):
    """Describe one verified original binary bank and one body/route prediction map.

    The planned four/five-world C panels have no intrinsic side-0 predecessor: pass explicit
    edge endpoints to classify() instead. Never add multiple edge views as unique cells.
    """
    rows = list(rows)
    scientific = scoring.score(rows, predictions)  # existing bank/key validation, unchanged
    golds = {scoring.key(row): row["gold"] for row in rows}
    details = []
    for k, gold in sorted(golds.items()):
        family, group, side, role, i, j = k
        opposite = "stable" if role == "changed" else "changed"
        other = golds[family, group, side, opposite, i, j]
        before = golds[family, group, 0, role, i, j] if side == 1 else None
        tag = classify(predictions.get(k), gold=gold, other_current=other, pre_edit_target=before)
        details.append(
            dict(zip(scoring.FIELDS, k, strict=True))
            | {
                "gold": gold,
                "other_current": other,
                "pre_edit_target": before,
                "tag": tag,
            }
        )
    counts = _counts(r["tag"] for r in details)
    if counts["exact"] != scientific["total"]["status_counts"]["exact_eos"]:
        raise ValueError("context tags disagree with the strict primary scorer")
    return {
        "rows": len(details),
        "tags": counts,
        "by_family_role": {
            f: {
                role: _counts(
                    r["tag"] for r in details if r["family"] == f and r["question_role"] == role
                )
                for role in scoring.ROLES
            }
            for f in sorted({r["family"] for r in details})
        },
        "cells": details,
    }
