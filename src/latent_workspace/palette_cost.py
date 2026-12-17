"""Audit a complete four-word palette, not a four-token argmax surrogate."""

from __future__ import annotations

import math


def lse(xs):
    m = max(xs)
    return m + math.log(sum(math.exp(x - m) for x in xs))


def split(scores, target, adjacent, alternate, *, full_nll=None):
    """Lower/title-case pairs and two possibly overlapping wrong roles.

    Values describe token preference, never prove which field a model read.
    An alternate token can coincide with the target on the card panel.
    """
    words = {s for s in scores if isinstance(s, str) and s.islower()}
    if (
        len(words) != 4
        or set(scores) != words | {s.title() for s in words}
        or len(scores) != 8
        or target == adjacent
        or not {target, adjacent, alternate} <= words
        or not all(type(x) in (float, int) and math.isfinite(x) for x in scores.values())
    ):
        raise ValueError("Complete palette and addresses required")
    pairs = {w: lse([scores[w], scores[w.title()]]) for w in sorted(words)}
    total = lse(list(pairs.values()))
    pair = lse([pairs[target], pairs[adjacent]])
    case = pairs[target] - scores[target]
    choice = pair - pairs[target]
    remainder = total - pair
    if not math.isclose(
        case + choice + remainder,
        lse([scores[k] for k in sorted(scores)]) - scores[target],
        abs_tol=1e-9,
    ):
        raise ValueError("Palette factorization")
    outside = None
    if full_nll is not None:
        outside = full_nll - (total - scores[target])
        if not math.isfinite(outside) or outside < -1e-5:
            raise ValueError("Invalid whole-vocabulary cost")

    def name(w):
        if w == target:
            return "target"
        if w == adjacent == alternate:
            return "shared_wrong"
        if w == adjacent:
            return "adjacent_only"
        if w == alternate:
            return "alternate_only"
        return "other"

    return dict(
        case=case,
        choice=choice,
        rest_of_palette=remainder,
        outside_palette=outside,
        alternate_is_adjacent=alternate == adjacent,
        alternate_is_target=alternate == target,
        palette_mass={w: math.exp(pairs[w] - total) for w in pairs},
        roles={w: name(w) for w in pairs},
        adjacent_gap=pairs[target] - pairs[adjacent],
        alternate_gap=None if alternate == target else pairs[target] - pairs[alternate],
    )
