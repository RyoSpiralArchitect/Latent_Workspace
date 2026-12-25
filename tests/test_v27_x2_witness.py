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


def response(r, m, route, winner, *, extra_nll=0.2):
    palette = {k: (4.0 if k == winner else 0.0) for k in w.CODES}
    g, n = r["target"], r["neighbor"]
    roles = [g, n, w.bank.x1.parse(r)[2]]
    nll = w.lse(list(palette.values())) - palette[g] + extra_nll
    gaps = palette[g] - palette[n], palette[g.title()] - palette[g], palette[n.title()] - palette[n]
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
            lower_margin=gaps[0],
            title_shift=gaps[1],
            neighbor_title_shift=gaps[2],
            **w.factor(*gaps, full_nll=nll),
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


def test_impossible_winning_probability_despite_coherent_costs(material):
    groups, ledger = material
    g, m = groups[0], ledger[0]
    rows = simulate(g, m)["binding"]
    rows[0] = response(g[0], m, "inline", g[0]["target"], extra_nll=20.2)
    with pytest.raises(ValueError, match="winning word probability"):
        w.window(g, m, rows, "inline")


def test_hook_to_witness_roundtrip(material):
    # Use the actual observation hook. No learner or optimizer is constructed.
    from types import SimpleNamespace

    import torch

    groups, ledger = material
    group, meta = groups[0], ledger[0]

    class Fixed(torch.nn.Module):
        def forward(self, *, labels):
            values = torch.zeros((1, 3, 32768), dtype=torch.bfloat16)
            values[0, 0, int(labels[0, 1])] = 5
            values[0, 1, 2] = 6
            values[0, 2, 0] = 8  # sentinel after EOS
            return SimpleNamespace(logits=values)

    graph = Fixed()

    def emit(item):
        g = item["target"]
        labels = torch.tensor([[-100, w.CODES[g], 2]])

        def collect(key, inputs):
            z = graph(**inputs).logits[0, :2].float()
            nll = torch.nn.functional.cross_entropy(z, labels[0, 1:], reduction="none")
            scaled = float(nll.sum() / meta["C"])
            stub = response(item, meta, "workspace", g)
            del stub["word_cost"]  # must come from the actual hook
            return stub | dict(
                word_argmax=int(z[0].argmax()),
                eos_argmax=int(z[1].argmax()),
                word_nll=float(nll[0]),
                eos_nll=float(nll[1]),
                loss_sum=float(nll.sum()),
                scaled_loss=scaled,
                scaled_binding_ce=scaled,
            )

        owner = SimpleNamespace(graph=graph, accumulate=collect)
        roles = g, item["neighbor"], w.bank.x1.parse(item)[2]
        ids = w.bridge.alternatives([group])[item["key"]]
        return w.bridge._observe_row(owner, item["key"], dict(labels=labels), ids, roles)

    responses = [emit(x) for x in group]
    assert not graph._forward_hooks
    stored = json.loads(json.dumps(responses, sort_keys=True, allow_nan=False))
    result = w.window(group, meta, stored, "workspace")
    assert result["both_literal"] and result["both_first"]
    assert stored[0]["word_cost"]["palette"]["logits"][group[0]["target"]] == 5
    stored[0]["word_cost"]["title_shift"] += 1
    with pytest.raises(ValueError, match="margins"):
        w.window(group, meta, stored, "workspace")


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
        cells = [r["matching_cells"] for step in result["windows"] for r in step["rows"]]
        assert cells.count("TD") == cells.count("T") == 128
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
    rows[3]["eos_nll"] = 1.0
    rows[3]["loss_sum"] = rows[3]["word_nll"] + 1
    rows[3]["scaled_loss"] = rows[3]["scaled_binding_ce"] = rows[3]["loss_sum"] / m["C"]
    phase = w.window(g, m, rows, "inline")
    assert phase["both_first"] and not phase["both_literal"]


@pytest.mark.parametrize(
    "change",
    [
        "rows",
        "key",
        "role",
        "cost",
        "binding_route",
        "denom",
        "winner",
        "nan",
        "outside",
        "eos",
        "scale",
    ],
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
    if change == "outside":
        r["word_argmax"] = 19
    if change == "eos":
        r["eos_argmax"] = 3
    if change == "scale":
        r["scaled_loss"] *= 2.0
    with pytest.raises(ValueError):
        w.window(g, m, rows, "inline")
