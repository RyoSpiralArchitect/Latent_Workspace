"""Pure Booth-01 measurement functions. Not evidence of natural generation or admission."""

import sys
from collections import Counter
from itertools import product
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_booth_panel as panel  # noqa: E402
from prepare_v27_selectivity_inputs import need  # noqa: E402


def score(tok, labels, idx, *, key, token_ids, first_logits, supplied):
    """Grade one unrestricted suffix. The future runner must attest its acquisition."""
    row, qid, route = idx
    kind, person, pos = qid
    label = labels[idx]
    need(key == label["key"] and supplied == (), "wrong view or supplied start")
    ids = tuple(token_ids)
    need(
        1 <= len(ids) <= panel.CAP
        and all(type(i) is int and 0 <= i < 32768 for i in ids)
        and 2 not in ids[:-1]
        and (ids[-1] == 2 or len(ids) == panel.CAP),
        "invalid suffix",
    )
    z = np.asarray(first_logits)
    need(z.shape == (32768,) and z.dtype.kind == "f" and np.isfinite(z).all(), "full vocabulary")
    z = z.astype(np.float64)
    need(ids[0] == int(z.argmax()), "not the native greedy winner")
    eos = ids[-1] == 2
    text = tok.decode(list(ids[:-1] if eos else ids), skip_special_tokens=False)
    rivals = {"target": qid}
    if kind == "link":
        rivals["opposite"] = (kind, 1 - person, None)
    else:
        rivals.update(
            sibling=(kind, person, 1 - pos),
            other_same=(kind, 1 - person, pos),
            other_crossed=(kind, 1 - person, 1 - pos),
        )
    forms = {role: labels[row, q, route]["answer_ids"] for role, q in rivals.items()}
    all_ids = [i for pair in forms.values() for i in pair]
    need(len(set(all_ids)) == 2 * len(forms), "ambiguous origins")
    origin = next((r for r, pair in forms.items() if ids[0] in pair), "outside")
    target = forms["target"]
    logmass = {r: float(np.logaddexp(*z[pair])) for r, pair in forms.items()}
    outside = z.copy()
    outside[all_ids] = -np.inf
    peer = "opposite" if kind == "link" else "sibling"
    pair = target + forms[peer]
    return dict(
        key=key,
        text=text,
        stop="eos" if eos else "cap",
        ties=int((z == z.max()).sum()),
        origin=origin,
        first=origin == "target",
        exact_first=ids[0] == target[0],
        bare=eos and text in (label["answer"], tok.decode(target[1:], skip_special_tokens=False)),
        exact=eos and text == label["answer"],
        immediate_eos=len(ids) == 2 and eos,
        canonical=ids == (target[0], 2),
        margin=logmass["target"] - logmass[peer],
        requested_case_gap=float(z[target[0]] - z[target[1]]),
        best_vs_outside=float(z[target].max() - outside.max()),
        pair_mass=float(np.exp(np.logaddexp.reduce(z[pair]) - np.logaddexp.reduce(z))),
    )


def observations(labels, rows, route, endpoint):
    need(route in panel.ROUTES, "unknown route")
    need(endpoint in ("first", "bare", "exact", "canonical"), "endpoint")
    allowed = {v["key"] for (_, _, r), v in labels.items() if r == route}
    observed = {}
    for x in rows:
        key = x["key"]
        need(key in allowed and key not in observed, "duplicate or outside route")
        need(type(x.get("invalid", False)) is bool, "invalid marker must be Boolean")
        if x.get("invalid", False):
            observed[key] = "invalid"
        else:
            need(type(x[endpoint]) is bool, "binary endpoint")
            observed[key] = "right" if x[endpoint] else "wrong"

    return observed


def combine(states):
    if "missing" in states or "invalid" in states:
        return "unavailable"
    return "right" if all(x == "right" for x in states) else "wrong"


def control_stratum(labels, by_route):
    """Freeze once on original data. Later strata describe transitions only."""
    need(set(by_route) == set(panel.ROUTES), "both reads")
    observed = {r: observations(labels, by_route[r], r, "bare") for r in panel.ROUTES}
    groups = {}
    for (k, q, r), lab in labels.items():
        if q[0] in ("link", "direct"):
            before = min(k, panel.flip(k, "edit"))
            groups.setdefault(before, []).append(observed[r].get(lab["key"], "missing"))
    need(len(groups) == 256 and all(len(g) == 24 for g in groups.values()), "control census")
    return {k: combine(g) for k, g in groups.items()}


