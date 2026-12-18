"""The passive account must not award a coupled or malformed answer."""

import json
from copy import deepcopy

import pytest
import v27_x2_witness as w


@pytest.fixture(scope="module")
def material():
    rows = list(map(json.loads, (w.bank.HERE / "X.jsonl").read_bytes().splitlines()))
    groups = [rows[i : i + 8] for i in range(0, len(rows), 8)]
    return groups, w.schedule()["ledger"]


def response(r, m, route, winner):
    palette = {k: (4.0 if k == winner else 0.0) for k in w.CODES}
    g, n = r["target"], r["neighbor"]
    roles = [g, n, w.bank.x1.parse(r)[2]]
    nll = w.lse(list(palette.values())) - palette[g] + 0.2
    return dict(
        key=r["key"],
        binding_route=route,
        role="binding",
        tokens=2,
        word_argmax=w.CODES[winner],
        eos_argmax=2,
        word_nll=nll,
        eos_nll=0.1,
        loss_sum=nll + 0.1,
        scaled_binding_ce=(nll + 0.1) / m["C"],
        scaled_loss=(nll + 0.1) / m["C"],
        ce_denominator=m["C"],
        preservation_denominator=m["P"],
        distillation_denominator=m["D"],
        word_cost=dict(
            ids=[w.CODES[k] for k in (g, g.title(), n, n.title())],
            palette=dict(logits=palette, address=roles, **w.split(palette, *roles, full_nll=nll)),
        ),
    )


def simulate(group, meta, route="inline"):
    return dict(
        step=meta["step"],
        route=route,
        binding=[response(r, meta, route, r["target"]) for r in group],
    )


def test_balance_and_observation(material):
    groups, ledger = material
    doc = w.census(groups, ledger)
    assert doc["patterns"] == {"0111": 32, "1000": 32}
    assert len(doc["ordered_edits"]) == 4 and set(doc["ordered_edits"].values()) == {16}
    assert set(doc["single_record_repeat"].values()) == {32}
    for route in ("inline", "workspace"):
        events = [simulate(g, m, route) for g, m in zip(groups, ledger, strict=True)]
        before = deepcopy(events)
        result = w.replay(groups, ledger, events, route)
        assert events == before and result["observed_rectangles"] == 64
        assert all(z["both_literal"] and z["both_first"] for z in result["windows"])
        assert all(
            x["selectivity"] > 0 and x["bystander_move"] == 0
            for z in result["windows"]
            for x in z["layouts"]
        )
        partial = w.replay(groups, ledger, events[:1], route)
        assert partial["status"] == "INCOMPLETE" and len(partial["missing_steps"]) == 31


def test_damage_or_title_is_not_literal(material):
    groups, ledger = material
    g, m = groups[0], ledger[0]
    rows = simulate(g, m)["binding"]
    rows[3] = response(g[3], m, "inline", g[2]["target"])
    row = w.window(g, m, rows, "inline")["layouts"][0]
    assert row["stable_to_edit"] and row["change_pair"] and not row["first_rectangle"]
    rows[3] = response(g[3], m, "inline", g[3]["target"].title())
    phase = w.window(g, m, rows, "inline")
    assert phase["both_first"] and not phase["both_literal"]
    rows[3] = response(g[3], m, "inline", g[3]["target"])
    rows[3]["eos_argmax"] = 5
    phase = w.window(g, m, rows, "inline")
    assert phase["both_first"] and not phase["both_literal"]


@pytest.mark.parametrize(
    "change", ["rows", "key", "role", "cost", "binding_route", "denom", "winner", "nan"]
)
def test_fail_closed(change, material):
    groups, ledger = material
    g, m = groups[0], ledger[0]
    rows = simulate(g, m)["binding"]
    r = rows[0]
    if change == "rows":
        rows.pop()
    if change == "key":
        rows[0], rows[1] = rows[1], rows[0]
    if change == "role":
        r["role"] = "ce"
    if change == "binding_route":
        r["binding_route"] = "workspace"
    if change == "denom":
        r["ce_denominator"] += 16
    if change == "winner":
        r["word_argmax"] = w.CODES[g[1]["target"]]
    if change == "cost":
        r["word_cost"]["palette"]["logits"][g[0]["target"]] += 1
    if change == "nan":
        r["eos_nll"] = float("nan")
    with pytest.raises(ValueError):
        w.window(g, m, rows, "inline")
