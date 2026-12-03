"""The frozen V26 Phase B rule: which full-FT depth arm is more promising.

Arm A reads latent memory at cut 4, arm B at Phase A's branch-B cut ``b``; both
are trained identically. This module turns per-item scores into a verdict and
holds no model or state. It is committed before Phase A's records are read, so
none of its constants can be fitted to them.

Every statistic is a mean of per-item differences over Phase A's validation
suite, divided by a fixed scale ``G`` from the frozen host (inline minus the
better of closed book and the latent prompt without memory), so a trained arm's
own anchors never move the yardstick. Uncertainty is a cluster bootstrap that
resamples passage groups (BoolQ) or articles (SQuAD), with one set of draws for
every quantity of a task. Bounds are fixed order statistics of the resamples.

Evidence layout (per-item blocks carry ``ids`` equal to ``evidence["ids"]``)::

    ids[task], clusters[task]                      Phase A's items and clusters
    frozen[task][metric]: inline, closed, latent_empty, right@c, wrong@c (c = 4, b)
    arms[X]: complete (bool); when complete also
        scores[task][metric]: right, wrong, latent_empty   at the arm's own cut
        outputs[task]: ids, values      BoolQ predicted 0/1, SQuAD answer strings
        world_gradient_share, preservation
    replication[task]: ids, clusters, arms[X][metric]: ids, right, wrong
    sentinel_match (bool)

Per-item scores are int or float (BoolQ accuracy as ``float(correct)``); bool,
NaN and numpy scalars are refused. Panel items need their own id namespace
(for example ``boolq-train:<index>``), disjoint from Phase A's.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

TASKS = ("boolq", "squad")
ARMS = ("A", "B")
SCHEMA = "ltws-v26-phase-b-criterion-01"
PRESERVATION_KEYS = (
    "mmlu570_net_loss",
    "mmlu_pro280_direct_net_loss",
    "free_generation_eos",
    "base_free_generation_eos",
    "p_bank_kl_per_position",
)


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _number(value, name):
    _require(type(value) in (int, float) and math.isfinite(value), f"{name}: finite number")
    return float(value)


def _series(values, n, name):
    _require(isinstance(values, (list, tuple)) and len(values) == n, f"{name}: {n} items")
    return [_number(v, name) for v in values]


def _flag(value, name):
    _require(type(value) is bool, f"{name} must be a bool")
    return value


def _mean(values):
    return sum(values) / len(values)


def _block(block, ids, name):
    _require(isinstance(block, dict) and block.get("ids") == ids, f"{name}: item ids in order")
    return block


def scale(inline, closed, latent_empty):
    """``G = inline − max(closed, latent_empty)`` from frozen-host task means.

    Returns ``(G, unscaled)``. When the passage inline does not beat both zero
    points there is no benefit to measure against; ``G`` is then 1 (raw units)
    and the task is flagged UNSCALED.
    """
    gain = inline - max(closed, latent_empty)
    return (gain, False) if gain > 0 else (1.0, True)


def bounds(samples, alpha):
    """Fixed order statistics: ``floor(α/2·(R−1))`` and ``ceil((1−α/2)·(R−1))``."""
    ordered = sorted(samples)
    last = len(ordered) - 1
    return ordered[math.floor(alpha / 2 * last)], ordered[math.ceil((1 - alpha / 2) * last)]


def cluster_bootstrap(series, clusters, *, resamples, seed, alpha, chunk=500):
    """Mean and bounds of each series under one shared cluster resampling.

    ``series`` maps a name to per-item values aligned with ``clusters`` (a string
    label per item). Clusters are numbered in sorted label order, so the result
    does not depend on item order. Each resample draws as many clusters as there
    are, with replacement, from ``numpy.random.default_rng(seed)``; a series'
    mean is the item mean over the drawn clusters. Every series sees the same
    draws.
    """
    n = len(clusters)
    _require(n >= 2 and resamples >= 100, "Bootstrap needs items and resamples")
    _require(all(type(c) is str for c in clusters), "Cluster labels are strings")
    labels = {c: k for k, c in enumerate(sorted(set(clusters)))}
    _require(len(labels) >= 2, "Bootstrap needs at least two clusters")
    index = np.array([labels[c] for c in clusters])
    counts = np.bincount(index, minlength=len(labels)).astype(np.float64)
    names = list(series)
    sums = np.stack(
        [
            np.bincount(index, weights=np.array(_series(series[k], n, k)), minlength=len(labels))
            for k in names
        ]
    )
    rng = np.random.default_rng(seed)
    draws = []
    for start in range(0, resamples, chunk):
        size = min(chunk, resamples - start)
        picks = rng.integers(0, len(labels), size=(size, len(labels)))
        weights = np.stack([np.bincount(row, minlength=len(labels)) for row in picks])
        weights = weights.astype(np.float64)
        draws.append((weights @ sums.T) / (weights @ counts)[:, None])
    draws = np.concatenate(draws)
    out = {}
    for j, name in enumerate(names):
        low, high = bounds(draws[:, j].tolist(), alpha)
        out[name] = dict(mean=float(sums[j].sum() / counts.sum()), low=low, high=high)
    return out


def _boot(series, clusters, criterion, seed, g):
    boot = criterion["bootstrap"]
    out = cluster_bootstrap(
        series, clusters, resamples=boot["resamples"], seed=seed, alpha=boot["alpha"]
    )
    return {name: {k: v / g for k, v in stat.items()} for name, stat in out.items()}


def task_statistics(frozen, arms, clusters, b, criterion, seed):
    """Scaled statistics of one task and metric for the arms given.

    ``frozen`` holds Phase A's per-item records; ``arms[X]`` the arm's ``right``
    and ``wrong`` at its own cut (A at the current cut, B at ``b``). Per arm:
    content ``right − wrong``, gain ``right − right₀`` against the frozen host
    at the same cut, and content gain (content minus the frozen host's content
    at the same cut). With both arms: endpoint, content, gain and content gain,
    each B minus A, and the frozen host's own endpoint and content gaps.
    """
    n = len(clusters)
    f = {k: _series(frozen[k], n, f"frozen {k}") for k in ("inline", "closed", "latent_empty")}
    cut = {"A": criterion["current"], "B": b}
    r0 = {x: _series(frozen[f"right@{cut[x]}"], n, f"frozen right@{cut[x]}") for x in ARMS}
    w0 = {x: _series(frozen[f"wrong@{cut[x]}"], n, f"frozen wrong@{cut[x]}") for x in ARMS}
    g, unscaled = scale(*(_mean(f[k]) for k in ("inline", "closed", "latent_empty")))
    s = {x: _series(arms[x]["right"], n, f"{x} right") for x in arms}
    w = {x: _series(arms[x]["wrong"], n, f"{x} wrong") for x in arms}
    items = range(n)
    series = {}
    for x in arms:
        series[f"content_{x}"] = [s[x][i] - w[x][i] for i in items]
        series[f"gain_{x}"] = [s[x][i] - r0[x][i] for i in items]
        series[f"content_gain_{x}"] = [(s[x][i] - w[x][i]) - (r0[x][i] - w0[x][i]) for i in items]
    if len(arms) == 2:
        series.update(
            endpoint=[s["B"][i] - s["A"][i] for i in items],
            content=[series["content_B"][i] - series["content_A"][i] for i in items],
            gain=[series["gain_B"][i] - series["gain_A"][i] for i in items],
            content_gain=[series["content_gain_B"][i] - series["content_gain_A"][i] for i in items],
            frozen_endpoint=[r0["B"][i] - r0["A"][i] for i in items],
            frozen_content=[(r0["B"][i] - w0["B"][i]) - (r0["A"][i] - w0["A"][i]) for i in items],
        )
    stats = _boot(series, clusters, criterion, seed, g) if series else {}
    return dict(G=g, unscaled=unscaled, n=n, stats=stats)


def degenerate(task, values, limits):
    """Reasons a right@own output distribution is degenerate (empty when fine)."""
    n = len(values)
    _require(n > 0, "Degeneracy needs outputs")
    reasons = []
    if task == "boolq":
        _require(all(type(p) is int and p in (0, 1) for p in values), "BoolQ predictions 0/1")
        share = max(Counter(values).values()) / n
        if share > limits["boolq_max_single_label_share"]:
            reasons.append(f"boolq single label share {share:.4f}")
    else:
        from latent_workspace.natural_memory import squad_normalize

        _require(all(type(a) is str for a in values), "SQuAD answers are strings")
        answers = [squad_normalize(a) for a in values]
        empty = sum(not a for a in answers) / n
        if empty > limits["squad_max_empty_share"]:
            reasons.append(f"squad empty share {empty:.4f}")
        filled = Counter(a for a in answers if a)
        modal = max(filled.values()) / n if filled else 0.0
        if modal > limits["squad_max_modal_answer_share"]:
            reasons.append(f"squad modal answer share {modal:.4f}")
    return reasons


def _content_gates(arm, per_task, evidence, criterion):
    """G1 (content lower bound above zero) and G2 (non-degenerate) for a complete arm."""
    reasons = []
    for task in TASKS:
        if per_task[task]["stats"][f"content_{arm}"]["low"] <= 0:
            reasons.append(f"G1 {task} content lower bound not above zero")
        outputs = _block(evidence["arms"][arm]["outputs"][task], evidence["ids"][task], "outputs")
        limits = criterion["degeneracy"]
        reasons += [f"G2 {r}" for r in degenerate(task, outputs["values"], limits)]
    return reasons


def _non_inferior(stats, delta):
    return all(
        stats[t]["endpoint"]["low"] > -delta and stats[t]["content"]["low"] > -delta for t in TASKS
    )


def _shallow_superior(stats, delta):
    """Cut 2's step: superior SQuAD detail and non-inferior BoolQ (endpoint and content)."""
    squad, boolq = stats["squad"], stats["boolq"]
    return (
        squad["endpoint"]["low"] > 0
        and squad["content"]["low"] > 0
        and boolq["endpoint"]["low"] > -delta
        and boolq["content"]["low"] > -delta
    )


