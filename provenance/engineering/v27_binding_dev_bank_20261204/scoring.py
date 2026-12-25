"""Offline free-response arithmetic for ONE frozen body/read-route census.

Input text is the uncleaned decode of generated IDs excluding terminal EOS,
not a stripped chat string. The pinned code tokens decode to the bare word.
Keep raw receipts (IDs, cap, stop, text, identity) upstream. This module
does not validate generation receipts, authenticate the bank, or run inference.
"""

import re
from collections import Counter
from collections.abc import Mapping
from itertools import product

ROLES = ("changed", "stable")
BITS = (0, 1)
LAYOUTS = tuple(product(BITS, repeat=2))
CELLS = set(product(BITS, ROLES, BITS, BITS))
FIELDS = ("family", "group_id", "side", "question_role", "subject_order", "value_order")
STATUSES = ("missing", "invalid", "cap", "unparsed_eos", "wrong_word_eos", "exact_eos")
WORD = re.compile(r"[a-z]+")


def key(row):
    """The join identity; inputs from different bodies/routes never share a map."""
    return tuple(row[f] for f in FIELDS)


def _valid_key(k):
    return (
        isinstance(k, tuple)
        and len(k) == 6
        and all(isinstance(s, str) and bool(s) for s in k[:2])
        and k[3] in ROLES
        and all(type(i) is int and i in BITS for i in (k[2], k[4], k[5]))
    )


def index_predictions(receipts):
    """Build one map from flat raw receipts; never overwrite a duplicate identity."""
    out = {}
    for receipt in receipts:
        k = key(receipt)
        if not _valid_key(k) or k in out:
            raise ValueError(f"invalid or duplicate prediction key: {k!r}")
        out[k] = receipt
    return out


def _bank(rows):
    groups = {}
    for row in rows:
        k = key(row)
        if not _valid_key(k) or not isinstance(row["gold"], str) or not WORD.fullmatch(row["gold"]):
            raise ValueError(f"invalid cell key/gold: {k!r}")
        cells = groups.setdefault(k[:2], {})
        if k[2:] in cells:
            raise ValueError(f"duplicate bank cell: {k!r}")
        cells[k[2:]] = row["gold"]
    if not groups:
        raise ValueError("empty bank")
    for unit, cells in groups.items():
        if set(cells) != CELLS:
            raise ValueError(f"incomplete 16-cell group: {unit}")
        for s, r, i, j in cells:
            if cells[s, r, i, j] != cells[s, r, 0, 0]:
                raise ValueError(f"gold depends on layout: {unit}")
        a, b = (cells[s, "changed", 0, 0] for s in BITS)
        c = cells[0, "stable", 0, 0]
        if cells[1, "stable", 0, 0] != c or len({a, b, c}) != 3:
            raise ValueError(f"requires a->b and c->c with distinct a,b,c: {unit}")
    return groups


def _classify(pred, gold):
    if pred is None:
        return "missing"
    if not isinstance(pred, Mapping) or not isinstance(pred.get("text"), str):
        return "invalid"
    if pred.get("stop") == "cap":
        return "cap"
    if pred.get("stop") != "eos":
        return "invalid"
    if pred["text"] == gold:
        return "exact_eos"
    return "wrong_word_eos" if WORD.fullmatch(pred["text"]) else "unparsed_eos"


def _layout(s, v):
    return f"s{s}_v{v}"


def _paired(c, t):
    return {"changed_both": c, "stable_both": t, "joint": c and t}


def _summarize(details):
    by_layout = {}
    for i, j in LAYOUTS:
        layout = _layout(i, j)
        by_layout[layout] = {
            name: sum(d["layouts"][layout][name] for d in details)
            for name in ("changed_both", "stable_both", "joint")
        } | {"groups": len(details)}
    statuses = Counter({s: 0 for s in STATUSES})
    for d in details:
        statuses.update(d["status_counts"])
    return {
        "rows": 16 * len(details),
        "groups": len(details),
        "changed_rows": 8 * len(details),
        "stable_rows": 8 * len(details),
        **{k: sum(d[k] for d in details) for k in ("changed_exact", "stable_exact", "captures")},
        "status_counts": dict(statuses),
        "layouts": by_layout,
        "all_layouts": {
            name: sum(d["all_layouts"][name] for d in details)
            for name in ("changed_both", "stable_both", "joint")
        }
        | {"groups": len(details)},
    }


