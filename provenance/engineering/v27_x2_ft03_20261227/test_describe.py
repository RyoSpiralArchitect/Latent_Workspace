"""Counterexample tests for the offline readback, not trained-model evidence."""

import copy
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tests")]
import describe as d  # noqa: E402
import test_v27_x2_witness as fake  # noqa: E402


@pytest.fixture(scope="module")
def data():
    groups, ledger = d.material()

    def cases(route, wrong=False):
        events = []
        for group, meta in zip(groups, ledger, strict=True):
            rows = fake.simulate(group, meta, route)["binding"]
            for i, r in enumerate(group):
                if wrong:
                    if r["edited"] == r["subject"]:
                        rows[i] = fake.response(r, meta, route, r["neighbor"])
                    else:
                        rows[i] = fake.response(r, meta, route, r["target"].title())
            events.append(dict(rows=rows, witness=d.meter.window(group, meta, rows, route)))
        return events

    return groups, ledger, cases("inline"), cases("workspace", True)


def test_three_denominators_and_alias(data):
    groups, w, i, c = data
    source = d.binding(i, groups, w, "inline")
    target = d.binding(c, groups, w, "workspace")
    a, b = source["summary"], target["summary"]
    assert a["all"]["first"] == a["all"]["n"] == 256
    assert a["rectangles"]["first_rectangle"] == a["rectangles"]["n"] == 64
    assert a["both_first"] == a["both_literal"] == 32
    assert b["all"]["first"] == 128 and b["all"]["literal_eos"] == 0
    assert b["all"]["eos_after_gold"] == 256
    assert b["rectangles"]["stable_pair"] == 64 and b["rectangles"]["change_pair"] == 0
    assert b["both_first"] == 0
    assert b["physical"]["observed_pairs"] == 128
    assert b["all"]["cell_shapes"]["distinct"] == 64
    assert b["all"]["roles"]["shared_wrong"] > 0
    pair = d.matched(source, target)
    assert pair["rows"]["first"] == dict(n=256, both=128, I_only=128, W_only=0, neither=0)
    assert pair["layouts"]["change_pair"]["I_only"] == 64
    assert pair["windows"]["both_first"]["I_only"] == 32


@pytest.mark.parametrize("route", ["inline", "workspace"])
def test_physical_positions_round_trip_without_weakening_checks(data, route):
    groups, w, i, c = data
    result = d.binding(i if route == "inline" else c, groups, w, route)
    parsed = json.loads(d.ex.canonical(result))
    assert d.same_costs(parsed, result)
    for row, task in zip(result["rows"], (r for group in groups for r in group), strict=True):
        assert row["physical"] == list(d.meter.bank.x1.parse(task)[:2])
    parsed["rows"][0]["physical"][0] ^= 1
    assert not d.same_costs(parsed, result)
    parsed["rows"][0]["physical"][0] = float(result["rows"][0]["physical"][0])
    assert not d.same_costs(parsed, result)


@pytest.mark.parametrize("attack", ["order", "role", "witness", "missing", "route", "copy"])
def test_refuse_mismatch(data, attack):
    groups, w, i, _ = data
    x = copy.deepcopy(i)
    if attack == "order":
        x[1], x[2] = x[2], x[1]
    if attack == "role":
        x[13]["rows"][1]["role"] = "ce"
    if attack == "witness":
        x[0]["witness"]["rows"][0]["first"] = False
    if attack == "missing":
        x.pop()
    if attack == "route":
        x[2]["rows"][0]["binding_route"] = "workspace"
    if attack == "copy":
        x[1]["rows"][1] = x[1]["rows"][2]
    with pytest.raises(ValueError):
        d.binding(x, groups, w, "inline")


def test_delta_direction():
    pairs = [({"key": False}, {"key": True})] * 2 + [({"key": True}, {"key": False})]
    assert d.paired(pairs, "key", "key") == dict(n=3, both=0, I_only=1, W_only=2, neither=0)