def _panel_detail(panel):
    """Cut 2's out-of-sample condition: superior SQuAD detail on the replication panel."""
    squad = panel["squad"]
    return squad["endpoint"]["low"] > 0 and squad["content"]["low"] > 0


def compare(stats, panel, b, criterion, gain_allowed):
    """Steps 3–5 of the rule for two admissible arms: ``(winner, code)``.

    ``stats`` and ``panel`` map a task to its scaled statistics on Phase A's
    items and on the replication panel. A deeper ``b`` wins when non-inferior
    (so it wins a tie) or, failing that, by the gain path when enabled: B gained
    more than A against the frozen host, its passage dependence grew more than
    A's, and it ends within ``max_endpoint_loss``. Cut 2 wins only when superior
    on detail, both on Phase A's items (which selected it) and on the panel, so
    it loses a tie.
    """
    delta = criterion["non_inferiority_margin"]
    if b in criterion["shallower_cuts"]:
        if _shallow_superior(stats, delta) and _panel_detail(panel):
            return "B", "B_MORE_DETAIL"
        return "A", "A"
    if _non_inferior(stats, delta):
        return "B", "B_NON_INFERIOR"
    gain = criterion["gain_path"]
    if gain_allowed and gain["enabled"]:
        if all(
            stats[t]["gain"]["low"] > 0
            and stats[t]["content_gain"]["low"] > gain["min_content_gain_lower"]
            and stats[t]["endpoint"]["low"] > -gain["max_endpoint_loss"]
            for t in TASKS
        ):
            return "B", "B_BY_GAIN"
    return "A", "A"


