"""V26 Phase B: the frozen rule that names the more promising depth arm."""

import copy
import json
import math
import random
from pathlib import Path

import numpy as np
import pytest

from latent_workspace import depth_decision as dd

ROOT = Path(__file__).resolve().parents[1]
CRITERION = json.loads((ROOT / "configs/v26/PHASE_B_CRITERION_01.json").read_text())
N, SIZE = 800, 4  # synthetic items, items per cluster


def fast(**changes):
    out = copy.deepcopy(CRITERION)
    out["bootstrap"]["resamples"] = 400
    out["population"] = {t: dict(items=N, clusters=N // SIZE) for t in dd.TASKS}
    out["flags"]["power_max_half_width"] = 1.0  # synthetic panels; power is tested on its own
    for key, value in changes.items():
        out[key] = value
    return out


def levels(n, seed):
    """Evenly spaced per-item difficulties in a fixed shuffled order."""
    u = [(k + 0.5) / n for k in range(n)]
    np.random.default_rng(seed).shuffle(u)
    return u


def scored(u, p):
    """Paired items: an item scores 1 when its difficulty is below the rate."""
    return [1.0 if v < p else 0.0 for v in u]


BASE = dict(
    inline=0.85, closed=0.65, empty=0.6, r4=0.83, rb=0.70, w4=0.6, wb0=0.6,
    sa=0.84, sb=0.835, wa=0.6, wb=0.6, ea=0.6, eb=0.6,
)  # fmt: skip


def task_scores(n, seed, ids, *, inline, closed, empty, r4, rb, w4, wb0, sa, sb, wa, wb, ea, eb):
    right, wrong, blank = levels(n, seed), levels(n, seed + 1), levels(n, seed + 2)
    frozen = dict(
        ids=ids,
        inline=scored(right, inline),
        closed=scored(right, closed),
        latent_empty=scored(blank, empty),
    )
    frozen["right@4"], frozen["wrong@4"] = scored(right, r4), scored(wrong, w4)
    for c in (2, 6, 8, 12, 16):
        frozen[f"right@{c}"], frozen[f"wrong@{c}"] = scored(right, rb), scored(wrong, wb0)
    arms = dict(
        A=dict(ids=ids, right=scored(right, sa), wrong=scored(wrong, wa)),
        B=dict(ids=ids, right=scored(right, sb), wrong=scored(wrong, wb)),
    )
    arms["A"]["latent_empty"] = scored(blank, ea)
    arms["B"]["latent_empty"] = scored(blank, eb)
    return frozen, arms


def evidence(*, boolq=None, squad=None, panel=None, **arm_overrides):
    """Synthetic evidence; defaults give two admissible arms with B within a tie of A."""
    spec = dict(boolq={**BASE, **(boolq or {})}, squad={**BASE, **(squad or {})})
    out = dict(ids={}, clusters={}, frozen={}, arms={x: {} for x in dd.ARMS}, replication={})
    for k, task in enumerate(dd.TASKS):
        ids = [f"{task}:{i}" for i in range(N)]
        frozen, arms = task_scores(N, 100 * k, ids, **spec[task])
        out["ids"][task], out["clusters"][task] = ids, [f"g{i // SIZE}" for i in range(N)]
        metrics = [CRITERION["tasks"][task]["metric"]]
        if CRITERION["tasks"][task]["format_alternative"]:
            metrics.append(CRITERION["tasks"][task]["format_alternative"])
        out["frozen"][task] = {m: frozen for m in metrics}
        for x in dd.ARMS:
            out["arms"][x].setdefault("scores", {})[task] = {m: arms[x] for m in metrics}
        pids = [f"{task}:panel{i}" for i in range(N)]
        pspec = {**spec[task], **((panel or {}).get(task, {}))}
        _, parms = task_scores(N, 500 + 100 * k, pids, **pspec)
        out["replication"][task] = dict(
            ids=pids,
            clusters=[f"p{i // SIZE}" for i in range(N)],
            arms={x: {m: parms[x] for m in metrics} for x in dd.ARMS},
        )
    for x in dd.ARMS:
        out["arms"][x].update(
            complete=True,
            outputs=dict(
                boolq=dict(ids=out["ids"]["boolq"], values=[i % 2 for i in range(N)]),
                squad=dict(ids=out["ids"]["squad"], values=[f"answer {i}" for i in range(N)]),
            ),
            world_gradient_share=0.3,
            preservation=dict(
                mmlu570_net_loss=0,
                mmlu_pro280_direct_net_loss=0,
                free_generation_eos=24,
                base_free_generation_eos=24,
                p_bank_kl_per_position=0.01,
            ),
        )
        out["arms"][x].update(arm_overrides.get(x, {}))
    out["sentinel_match"] = True
    return out


def decide(e, b=8, **changes):
    return dd.phase_b_decision(e, fast(**changes), b)


def verdict(out):
    return out["winner"], out["code"]


# -- the frozen constants ---------------------------------------------------------


def test_criterion_is_the_frozen_one():
    c = CRITERION
    assert c["schema"] == dd.SCHEMA
    assert (c["current"], c["deeper_cuts"], c["shallower_cuts"]) == (4, [6, 8, 12, 16], [2])
    assert c["non_inferiority_margin"] == 0.10
    assert c["gain_path"] == dict(enabled=True, max_endpoint_loss=0.25, min_content_gain_lower=0.0)
    assert c["bootstrap"] == dict(
        resamples=10000,
        seed=20261202,
        alpha=0.05,
        clusters={"boolq": "passage group (sha256 of the passage)", "squad": "article title"},
    )
    assert c["degeneracy"] == dict(
        boolq_max_single_label_share=0.95,
        squad_max_empty_share=0.05,
        squad_max_modal_answer_share=0.05,
    )
    assert c["flags"]["power_max_half_width"] == 0.10 and c["preservation_veto"] is False
    assert c["tasks"] == dict(
        boolq=dict(metric="accuracy", format_alternative=None),
        squad=dict(metric="f1", format_alternative="contains"),
    )
    plan = json.loads((ROOT / "configs/v26/DEPTH_SWEEP_01.json").read_text())["branch_rule"]
    assert plan["current"] == c["current"] and plan["deeper"] == c["deeper_cuts"]
    assert [plan["fallback"]] == c["shallower_cuts"]
    manifest = json.loads((ROOT / "configs/v26/depth_sweep_20261201/MANIFEST.json").read_text())
    audit = manifest["audit"]
    assert c["population"]["boolq"] == dict(
        items=audit["boolq_items"], clusters=audit["boolq_groups"]
    )
    assert c["population"]["squad"] == dict(
        items=audit["squad_items"], clusters=audit["squad_groups"]
    )


# -- statistics -------------------------------------------------------------------


def test_scale_and_unscaled():
    assert dd.scale(0.85, 0.65, 0.6) == pytest.approx((0.2, False))
    assert dd.scale(0.85, 0.6, 0.7) == pytest.approx((0.15, False))
    assert dd.scale(0.6, 0.65, 0.6) == (1.0, True)
    assert dd.scale(0.6, 0.6, 0.6) == (1.0, True)


def test_bounds_are_fixed_order_statistics():
    samples = list(range(10000))
    assert dd.bounds(samples, 0.05) == (249, 9750)
    assert dd.bounds(list(reversed(samples)), 0.05) == (249, 9750)


def test_bootstrap_matches_a_plain_reference_and_shares_draws():
    rng = np.random.default_rng(3)
    groups = [f"c{rng.integers(0, 9)}" for _ in range(60)]
    x = rng.normal(size=60).tolist()
    y = [2 * v + 1 for v in x]
    out = dd.cluster_bootstrap(dict(x=x, y=y), groups, resamples=300, seed=11, alpha=0.1, chunk=7)
    labels = sorted(set(groups))
    draws = np.random.default_rng(11).integers(0, len(labels), size=(300, len(labels)))
    means = []
    for row in draws:
        chosen = [labels[k] for k in row]
        values = [v for c in chosen for g, v in zip(groups, x, strict=True) if g == c]
        means.append(sum(values) / len(values))
    low, high = dd.bounds(means, 0.1)
    assert out["x"]["low"] == pytest.approx(low, abs=1e-12)
    assert out["x"]["high"] == pytest.approx(high, abs=1e-12)
    assert out["x"]["mean"] == pytest.approx(sum(x) / len(x))
    assert out["y"]["low"] == pytest.approx(2 * out["x"]["low"] + 1)
    assert out["y"]["high"] == pytest.approx(2 * out["x"]["high"] + 1)


def test_bootstrap_ignores_item_order():
    rng = np.random.default_rng(4)
    groups = [f"c{rng.integers(0, 12)}" for _ in range(90)]
    x = rng.normal(size=90).tolist()
    order = list(range(90))
    random.Random(1).shuffle(order)
    a = dd.cluster_bootstrap(dict(v=x), groups, resamples=300, seed=2, alpha=0.05)
    b = dd.cluster_bootstrap(
        dict(v=[x[i] for i in order]), [groups[i] for i in order], resamples=300, seed=2, alpha=0.05
    )
    for key in ("mean", "low", "high"):
        assert a["v"][key] == pytest.approx(b["v"][key], abs=1e-12)


def test_bootstrap_is_deterministic_and_constant_series_has_no_width():
    groups = [f"g{i // 4}" for i in range(40)]
    a = dd.cluster_bootstrap(dict(v=[0.5] * 40), groups, resamples=200, seed=1, alpha=0.05)
    assert a["v"] == dict(mean=0.5, low=0.5, high=0.5)
    x = [float(i % 3) for i in range(40)]
    first = dd.cluster_bootstrap(dict(v=x), groups, resamples=200, seed=[5, 1], alpha=0.05)
    assert first == dd.cluster_bootstrap(dict(v=x), groups, resamples=200, seed=[5, 1], alpha=0.05)


@pytest.mark.parametrize(
    ("values", "groups"),
    [
        ([1.0, float("nan"), 0.0, 1.0], ["a", "a", "b", "b"]),
        ([1.0, None, 0.0, 1.0], ["a", "a", "b", "b"]),
        ([1.0, True, 0.0, 1.0], ["a", "a", "b", "b"]),
        ([1.0, 0.0, 1.0], ["a", "a", "b", "b"]),
        ([1.0, 0.0, 1.0, 0.0], ["a", "a", 1, 1]),
        ([1.0, 0.0], ["a", "a"]),
    ],
)
def test_bootstrap_refuses_bad_input(values, groups):
    with pytest.raises(ValueError):
        dd.cluster_bootstrap(dict(v=values), groups, resamples=100, seed=0, alpha=0.05)


# -- verdicts ---------------------------------------------------------------------


def test_non_inferior_deeper_b_wins_a_tie():
    out = decide(evidence())
    assert verdict(out) == ("B", "B_NON_INFERIOR")
    assert out["gates"] == dict(A=[], B=[]) and out["flags"] == {}
    assert (out["branch_a"], out["branch_b"]) == (4, 8)
    stats = out["statistics"]["boolq"]["stats"]
    assert stats["frozen_endpoint"]["mean"] == pytest.approx((0.70 - 0.83) / 0.2)


def test_content_alone_can_fail_non_inferiority():
    # Endpoints tie, but B's wrong-passage accuracy rose: less passage dependence.
    e = evidence(boolq=dict(wb=0.72, rb=0.835, wb0=0.6), squad=dict(rb=0.835))
    assert verdict(decide(e)) == ("A", "A")


def test_deeper_b_behind_without_gain_loses():
    e = evidence(boolq=dict(sb=0.74, rb=0.74), squad=dict(sb=0.74, rb=0.74))
    assert verdict(decide(e)) == ("A", "A")


def test_gain_path_names_b_when_it_learned_to_read():
    e = evidence(boolq=dict(sb=0.81, rb=0.66), squad=dict(sb=0.81, rb=0.66))
    out = decide(e)
    assert verdict(out) == ("B", "B_BY_GAIN")
    assert out["statistics"]["boolq"]["stats"]["content_gain"]["low"] > 0
    off = dict(enabled=False, max_endpoint_loss=0.25, min_content_gain_lower=0.0)
    assert decide(e, gain_path=off)["winner"] == "A"
    out = decide(dict(e, sentinel_match=False))
    assert out["winner"] == "A" and out["flags"]["SENTINEL_MISMATCH"] is True


def test_gain_path_refuses_gains_from_priors():
    # B's right and wrong rise together: its passage dependence did not grow.
    e = evidence(
        boolq=dict(sb=0.81, rb=0.66, wb=0.75, wb0=0.60),
        squad=dict(sb=0.81, rb=0.66, wb=0.75, wb0=0.60),
    )
    out = decide(e)
    assert out["gates"]["B"] == []
    assert verdict(out) == ("A", "A")


def test_gain_path_bounded_by_endpoint_loss():
    e = evidence(boolq=dict(sb=0.75, rb=0.55), squad=dict(sb=0.75, rb=0.55))
    assert verdict(decide(e)) == ("A", "A")


def test_cut_2_needs_superior_detail_also_on_the_panel_and_loses_a_tie():
    assert verdict(decide(evidence(), b=2)) == ("A", "A")
    better = dict(sa=0.80, sb=0.86, rb=0.86)
    out = decide(evidence(squad=better, panel=dict(squad=better)), b=2)
    assert verdict(out) == ("B", "B_MORE_DETAIL")
    # Superior on Phase A's items only: the panel does not confirm it.
    tie = dict(sa=0.84, sb=0.835, rb=0.86)
    assert verdict(decide(evidence(squad=better, panel=dict(squad=tie)), b=2)) == ("A", "A")
    # BoolQ endpoint loss beyond the margin.
    e = evidence(squad=better, boolq=dict(sb=0.78), panel=dict(squad=better))
    assert verdict(decide(e, b=2)) == ("A", "A")


def test_content_gate_makes_an_arm_inadmissible():
    out = decide(evidence(boolq=dict(wb=0.83)))
    assert verdict(out) == ("A", "ONLY_ADMISSIBLE")
    assert any(r.startswith("G1 boolq") for r in out["gates"]["B"])


def test_degenerate_outputs_are_inadmissible():
    outputs = dict(
        boolq=dict(ids=[f"boolq:{i}" for i in range(N)], values=[1] * N),
        squad=dict(ids=[f"squad:{i}" for i in range(N)], values=["x"] * N),
    )
    out = decide(evidence(B=dict(outputs=outputs)))
    assert out["winner"] == "A"
    reasons = " ".join(out["gates"]["B"])
    assert "single label" in reasons and "modal answer" in reasons
    empty = dict(
        boolq=dict(ids=[f"boolq:{i}" for i in range(N)], values=[0, 1] * (N // 2)),
        squad=dict(ids=[f"squad:{i}" for i in range(N)], values=[""] * N),
    )
    out = decide(evidence(A=dict(outputs=empty)))
    assert verdict(out) == ("B", "ONLY_ADMISSIBLE")
    assert any("empty share" in r for r in out["gates"]["A"])


@pytest.mark.parametrize(
    "bad", [[True, False] * (N // 2), [0.0, 1.0] * (N // 2), [0, 2] * (N // 2)]
)
def test_boolq_outputs_must_be_integer_labels(bad):
    e = evidence()
    e["arms"]["B"]["outputs"]["boolq"]["values"] = bad
    with pytest.raises(ValueError, match="0/1"):
        decide(e)


def test_incomplete_arms_need_no_readout():
    e = evidence()
    e["arms"]["B"] = dict(complete=False)
    out = decide(e)
    assert verdict(out) == ("A", "B_NOT_TRAINABLE")
    assert out["gates"]["B"] == ["G0 incomplete"] and out["replication"] is None
    assert set(out["flags"]) <= {"UNDERPOWERED"}
    e["arms"]["A"] = dict(complete=False)
    assert verdict(decide(e)) == (None, "NEITHER")
    e = evidence()
    e["arms"]["A"] = dict(complete=False)
    assert verdict(decide(e)) == ("B", "ONLY_ADMISSIBLE")


@pytest.mark.parametrize("value", ["false", 1, None, {"ce": 20860}])
def test_booleans_are_strict(value):
    e = evidence()
    e["arms"]["B"]["complete"] = value
    with pytest.raises(ValueError, match="bool"):
        decide(e)
    e = evidence()
    e["sentinel_match"] = value
    with pytest.raises(ValueError, match="bool"):
        decide(e)


# -- flags ------------------------------------------------------------------------


def test_flags_never_flip_the_verdict():
    e = evidence(
        A=dict(world_gradient_share=0.1),
        B=dict(
            world_gradient_share=0.5,
            preservation=dict(
                mmlu570_net_loss=9,
                mmlu_pro280_direct_net_loss=0,
                free_generation_eos=20,
                base_free_generation_eos=24,
                p_bank_kl_per_position=0.2,
            ),
        ),
        boolq=dict(eb=0.8),
    )
    out = decide(e)
    assert verdict(out) == ("B", "B_NON_INFERIOR")
    assert set(out["flags"]) == {"WORLD_DOMINANCE", "PRESERVATION_REGRESSION", "ANCHOR_DRIFT"}
    assert out["flags"]["PRESERVATION_REGRESSION"]["B"] == [
        "MMLU-570 net loss",
        "free-generation EOS completion",
        "final P-bank KL",
    ]
    assert list(out["flags"]["ANCHOR_DRIFT"]) == ["B:boolq"]


def test_mmlu_pro_regression_alone_is_flagged():
    numbers = dict(
        mmlu570_net_loss=0,
        mmlu_pro280_direct_net_loss=9,
        free_generation_eos=24,
        base_free_generation_eos=24,
        p_bank_kl_per_position=0.0,
    )
    out = decide(evidence(A=dict(preservation=numbers)))
    assert out["flags"]["PRESERVATION_REGRESSION"] == {"A": ["MMLU-Pro-280 direct net loss"]}


@pytest.mark.parametrize("bad", [float("nan"), "0.3", -0.1, 1.5, True])
def test_flag_inputs_are_validated(bad):
    with pytest.raises(ValueError):
        decide(evidence(B=dict(world_gradient_share=bad)))


def test_preservation_veto_only_when_frozen_so():
    numbers = dict(
        mmlu570_net_loss=9,
        mmlu_pro280_direct_net_loss=0,
        free_generation_eos=24,
        base_free_generation_eos=24,
        p_bank_kl_per_position=0.0,
    )
    out = decide(evidence(B=dict(preservation=numbers)), preservation_veto=True)
    assert verdict(out) == (None, "PRESERVATION_VETO")


def test_replication_flags_contradiction_not_lack_of_power():
    assert "NOT_REPLICATED" not in decide(evidence())["flags"]
    # B non-inferior on Phase A's items; the panel shows B clearly inferior.
    out = decide(evidence(panel=dict(boolq=dict(sb=0.70))))
    assert verdict(out) == ("B", "B_NON_INFERIOR")
    assert out["flags"]["NOT_REPLICATED"]["code"] == "B_NON_INFERIOR"
    # Main A; the panel passes non-inferiority outright.
    behind = dict(sb=0.74, rb=0.74)
    tie = dict(sb=0.835)
    out = decide(evidence(boolq=behind, squad=behind, panel=dict(boolq=tie, squad=tie)))
    assert verdict(out) == ("A", "A") and out["flags"]["NOT_REPLICATED"]["code"] == "A"


def test_replication_under_the_gain_path_checks_its_endpoint_tolerance():
    gain = dict(sb=0.81, rb=0.66)
    # The panel agrees with B (a tie): no flag.
    out = decide(evidence(boolq=gain, squad=gain, panel=dict(boolq=dict(sb=0.835))))
    assert verdict(out) == ("B", "B_BY_GAIN") and "NOT_REPLICATED" not in out["flags"]
    # The panel puts B far behind, past the gain path's endpoint tolerance.
    out = decide(evidence(boolq=gain, squad=gain, panel=dict(boolq=dict(sb=0.60))))
    assert verdict(out) == ("B", "B_BY_GAIN")
    assert out["flags"]["NOT_REPLICATED"]["code"] == "B_BY_GAIN"


def test_cut_2_needs_boolq_content_too():
    better = dict(sa=0.80, sb=0.86, rb=0.86)
    e = evidence(squad=better, boolq=dict(wb=0.72), panel=dict(squad=better))
    out = decide(e, b=2)
    assert out["gates"]["B"] == []
    assert verdict(out) == ("A", "A")
    # Passing on Phase A's items, but the panel's BoolQ content collapses.
    e = evidence(squad=better, panel=dict(squad=better, boolq=dict(wb=0.75)))
    out = decide(e, b=2)
    assert verdict(out) == ("B", "B_MORE_DETAIL")
    assert out["flags"]["NOT_REPLICATED"]["code"] == "B_MORE_DETAIL"


def test_panel_blocks_are_bound_by_id():
    e = evidence()
    block = e["replication"]["squad"]["arms"]["B"]["f1"]
    reversed_ids = list(reversed(e["replication"]["squad"]["ids"]))
    e["replication"]["squad"]["arms"]["B"]["f1"] = dict(block, ids=reversed_ids)
    with pytest.raises(ValueError, match="item ids"):
        decide(e)


def test_replication_panel_must_be_fresh():
    e = evidence()
    e["replication"]["boolq"]["ids"] = e["ids"]["boolq"]
    with pytest.raises(ValueError, match="fresh"):
        decide(e)


def test_format_sensitive_compares_winner_and_code():
    e = evidence()
    alt = task_scores(N, 700, e["ids"]["squad"], **{**BASE, "sb": 0.70})
    e["frozen"]["squad"]["contains"] = alt[0]
    for x in dd.ARMS:
        e["arms"][x]["scores"]["squad"]["contains"] = alt[1][x]
    out = decide(e)
    assert out["winner"] == "B"
    assert out["flags"]["FORMAT_SENSITIVE"] == dict(winner="A", code="A")
    assert out["format_alternative"]["code"] == "A"


def test_restating_phase_a_is_flagged():
    same = dict(r4=0.84, rb=0.835, wb0=0.6)
    flags = decide(evidence(boolq=same, squad=same))["flags"]
    assert flags["PHASE_B_RESTATES_PHASE_A"] == ["A", "B"]


def test_unscaled_tasks_are_flagged_for_both_metrics():
    flags = decide(evidence(squad=dict(inline=0.6, closed=0.65)))["flags"]
    assert flags["UNSCALED"] == ["squad", "squad:contains"]


def test_underpowered_is_computed_from_phase_a():
    out = decide(evidence())
    assert set(out["power"]["half_widths"]) == {"boolq", "squad"}
    flags = copy.deepcopy(fast()["flags"])
    flags["power_max_half_width"] = 1e-6
    out = decide(evidence(), flags=flags)
    assert out["flags"]["UNDERPOWERED"] == out["power"]["half_widths"]
    assert out["winner"] == "B"


def test_power_precheck_from_phase_a_alone():
    e = evidence()
    frozen = {t: e["frozen"][t][CRITERION["tasks"][t]["metric"]] for t in dd.TASKS}
    out = dd.power(frozen, e["clusters"], 8, fast())
    assert all(w > 0 and math.isfinite(w) for t in out["half_widths"].values() for w in t.values())


# -- fail closed ------------------------------------------------------------------


@pytest.mark.parametrize("b", [4, 0, 1, 3, 32, 8.0, "8"])
def test_branch_b_must_be_planned(b):
    with pytest.raises(ValueError, match="planned cut"):
        dd.phase_b_decision(evidence(), fast(), b)


def test_items_are_bound_by_id():
    e = evidence()
    block = e["arms"]["B"]["scores"]["boolq"]["accuracy"]
    e["arms"]["B"]["scores"]["boolq"]["accuracy"] = dict(
        block, ids=list(reversed(e["ids"]["boolq"]))
    )
    with pytest.raises(ValueError, match="item ids"):
        decide(e)


def test_population_is_pinned():
    with pytest.raises(ValueError, match="unique items"):
        dd.phase_b_decision(evidence(), CRITERION, 8)
    criterion = fast()
    criterion["population"]["squad"]["clusters"] = 48
    with pytest.raises(ValueError, match="48 clusters"):
        dd.phase_b_decision(evidence(), criterion, 8)


def test_misaligned_lengths_are_refused():
    e = evidence()
    block = e["arms"]["B"]["scores"]["boolq"]["accuracy"]
    e["arms"]["B"]["scores"]["boolq"]["accuracy"] = dict(block, right=block["right"][:-1])
    with pytest.raises(ValueError, match="800 items"):
        decide(e)
