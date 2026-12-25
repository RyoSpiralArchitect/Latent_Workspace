"""Offline checks for fixed-prefix contrasts, units and prior controls."""

import json
import os
from pathlib import Path

import analyze_v27_station_tail as a
import pytest


def test_prior_control_grid():
    layouts, history = a.panel.support()
    assert len(layouts) == 160 and len(history) == 12480
    assert {u["layout"] for u in layouts} == set(range(160))
    assert sum(u["covered"] for u in layouts) == 91
    b = [x for x in layouts if x["gap"] == "B" and x["cohort"] == "index"]
    assert len(b) == 20 and all(not x["matched_forms"][0] for x in b)
    assert a.sha(b"".join(map(a.encoded, layouts))) == a.SUPPORT
    assert len({k for u in layouts for k in u["keys"]}) == 320
    assert len({r for u in layouts for r in u["refs"] if r is not None}) == 625


def test_stop_categories_and_directions():
    assert a.stop([12143, 2], "eos") == "eos"
    assert a.stop([12143, 29491, 2], "eos") == "period"
    assert a.stop([12143, 1093, 29491, 2], "eos") == "extra"
    assert a.stop([12143] * 24, "length") == "cap"
    assert a.signs([-1, 0, 0, 2]) == dict(down=1, zero=2, up=1)
    assert a.transition(["eos", "cap"], ["extra", "period"]) == {"eos->extra": 1, "cap->period": 1}


def test_one_vote_per_layout():
    def pair(d, admit, end="eos"):
        return dict(
            delta_eos=d, p_eos1=1, p_eos2=1 + d, old_match=admit, ending1="eos", ending2=end
        )

    x = [pair(-0.6, True, "extra"), pair(-0.2, True), pair(0, True), pair(0, False)]
    y = [pair(-0.8, True, "cap"), pair(0, False), pair(0, True), pair(0, False)]
    m = a.conclusion([x, y])
    assert m["n"] == 2 and m["interaction"] == pytest.approx(-0.4)
    assert m["slots"][0]["q2_extend_any"] == 2 and m["slots"][0]["q2_extend_all"] == 0
    # Three observations have different support, but the two layouts still weigh equally.
    assert a.conclusion([x, y], True)["interaction"] == pytest.approx(-0.6)


def test_json_tsv_escaping():
    t = 'Moon (A "quote"\n\t.)'
    buf = a.table([(None, [dict(text1=json.dumps(t))] * 640)])
    assert len(buf.splitlines()) == 641 and json.loads(buf.splitlines()[1]) == t


def test_identity_guard():
    tok = a.run.pilot.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    u, old = a.panel.support()
    with pytest.raises(ValueError, match="ordered"):
        a.score(
            0,
            dict(
                key=u[0]["keys"][1],
                forced=u[0]["prefixes"][0],
                index=0,
                token_ids=[12143, 2],
                stop_reason="eos",
                text="moon",
                tail=[],
                next_scores={},
            ),
            u[0],
            old,
            tok,
            None,
        )