def replication(evidence, metrics, g, criterion):
    """Endpoint and content on the train-split replication panel, scaled by ``g``.

    ``metrics[task]`` names the metric; ``g[task]`` is the main run's scale. The
    panel's items must be unique and disjoint from Phase A's.
    """
    seed = criterion["bootstrap"]["seed"]
    out = {}
    for k, task in enumerate(TASKS):
        p = evidence["replication"][task]
        ids, n = p["ids"], len(p["clusters"])
        _require(type(ids) is list and len(ids) == n == len(set(ids)), f"{task} panel: unique ids")
        _require(not set(ids) & set(evidence["ids"][task]), f"{task} panel: fresh items")
        arms = {
            x: _block(p["arms"][x][metrics[task]], ids, f"panel {x} {task} {metrics[task]}")
            for x in ARMS
        }
        s = {x: _series(arms[x]["right"], n, f"panel {x} right") for x in ARMS}
        w = {x: _series(arms[x]["wrong"], n, f"panel {x} wrong") for x in ARMS}
        series = dict(
            endpoint=[s["B"][i] - s["A"][i] for i in range(n)],
            content=[(s["B"][i] - w["B"][i]) - (s["A"][i] - w["A"][i]) for i in range(n)],
        )
        out[task] = _boot(series, p["clusters"], criterion, [seed, 2 + k], g[task])
    return out


