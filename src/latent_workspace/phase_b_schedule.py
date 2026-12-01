"""V26 Phase B windows: V22's frozen windows, unchanged, plus distillation rows.

Each frozen window keeps its rows and order; ``per_window`` BoolQ and as many
SQuAD distillation (D) rows follow it, alternating BoolQ then SQuAD, taken in
rank order and used once. ``v22_data`` is untouched: its digest is part of the
V22 data seal and its scheduler knows four roles only.
"""

from __future__ import annotations

from .execution import require


def _keys(values, name):
    require(
        isinstance(values, (list, tuple)) and all(isinstance(k, str) and k for k in values),
        f"{name}: nonempty string keys",
    )
    require(len(set(values)) == len(values), f"{name}: unique keys")
    return list(values)


def extend_windows(windows, boolq, squad, *, per_window):
    """Append ``per_window`` BoolQ and SQuAD D rows after each frozen window.

    ``windows`` is a list of key lists; ``boolq`` and ``squad`` are ranked D row
    keys. Returns new window lists; the inputs are not modified. Refuses too few
    D rows, D keys that collide with frozen keys or each other, and empty
    windows.
    """
    require(type(per_window) is int and per_window > 0, "Positive D rows per window")
    frozen = [_keys(w, "frozen window") for w in windows]
    require(frozen and all(frozen), "Nonempty frozen windows")
    boolq, squad = _keys(boolq, "BoolQ D rows"), _keys(squad, "SQuAD D rows")
    need = len(frozen) * per_window
    require(len(boolq) >= need and len(squad) >= need, f"At least {need} D rows per dataset")
    used = {k for w in frozen for k in w}
    distill = boolq[:need] + squad[:need]
    require(len(set(distill)) == len(distill), "BoolQ and SQuAD D keys are distinct")
    require(not used & set(distill), "D keys never collide with frozen keys")
    out = []
    for w, keys in enumerate(frozen):
        b = boolq[w * per_window : (w + 1) * per_window]
        s = squad[w * per_window : (w + 1) * per_window]
        out.append(keys + [k for pair in zip(b, s, strict=True) for k in pair])
    return out


def exposure(windows, tokens, distill):
    """Supervised exposure of a schedule: CE tokens, D positions and row counts.

    ``tokens`` maps every key to its supervised token count; ``distill`` is the
    set of D keys (KL-only rows, excluded from the CE denominator).
    """
    distill = set(distill)
    keys = [k for w in windows for k in w]
    require(all(k in tokens for k in keys), "Token count for every key")
    return dict(
        ce_tokens=sum(tokens[k] for k in keys if k not in distill),
        d_positions=sum(tokens[k] for k in keys if k in distill),
        ce_rows=sum(k not in distill for k in keys),
        d_rows=sum(k in distill for k in keys),
        windows=len(windows),
    )