def score(rows, predictions):
    """Absent key/None = missing. Unexpected key = unusable join, never ignored.

    All other non-EOS, malformed and cap outcomes stay in denominators as failures.
    A capture is an EOS-terminated stable reply equal to the current changed gold.
    Run on the entire sealed bank; a complete smaller bank is not identifiable
    here. Raw prediction loaders must reject duplicate keys before making a map.
    """
    groups = _bank(rows)
    if not isinstance(predictions, Mapping):
        raise ValueError("predictions must be a mapping")
    for k in predictions:
        if not _valid_key(k) or k[:2] not in groups or k[2:] not in groups[k[:2]]:
            raise ValueError(f"unexpected prediction key: {k!r}")
    details = []
    for unit, cells in sorted(groups.items()):
        statuses = {}
        captures = 0
        for cell, gold in cells.items():
            side, role, i, j = cell
            pred = predictions.get(unit + cell)
            status = statuses[cell] = _classify(pred, gold)
            if role == "stable" and status == "wrong_word_eos":
                captures += pred["text"] == cells[side, "changed", i, j]
        layouts = {}
        for i, j in LAYOUTS:
            c, t = (all(statuses[s, r, i, j] == "exact_eos" for s in BITS) for r in ROLES)
            layouts[_layout(i, j)] = _paired(c, t)
        details.append(
            {
                "family": unit[0],
                "group_id": unit[1],
                "status_counts": dict(Counter(statuses.values())),
                **{
                    f"{r}_exact": sum(s == "exact_eos" for k, s in statuses.items() if k[1] == r)
                    for r in ROLES
                },
                "captures": captures,
                "layouts": layouts,
                "all_layouts": _paired(
                    *(all(m[n] for m in layouts.values()) for n in ("changed_both", "stable_both"))
                ),
            }
        )
    return {
        "total": _summarize(details),
        "families": {
            f: _summarize([d for d in details if d["family"] == f])
            for f in sorted({unit[0] for unit in groups})
        },
        "group_details": details,
    }


def synthetic_predictions(rows, strategy):
    """Answer-key arithmetic controls, NOT model replies or estimates of solvability."""
    if strategy not in ("oracle", "current_changed", "side0"):
        raise ValueError("unknown control strategy")
    groups = _bank(rows)
    return {
        unit + (s, r, i, j): {
            "text": cells[
                0 if strategy == "side0" else s,
                "changed" if strategy == "current_changed" else r,
                i,
                j,
            ],
            "stop": "eos",
        }
        for unit, cells in groups.items()
        for s, r, i, j in cells
    }


def compare(rows, left_predictions, right_predictions, *, read_route):
    """Paired all-layout group transitions on one caller-verified common route.

    Direction is left -> right. Missing/invalid receipts on either arm make
    the GROUP unobserved for all transitions (not a gain from a missing item).
    A recorded cap is an observed unsuccessful completion, not a missing call.
    No model identifiers, receipt provenance or route parity are inferred here.
    """
    if read_route not in {"inline", "workspace"}:
        raise ValueError("declare the common read route")
    rows = list(rows)
    pairs = list(
        zip(
            score(rows, left_predictions)["group_details"],
            score(rows, right_predictions)["group_details"],
            strict=True,
        )
    )

    def tally(pairs):
        counts = {
            metric: {c: 0 for c in ("kept", "gained", "lost", "neither", "unobserved")}
            for metric in ("changed_both", "stable_both", "joint")
        }
        for left, right in pairs:
            if (left["family"], left["group_id"]) != (right["family"], right["group_id"]):
                raise ValueError("misaligned groups")
            unavailable = any(
                d["status_counts"].get(s, 0) for d in (left, right) for s in ("missing", "invalid")
            )
            for metric, m in counts.items():
                a, b = left["all_layouts"][metric], right["all_layouts"][metric]
                label = ("neither", "gained", "lost", "kept")[2 * a + b]
                m["unobserved" if unavailable else label] += 1
        return {"groups": len(pairs), "all_layouts": counts}

    return {
        "read_route": read_route,
        "total": tally(pairs),
        "families": {
            f: tally([p for p in pairs if p[0]["family"] == f])
            for f in sorted({a["family"] for a, _ in pairs})
        },
    }