def not_replicated(code, panel, b, criterion):
    """The replication flag: the panel contradicts the verdict.

    The panel is smaller than Phase A's suite, so failing to re-prove a result
    is not a contradiction. It has no frozen-host records, so it cannot test a
    gain. Per verdict code:

    - B_NON_INFERIOR: some task's panel endpoint or content upper bound is below
      ``−margin``.
    - B_BY_GAIN: some task's panel endpoint upper bound is below
      ``−max_endpoint_loss``, the only gain-path condition the panel can test.
    - B_MORE_DETAIL: the panel's BoolQ endpoint or content upper bound is below
      ``−margin`` (its SQuAD detail is already part of the verdict).
    - A: the panel passes the step B needed outright (non-inferiority, or cut
      2's full test).

    Returns ``None`` or the flag's payload.
    """
    delta = criterion["non_inferiority_margin"]
    loss = criterion["gain_path"]["max_endpoint_loss"]
    if code == "B_NON_INFERIOR":
        check = "panel endpoint or content upper bound below -margin"
        hit = any(
            panel[t]["endpoint"]["high"] < -delta or panel[t]["content"]["high"] < -delta
            for t in TASKS
        )
    elif code == "B_BY_GAIN":
        check = "panel endpoint upper bound below -max_endpoint_loss"
        hit = any(panel[t]["endpoint"]["high"] < -loss for t in TASKS)
    elif code == "B_MORE_DETAIL":
        check = "panel BoolQ endpoint or content upper bound below -margin"
        boolq = panel["boolq"]
        hit = boolq["endpoint"]["high"] < -delta or boolq["content"]["high"] < -delta
    elif code == "A":
        check = "panel passes the step B needed"
        step = _shallow_superior if b in criterion["shallower_cuts"] else _non_inferior
        hit = step(panel, delta)
    else:
        return None
    return dict(code=code, check=check, panel=panel) if hit else None


def preservation_regression(numbers, limits):
    """Reasons one arm's preservation readout crosses the frozen limits."""
    v = {k: _number(numbers[k], f"preservation {k}") for k in PRESERVATION_KEYS}
    reasons = []
    if v["mmlu570_net_loss"] > limits["mmlu570_max_net_loss"]:
        reasons.append("MMLU-570 net loss")
    if v["mmlu_pro280_direct_net_loss"] > limits["mmlu_pro280_direct_max_net_loss"]:
        reasons.append("MMLU-Pro-280 direct net loss")
    if (
        v["free_generation_eos"]
        < v["base_free_generation_eos"] - limits["free_generation_eos_drop"]
    ):
        reasons.append("free-generation EOS completion")
    if v["p_bank_kl_per_position"] > limits["p_bank_kl_max"]:
        reasons.append("final P-bank KL")
    return reasons


