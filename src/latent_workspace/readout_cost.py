"""Factor the exact first-token loss for one token per variant without a full logit dump."""

from __future__ import annotations

import math


def softplus(x):
    return max(x, 0.0) + math.log1p(math.exp(-abs(x)))


def factor(lower_margin, correct_title_margin, neighbor_title_margin, *, full_nll=None):
    """Nats; unspecified external mass is unknown, not zero.

    g,G = correct and n,N = within-record neighbor, lower then initial cap.
    The three conditional costs sum to -log P(g) only when the whole-vocab
    cost is supplied. This describes logits, not parameter-gradient energy.
    """
    if not all(
        math.isfinite(x) for x in (lower_margin, correct_title_margin, neighbor_title_margin)
    ):
        raise ValueError("Nonfinite logit contrasts")
    case = softplus(correct_title_margin)
    group_margin = lower_margin + case - softplus(neighbor_title_margin)
    choice = softplus(-group_margin)
    outside = None
    if full_nll is not None:
        if not math.isfinite(full_nll):
            raise ValueError("Nonfinite first-token NLL")
        outside = full_nll - case - choice
        if outside < -1e-5:
            raise ValueError("Whole-vocabulary loss below the four-token conditional cost")
    return dict(case=case, choice=choice, pair_margin=group_margin, outside=outside)


def observe(logits, alternatives):
    """Read only the four registered IDs, from the pre-word prediction."""
    if (
        len(alternatives) != 4
        or len(set(alternatives)) != 4
        or any(type(i) is not int or i < 0 or i >= logits.shape[-1] for i in alternatives)
    ):
        raise ValueError("Expected four distinct in-vocabulary IDs")
    if logits.ndim != 3 or logits.shape[0] != 1 or logits.shape[1] < 3:
        raise ValueError("Expected one unpadded word and EOS row")
    g, G, n, N = logits.detach()[0, -3, list(alternatives)].float().cpu().tolist()
    return (g - n, G - g, N - n)
