"""Per-item evidence for the frozen V26 Phase B rule, built from depth-sweep cells.

Phase A (and Phase B's readout, which reuses its cells) writes one JSON record
per cell: ``id``, ``route`` (closed, inline, latent_empty, right, wrong),
``cut`` (``None`` for the three anchors) and the cell's scores (BoolQ
``correct``/``predicted``; SQuAD ``f1``/``exact``/``contains``/``answer``).
These functions turn such records into the aligned, id-bound blocks that
``depth_decision`` consumes. They read no files and hold no state; every cell
must appear exactly once, and scores become Python floats (BoolQ accuracy is
``float(correct)``).
"""

from __future__ import annotations

from .execution import require

ANCHORS = ("closed", "inline", "latent_empty")
METRIC_FIELDS = {"accuracy": "correct", "f1": "f1", "exact": "exact", "contains": "contains"}


def index(records):
    """Map ``(id, route, cut)`` to its record; refuse duplicates."""
    out = {}
    for r in records:
        key = (r["id"], r["route"], r["cut"])
        require(key not in out, f"Duplicate cell {key}")
        out[key] = r
    return out


def _value(record, metric):
    field = METRIC_FIELDS[metric]
    value = record[field]
    if metric == "accuracy":
        require(type(value) is bool, "BoolQ correct is a bool")
    else:
        require(type(value) in (int, float), f"{field} is a number")
    return float(value)


def _column(cells, ids, route, cut, metric):
    missing = [i for i in ids if (i, route, cut) not in cells]
    require(not missing, f"Missing {route}@{cut} cells: {len(missing)}")
    return [_value(cells[i, route, cut], metric) for i in ids]


def frozen_block(records, ids, metric, cuts):
    """Phase A's frozen-host block for one metric: anchors and right/wrong at ``cuts``."""
    cells = index(records)
    block = dict(ids=list(ids))
    for route in ANCHORS:
        block[route] = _column(cells, ids, route, None, metric)
    for cut in cuts:
        block[f"right@{cut}"] = _column(cells, ids, "right", cut, metric)
        block[f"wrong@{cut}"] = _column(cells, ids, "wrong", cut, metric)
    return block


def arm_block(records, ids, metric, cut):
    """A trained arm's block at its own cut: right, wrong and latent_empty."""
    cells = index(records)
    return dict(
        ids=list(ids),
        right=_column(cells, ids, "right", cut, metric),
        wrong=_column(cells, ids, "wrong", cut, metric),
        latent_empty=_column(cells, ids, "latent_empty", None, metric),
    )


def outputs(records, ids, dataset, cut):
    """Right@own outputs for the degeneracy gate: BoolQ predictions or SQuAD answers."""
    cells = index(records)
    missing = [i for i in ids if (i, "right", cut) not in cells]
    require(not missing, f"Missing right@{cut} outputs: {len(missing)}")
    field = "predicted" if dataset == "boolq" else "answer"
    return dict(ids=list(ids), values=[cells[i, "right", cut][field] for i in ids])


def clusters(items):
    """Cluster label per item, in item order: Phase A's passage group or article title."""
    labels = [item["group"] for item in items]
    require(all(type(g) is str and g for g in labels), "Every item has a cluster label")
    return labels


def phase_a_power(records, items, b, criterion):
    """The power pre-check from Phase A's records alone (``depth_decision.power``).

    ``records[task]`` are Phase A's cells for the task (all roles), ``items[task]``
    its input items in order. Uses each task's primary metric.
    """
    from .depth_decision import TASKS, power

    frozen, groups = {}, {}
    for task in TASKS:
        ids = [item["id"] for item in items[task]]
        metric = criterion["tasks"][task]["metric"]
        frozen[task] = frozen_block(records[task], ids, metric, (criterion["current"], b))
        groups[task] = clusters(items[task])
    return power(frozen, groups, b, criterion)
