"""The train axis is printed order, never completion order. Offline tests only."""

import json
import os
from itertools import product
from pathlib import Path

import analyze_v27_station_train as a
import pytest


def test_orthogonal_order_and_referenced_service():
    for original in (False, True):
        u = dict(
            inline=list("ABCD"),
            workspace=list("abcd"),
            train_first_before=original,
            outer_before=False,
        )
        assert a.fact_slice([u], "CD")[0]["inline"] == ["C", "D"]
        assert a.fact_slice([u], "first")[0]["workspace"] == list("ab" if original else "cd")
        assert a.fact_slice([u], "second")[0]["workspace"] == list("cd" if original else "ab")
        for f in (0, 1):
            x = a.train_pair(u, f)
            assert x["outer_before"] is None
            obs = {k: dict(bare=k in "cd") for k in "ABCDabcd"}
            delta = a.prior.flip.contrast([x], obs, "bare")["mean_delta"]
            assert delta == (1 if original else -1)
    with pytest.raises(ValueError):
        a.fact_slice([u], "missing")


def test_all_sixteen_patterns():
    for bits in product((False, True), repeat=4):
        p = a.square_profile(bits)
        assert sum(p[k] for k in ("only_fact", "only_train", "both_axes", "none", "all_four")) == 1
        assert p["AD"] == p["AD_hidden"] + p["all_four"]
        assert p["BC"] == p["BC_hidden"] + p["all_four"]
    with pytest.raises(ValueError):
        a.square_profile([True] * 3 + [None])
    assert a.square_profile([True, False, False, True])["AD_hidden"]


def test_complete_or_reject_with_constructed_oracle():
    """Synthetic target IDs only. Not a measured answer bank."""
    tok_path = Path(os.environ["V27_TOKENIZER"])
    tok = a.panel.st.tokenizer(tok_path)
    units, labels, fresh = a.panel.load_panel(tok_path)
    assert a.sha(a.panel.st.pack(fresh)) == a.train.PROMPTS
    assert a.panel.prepare(tok_path)["TRAIN_DELTA.json"] == a.train.PLAN.read_bytes()
    rows = [
        dict(key=k, token_ids=[lab["answer_id"], 2], stop_reason="eos") for k, lab in labels.items()
    ]
    obs = a.prior.ledger(units, labels, rows, tok)
    bycell = {(lab["route"], *a.prior.score.at(lab)): lab["answer"] for lab in labels.values()}
    for key, item in obs.items():
        r = labels[key]
        item.update(top_id=item["first_id"], p_target=0.5, ties=1)
        if r["kind"] != "link":
            q, kind, j, s = a.prior.score.at(r)
            item.update(
                neighbor=bycell[r["route"], q, kind, j, 1 - s], p_neighbor=0.1, F=1.0, G=1.0
            )
    files = a.evidence(units, labels, obs, tok, {})
    report = json.loads(files["REPORT.json"])
    assert report["cues"]["direct"]["workspace"]["cue"] == 64
    assert report["robust"]["composed/matched"]["n"] == 128
    assert report["order"]["routes"]["inline"]["correct_all_four"]["bare"] == 128
    assert report["train"]["direct/all"]["first"]["mean_delta"] == 0
    # Keep a correct first token but spoil the continuation in B only.
    row = obs[next(u["workspace"][1] for u in units if u["kind"] == "composed")]
    row.update(bare=False, literal=False)
    profile = a.lines(units, obs)["composed"]["workspace"]
    assert profile["first"]["all_four"] == 128
    assert profile["bare"]["AD_hidden"] == 1 and profile["bare"]["all_four"] == 127
    obs.pop(next(iter(obs)))
    with pytest.raises(ValueError, match="non-overlapping"):
        a.validate_union(units, labels, obs)