def edit_table(labels, rows, *, route, kind, endpoint):
    """One predeclared row per edit. Keep missing, invalid and wrong separate."""
    need(kind in ("direct", "composed"), "condition")
    observed = observations(labels, rows, route, endpoint)

    answer = {}
    for before, _, _ in panel.displays():
        if before[panel.AXES.index("edit")]:
            continue
        target, protected = [], []
        for subject, pos in product(range(2), repeat=2):
            q = (kind, subject, pos)
            group = target if panel.role(before, q) == "edited" else protected
            for key in (before, panel.flip(before, "edit")):
                opaque = labels[key, q, route]["key"]
                group.append(observed.get(opaque, "missing"))
        need(len(target) == 2 and len(protected) == 6, "edit rectangle")
        answer[before] = dict(
            condition=(route, kind, endpoint),
            target=combine(target),
            protected=combine(protected),
            joint=combine(target + protected),
            cells=Counter(target + protected),
        )
    need(len(answer) == 256, "intended edits")
    return answer


def assignment_pairs(table):
    """One fixed 16-response unit per assignment pair, not 256 new trials."""
    expected = {k for k, _, _ in panel.displays() if not k[panel.AXES.index("edit")]}
    need(set(table) == expected, "full edit denominator")
    need(len({r["condition"] for r in table.values()}) == 1, "one condition")
    pairs = {}
    for k in sorted(expected):
        other = panel.flip(k, "link")
        if k > other:
            continue
        states = table[k]["joint"], table[other]["joint"]
        pairs[k] = (
            "unavailable"
            if "unavailable" in states
            else "right"
            if states == ("right", "right")
            else "wrong"
        )
    need(len(pairs) == 128, "assignment denominator")
    return pairs


def transitions(reference, candidate):
    """Keep losses, joint failures and unobserved pairs in the denominator."""
    expected = {k for k, _, _ in panel.displays() if not k[panel.AXES.index("edit")]}
    need(set(reference) == set(candidate) == expected, "full paired denominator")
    conditions = {r["condition"] for table in (reference, candidate) for r in table.values()}
    need(len(conditions) == 1, "compare the same metric on the same route")
    counts = {
        axis: Counter((reference[k][axis], candidate[k][axis]) for k in expected)
        for axis in ("target", "protected", "joint")
    }
    a, b = assignment_pairs(reference), assignment_pairs(candidate)
    counts["both_assignments"] = Counter((a[k], b[k]) for k in a)
    for name, change in (("repairs", ("wrong", "right")), ("losses", ("right", "wrong"))):
        protection, paired = Counter(), Counter()
        for k in expected:
            if (reference[k]["target"], candidate[k]["target"]) != change:
                continue
            controls = reference[k]["protected"], candidate[k]["protected"]
            protection[controls] += 1
            if controls == ("right", "right"):
                other = panel.flip(k, "link")
                paired[reference[other]["joint"], candidate[other]["joint"]] += 1
        counts[f"target_{name}_by_protection"] = protection
        counts[f"protected_{name}_by_swapped_joint"] = paired
    return counts


def same_row(text, question):
    """Deliberately ignore every booth letter. A falsification control, not a model."""
    links = text.splitlines()[:2]
    names = [line.split()[1] for line in links]
    row = names.index(question.removesuffix("?").split()[-1])
    order = panel.ORD.index(question.split()[3])
    return text.splitlines()[2 + row].split(": ")[1].removesuffix(".").split(", ")[order]


def position_control(labels, route):
    """Measure apparent repairs from restoring two word types per group, not reading links."""
    complete, impaired = [], []
    for k, text, _ in panel.displays():
        masked = panel.GROUPS[k[0]][2][:2]
        for j, slot in product(range(2), repeat=2):
            y = labels[k, ("composed", j, slot), route]
            guess = same_row(text, y["question"])
            hit = guess == y["answer"]
            complete.append(dict(key=y["key"], bare=hit))
            impaired.append(dict(key=y["key"], bare=hit and guess.lower() not in masked))
    a, b = [
        edit_table(labels, rows, route=route, kind="composed", endpoint="bare")
        for rows in (impaired, complete)
    ]
    flow = transitions(a, b)
    return dict(
        joint=sum(v["joint"] == "right" for v in b.values()),
        protected_repairs=flow["target_repairs_by_protection"]["right", "right"],
        both_assignments=Counter(assignment_pairs(b).values())["right"],
        repaired_but_swap_wrong=flow["protected_repairs_by_swapped_joint"]["wrong", "wrong"],
    )
