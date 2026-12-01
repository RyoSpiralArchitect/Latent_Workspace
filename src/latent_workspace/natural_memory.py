"""Natural-text latent memory: scoring and the depth-branch rule (V26).

These are the pure parts of reading a natural passage held as native latent
memory at a cut: SQuAD v1.1 answer scoring, readability relative to a zero point
and the passage inline, wrong-passage partners, a paired interval, and the
frozen rule that picks the second full-FT branch from a frozen-host depth sweep.
They load no model and hold no state; the sealed runner supplies the logits and
generations.
"""

from __future__ import annotations

import math
import re
import string
from collections import Counter

ARTICLES = re.compile(r"\b(a|an|the)\b")
PUNCTUATION = set(string.punctuation)


def _golds(golds):
    if not isinstance(golds, (list, tuple)) or not golds:
        raise ValueError("SQuAD scoring needs a nonempty list of gold answers")
    if not all(isinstance(g, str) and g.strip() for g in golds):
        raise ValueError("Every SQuAD gold answer must be a nonempty string")
    return golds


def squad_normalize(text):
    """The official SQuAD v1.1 normalization: case, punctuation, articles, spaces."""
    text = "".join(ch for ch in text.lower() if ch not in PUNCTUATION)
    return " ".join(ARTICLES.sub(" ", text).split())


def squad_f1(prediction, golds):
    """Token F1, the maximum over the gold answers (official v1.1 semantics)."""
    best = 0.0
    predicted = squad_normalize(prediction).split()
    for gold in _golds(golds):
        expected = squad_normalize(gold).split()
        same = sum((Counter(predicted) & Counter(expected)).values())
        if same:
            precision, recall = same / len(predicted), same / len(expected)
            best = max(best, 2 * precision * recall / (precision + recall))
    return best


def squad_exact(prediction, golds):
    return float(any(squad_normalize(prediction) == squad_normalize(g) for g in _golds(golds)))


def squad_contains(prediction, golds):
    """Format-insensitive: some normalized gold occurs as whole words in the answer."""
    padded = f" {squad_normalize(prediction)} "
    return float(any(f" {squad_normalize(g)} " in padded for g in _golds(golds)))


def answer_text(decoded):
    """The first non-empty line of a generation, stripped; nothing else is removed."""
    for line in decoded.splitlines():
        if line.strip():
            return line.strip()
    return ""


def readability(latent, zero, inline):
    """Share of the passage's benefit that latent memory recovers.

    ``zero`` is the score with no readable passage (closed book, or the latent
    prompt without memory); ``inline`` is full credit. ``None`` when inline does
    not beat the zero point: there is then no benefit to recover.
    """
    gain = inline - zero
    return None if gain <= 0 else (latent - zero) / gain


def conservative(*values):
    """The smallest of several readabilities; ``None`` if any is undefined."""
    return None if any(v is None for v in values) else min(values)


def paired_interval(differences, z=1.96):
    """Mean and normal-approximation interval of paired per-item differences."""
    n = len(differences)
    if n < 2:
        raise ValueError("A paired interval needs at least two items")
    mean = sum(differences) / n
    sd = math.sqrt(sum((d - mean) ** 2 for d in differences) / (n - 1))
    half = z * sd / math.sqrt(n)
    return dict(n=n, mean=mean, low=mean - half, high=mean + half)


def wrong_partners(groups):
    """For each item, a deterministic partner from a different group.

    Groups are passages (BoolQ asks several questions per passage) or articles
    (SQuAD), so a wrong passage never shares its source with the right one.
    The search starts half the list away and walks forward.
    """
    n = len(groups)
    partners = []
    for i in range(n):
        for k in range(n // 2, n // 2 + n):
            j = (i + k) % n
            if j != i and groups[j] != groups[i]:
                partners.append(j)
                break
        else:
            raise ValueError("No item from a different group")
    return partners


def _at(per_cut, cut):
    """Per-cut entries survive JSON with string keys; accept either form."""
    return per_cut[str(cut)] if str(cut) in per_cut else per_cut[cut]


def choose_branch(per_cut, rule, fallback_detail):
    """The frozen V26 rule: the deepest eligible cut beyond the current one.

    ``per_cut`` maps a cut to ``dict(boolq=R, squad=R)``, each already the
    conservative readability over the rule's zero points. A deeper cut is
    eligible when both clear their thresholds. Without one, the shallower
    fallback is branch B only if it keeps more detail than the current cut:
    ``fallback_detail`` is the paired interval of per-item SQuAD F1, fallback
    minus current, whose mean must reach ``fallback_min_gain`` with its lower
    bound above zero. Otherwise there is no branch B (``None``).
    """
    deeper = list(rule["deeper"])
    if any(c <= rule["current"] for c in deeper) or rule["fallback"] == rule["current"]:
        raise ValueError("Branch candidates must differ from the current cut")
    eligible = []
    for cut in deeper:
        scores = _at(per_cut, cut)
        if None in (scores["boolq"], scores["squad"]):
            continue
        if scores["boolq"] >= rule["boolq_min"] and scores["squad"] >= rule["squad_min"]:
            eligible.append(cut)
    if eligible:
        branch, reason = max(eligible), "deepest eligible deeper cut"
    elif fallback_detail["mean"] >= rule["fallback_min_gain"] and fallback_detail["low"] > 0:
        branch, reason = rule["fallback"], "no deeper cut eligible; fallback keeps more detail"
    else:
        branch, reason = None, "no deeper cut eligible and no detail gain at the fallback"
    return dict(
        branch_a=rule["current"],
        branch_b=branch,
        eligible=eligible,
        fallback_detail=fallback_detail,
        reason=reason,
    )
