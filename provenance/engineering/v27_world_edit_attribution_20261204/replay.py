"""Separate literal target availability from exact output on closed affected twin rows."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "v26_preservation_outcomes_20261203"
sys.path.insert(0, str(PREVIOUS))
import world_groups as wg  # noqa: E402


def contains(text, gold):
    """Casefolded whole token; an inventory integer must not be embedded in a numeral."""
    if re.fullmatch(r"n[a-z]{9}", gold):
        pattern = rf"(?<!\w){gold}(?!\w)"
    elif re.fullmatch(r"[0-9]+", gold):
        pattern = rf"(?<![\w.+−-])(?<!\d,){gold}(?!\w|[.,]\d)"
    else:
        raise ValueError("Unexpected world target")
    return bool(re.search(pattern, text.casefold()))


def nonexact(text, own, opposite):
    if wg.norm(text) == own or own == opposite:
        raise ValueError("Expected an incorrect output and distinct targets")
    present, lure = contains(text, own), contains(text, opposite)
    if present:
        return "present_with_opposite" if lure else "present_without_opposite"
    if lure:
        return "absent_with_opposite"
    return "absent_exact_abstention" if wg.norm(text) == "not specified" else "absent_other"


CLASSES = (
    "present_without_opposite",
    "present_with_opposite",
    "absent_with_opposite",
    "absent_exact_abstention",
    "absent_other",
)


def analyze(groups):
    row_counts, group_counts, target_types = Counter(), Counter(), Counter()
    detail = {op: Counter(dict.fromkeys(CLASSES, 0)) for op in ("gain", "loss")}
    group_detail = {
        op: Counter(dict.fromkeys(("all_present", "all_absent", "mixed"), 0)) for op in detail
    }
    for group, twins in groups.items():
        if set(twins) != {0, 1}:
            raise ValueError(f"Missing endpoint: {group}")
        before, after, changed = [], [], []
        for side in (0, 1):
            row = twins[side]
            own, opposite = (wg.norm(twins[s]["context"]["target"]) for s in (side, 1 - side))
            if own == opposite:
                raise ValueError(f"Unaffected targets: {group}")
            target_types["integer" if own.isdecimal() else "nonce_name"] += 1
            x, y = (row[k]["exact_match"] for k in ("base", "trained"))
            before.append(x)
            after.append(y)
            if x == y:
                row_counts["both_correct" if x else "both_incorrect"] += 1
                continue
            op = "gain" if y else "loss"
            missed = row["base" if y else "trained"]["text"]
            c = nonexact(missed, own, opposite)
            changed.append(c.startswith("present_"))
            row_counts[op] += 1
            detail[op][c] += 1
        x, y = all(before), all(after)
        if x == y:
            group_counts["both_correct" if x else "both_incorrect"] += 1
        else:
            op = "gain" if y else "loss"
            group_counts[op] += 1
            group_detail[op][
                "all_present" if all(changed) else "mixed" if any(changed) else "all_absent"
            ] += 1

    def census(c):
        return {k: c[k] for k in ("both_correct", "gain", "loss", "both_incorrect")}

    return dict(
        rows=sum(row_counts.values()),
        row_transitions=census(row_counts),
        missed_text_among_row_transitions=detail,
        rows_by_target_type=target_types,
        groups=sum(group_counts.values()),
        both_sides_correct_transitions=census(group_counts),
        missed_endpoints_among_group_transitions=group_detail,
    )


def replay(reports=PREVIOUS / "reports"):
    rows = {
        arm: wg.r.bound.rows(
            wg.r.bound.checked_file(reports / f"comparison_{arm}" / "LITERAL_PAIRS.jsonl", pin)
        )
        for arm, pin in wg.PINS.items()
    }
    world = wg.count(rows["A"], rows["B"])  # scope, aliases, shared base, official exactness
    result = {}
    for route in wg.ROUTES:
        result[route] = {}
        for arm in rows:
            groups = defaultdict(dict)
            for r in rows[arm]:
                c = r["context"]
                if (
                    r["panel"] == "worlds.jsonl"
                    and r["matched_key"][1] == route
                    and c["mode"] == "affected"
                ):
                    groups[c["group_id"]][c["side"]] = r
            stats = analyze(groups)
            for k, ref in (
                ("row_transitions", "affected_rows"),
                ("both_sides_correct_transitions", "affected_both"),
            ):
                t, old = stats[k], world["routes"][route][ref]
                wg.check(
                    (sum(t.values()), t["both_correct"] + t["loss"], t["both_correct"] + t["gain"])
                    == (old["of"], old["original"], old[arm]),
                    "Prior world aggregation disagrees",
                )
            result[route][arm] = stats
    return dict(
        scope="POSTHOC_AFFECTED_TWIN_OUTPUT_TEXT_ONLY",
        inputs_sha256=wg.PINS,
        limits=(
            "Presence is a bounded literal mention, not an endorsed answer. Absence does not "
            "identify a learned fact or a causal mechanism. Routes and arms reuse the same groups."
        ),
        comparison=(
            "Original vs each trained model. Gain inspects the original nonexact text; loss "
            "inspects the trained nonexact text. Group transition requires both endpoints exact "
            "in one body, not both in the other."
        ),
        lexical_rule=(
            "Casefolded standalone nonce name or standalone unsigned inventory integer (not a "
            "suffix, prefix, decimal, signed number, or thousands component). Abstention is "
            "normalized exact 'Not specified.'."
        ),
        routes=result,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, help="Create a new output; default stdout")
    args = p.parse_args()
    result = replay()
    if args.out:
        wg.r.stage.ex.write_new(args.out, result)
    else:
        print(json.dumps(result, indent=2, sort_keys=True))