def power(frozen, clusters, b, criterion):
    """Pre-check from Phase A alone: half-widths of the frozen-host analogues.

    The analogue of the endpoint is ``right@b − right@4`` and of the content
    contrast ``(right@b − wrong@b) − (right@4 − wrong@4)``, both over ``G``.
    ``frozen[task]`` holds the primary-metric per-item records. UNDERPOWERED
    when any half-width exceeds the frozen maximum.
    """
    seed, current = criterion["bootstrap"]["seed"], criterion["current"]
    widths = {}
    for k, task in enumerate(TASKS):
        f, c = frozen[task], clusters[task]
        n = len(c)
        r4 = _series(f[f"right@{current}"], n, "right@current")
        w4 = _series(f[f"wrong@{current}"], n, "wrong@current")
        rb, wb = _series(f[f"right@{b}"], n, "right@b"), _series(f[f"wrong@{b}"], n, "wrong@b")
        means = [_mean(_series(f[k2], n, k2)) for k2 in ("inline", "closed", "latent_empty")]
        g, _ = scale(*means)
        series = dict(
            endpoint=[rb[i] - r4[i] for i in range(n)],
            content=[(rb[i] - wb[i]) - (r4[i] - w4[i]) for i in range(n)],
        )
        boot = _boot(series, c, criterion, [seed, 4 + k], g)
        widths[task] = {key: (v["high"] - v["low"]) / 2 for key, v in boot.items()}
    worst = max(w for t in widths.values() for w in t.values())
    return dict(half_widths=widths, underpowered=worst > criterion["flags"]["power_max_half_width"])


def _population(evidence, criterion):
    for task in TASKS:
        expected = criterion["population"][task]
        ids, clusters = evidence["ids"][task], evidence["clusters"][task]
        _require(
            type(ids) is list and len(ids) == expected["items"] == len(set(ids)),
            f"{task}: Phase A's {expected['items']} unique items",
        )
        _require(
            type(clusters) is list and len(clusters) == len(ids), f"{task}: one cluster per item"
        )
        _require(
            len(set(clusters)) == expected["clusters"], f"{task}: {expected['clusters']} clusters"
        )


def _views(evidence, criterion, metric_key, present):
    """Per task: metric name, frozen block and the present arms' score blocks."""
    out = {}
    for task in TASKS:
        spec = criterion["tasks"][task]
        metric = spec[metric_key] or spec["metric"]
        ids = evidence["ids"][task]
        frozen = _block(evidence["frozen"][task][metric], ids, f"frozen {task} {metric}")
        arms = {
            x: _block(evidence["arms"][x]["scores"][task][metric], ids, f"{x} {task} {metric}")
            for x in present
        }
        out[task] = (metric, frozen, arms)
    return out


def _evaluate(evidence, criterion, b, metric_key, present, sentinel):
    seed = criterion["bootstrap"]["seed"]
    views = _views(evidence, criterion, metric_key, present)
    per_task = {
        task: task_statistics(frozen, arms, evidence["clusters"][task], b, criterion, [seed, k])
        for k, (task, (_, frozen, arms)) in enumerate(views.items())
    }
    gates = {x: (["G0 incomplete"] if x not in present else []) for x in ARMS}
    for x in present:
        gates[x] += _content_gates(x, per_task, evidence, criterion)
    ok = [x for x in ARMS if not gates[x]]
    panel = None
    if not ok:
        winner, code = None, "NEITHER"
    elif ok == ["A"]:
        winner, code = "A", ("B_NOT_TRAINABLE" if "B" not in present else "ONLY_ADMISSIBLE")
    elif ok == ["B"]:
        winner, code = "B", "ONLY_ADMISSIBLE"
    else:
        metrics = {task: views[task][0] for task in TASKS}
        panel = replication(evidence, metrics, {t: per_task[t]["G"] for t in TASKS}, criterion)
        stats = {t: per_task[t]["stats"] for t in TASKS}
        winner, code = compare(stats, panel, b, criterion, gain_allowed=sentinel)
    return dict(winner=winner, code=code, gates=gates, per_task=per_task, panel=panel)


