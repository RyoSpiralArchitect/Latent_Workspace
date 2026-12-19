"""Exercise the real receipt reader on constructed scores only."""

import json

import pytest
import v27_x2_position_pairs as pos
import v27_x2_witness as w
from test_v27_x2_witness import response


@pytest.fixture(scope="module")
def panel():
    rows = list(map(json.loads, (w.bank.HERE / "X.jsonl").read_bytes().splitlines()))
    return [rows[i : i + 8] for i in range(0, len(rows), 8)], w.schedule()["ledger"]


@pytest.mark.parametrize("route", ["inline", "workspace"])
@pytest.mark.parametrize("kind", ["inner_only", "outer_only", "case_only", "perfect"])
def test_orientation(panel, route, kind):
    groups, ledger = panel
    empty = pos.contrast(groups, ledger, [], route)
    assert empty["missing_pairs"] == 128 and empty["all"]["mean_inner_minus_outer"]["F"] is None

    def event(g, meta):
        rows = []
        for r in g:
            fact = w.bank.x1.parse(r)[1]
            outer = fact == r["slot"]
            token = r["target"]
            if kind == "case_only" and outer:
                token = token.title()
            if (kind == "inner_only" and outer) or (kind == "outer_only" and not outer):
                token = r["neighbor"]
            rows.append(response(r, meta, route, token))
        return dict(step=meta["step"], route=route, binding=rows)

    events = [event(g, m) for g, m in zip(groups, ledger, strict=True)]
    short = pos.contrast(groups, ledger, events[:2], route)
    assert short["status"] == "INCOMPLETE" and short["missing_pairs"] == 120
    full = pos.contrast(groups, ledger, events, route)
    assert full["observed_pairs"] == 128 and full["status"] == "DESCRIPTIVE_ONLY"
    col = "both_first" if kind in ("perfect", "case_only") else kind
    assert full["all"][col] == 128 and full["by_role"]["stable"][col] == 64
    assert full["all"]["both_literal"] == (128 if kind == "perfect" else 0)
    gap = full["all"]["mean_inner_minus_outer"]
    assert gap["F"] == {"inner_only": 8, "outer_only": -8}.get(kind, 0)
    assert gap["G"] == pytest.approx(gap["F"]) if gap["F"] == 0 else gap["F"] * gap["G"] > 0
    events[0]["binding"].reverse()
    with pytest.raises(ValueError):
        pos.contrast(groups, ledger, events, route)