def phase_b_decision(evidence, criterion, b):
    """Apply the frozen rule. ``b`` is Phase A's sealed branch-B cut.

    G0 (the arm completed training and readout) is decided first, from the
    arm's ``complete`` alone; an incomplete arm needs no other field. Content
    (G1) and degeneracy (G2) gates follow for complete arms; comparisons and the
    replication panel only when both arms are admissible. Flags never change
    the verdict, except the preservation veto when the criterion freezes one.
    """
    _require(criterion["schema"] == SCHEMA, "Criterion schema")
    current = criterion["current"]
    planned = criterion["deeper_cuts"] + criterion["shallower_cuts"]
    _require(
        type(b) is int and b != current and b in planned,
        "Branch B must be a planned cut other than the current one",
    )
    sentinel = _flag(evidence["sentinel_match"], "sentinel_match")
    _population(evidence, criterion)
    present = [x for x in ARMS if _flag(evidence["arms"][x]["complete"], f"{x} complete")]
    main = _evaluate(evidence, criterion, b, "metric", present, sentinel)
    alternative = _evaluate(evidence, criterion, b, "format_alternative", present, sentinel)
    per_task = main["per_task"]

    flags = {}
    unscaled = [t for t in TASKS if per_task[t]["unscaled"]]
    unscaled += [
        f"{t}:{criterion['tasks'][t]['format_alternative']}"
        for t in TASKS
        if criterion["tasks"][t]["format_alternative"] and alternative["per_task"][t]["unscaled"]
    ]
    if unscaled:
        flags["UNSCALED"] = unscaled
    if main["panel"] is not None:
        contradiction = not_replicated(main["code"], main["panel"], b, criterion)
        if contradiction:
            flags["NOT_REPLICATED"] = contradiction
    if (alternative["winner"], alternative["code"]) != (main["winner"], main["code"]):
        flags["FORMAT_SENSITIVE"] = dict(winner=alternative["winner"], code=alternative["code"])
    if present == list(ARMS):
        shares = {}
        for x in ARMS:
            share = _number(evidence["arms"][x]["world_gradient_share"], f"{x} world share")
            _require(0 <= share <= 1, f"{x} world share in [0, 1]")
            shares[x] = share
        if shares["B"] > criterion["flags"]["world_dominance_ratio"] * shares["A"]:
            flags["WORLD_DOMINANCE"] = shares
    drift = {}
    for task, (_, frozen, arms) in _views(evidence, criterion, "metric", present).items():
        n = len(evidence["clusters"][task])
        base = _mean(_series(frozen["latent_empty"], n, "frozen latent_empty"))
        for x in present:
            rise = _mean(_series(arms[x]["latent_empty"], n, f"{x} latent_empty")) - base
            if rise > criterion["flags"]["anchor_drift"] * per_task[task]["G"]:
                drift[f"{x}:{task}"] = rise
    if drift:
        flags["ANCHOR_DRIFT"] = drift
    if present and all(
        per_task[t]["stats"][f"gain_{x}"]["low"] <= 0 for t in TASKS for x in present
    ):
        flags["PHASE_B_RESTATES_PHASE_A"] = list(present)
    regressed = {}
    for x in present:
        reasons = preservation_regression(
            evidence["arms"][x]["preservation"], criterion["flags"]["preservation"]
        )
        if reasons:
            regressed[x] = reasons
    if regressed:
        flags["PRESERVATION_REGRESSION"] = regressed
    if not sentinel:
        flags["SENTINEL_MISMATCH"] = True
    frozen = {task: view[1] for task, view in _views(evidence, criterion, "metric", []).items()}
    checked = power(frozen, evidence["clusters"], b, criterion)
    if checked["underpowered"]:
        flags["UNDERPOWERED"] = checked["half_widths"]

    veto = criterion["preservation_veto"] and main["winner"] in regressed
    return dict(
        branch_a=current,
        branch_b=b,
        winner=None if veto else main["winner"],
        code="PRESERVATION_VETO" if veto else main["code"],
        gates=main["gates"],
        statistics=per_task,
        replication=main["panel"],
        format_alternative=dict(
            winner=alternative["winner"],
            code=alternative["code"],
            statistics=alternative["per_task"],
        ),
        power=checked,
        flags=flags,
        scope=criterion["scope"],
    )
