"""Answers constructed from the key only. No model, generation or admission."""

import os
from collections import Counter
from pathlib import Path

import analyze_v27_station_pilot as study
import pytest
import score_v27_station as score
import v27_station_fact_flip as flip
import v27_station_rectangle as st


@pytest.fixture(scope="module")
def panel():
    path = Path(os.environ["V27_TOKENIZER"])
    return st.tokenizer(path), *flip.load_panel(path)


def key_answers(labels):
    return {
        k: dict(key=k, token_ids=[v["answer_id"], 2], stop_reason="eos") for k, v in labels.items()
    }


def test_frozen_sides(panel):
    _, units, labels, delta = panel
    assert len(labels) == 1280 and len(delta) == 640
    assert (
        st.sha(st.pack(delta)) == "fba5532f48c0d99e850554c214768e953de6672cbbee7c6ed0623293cd412d09"
    )
    assert {u[r][1] for u in units for r in st.ROUTES} == delta.keys()
    assert Counter((x["kind"], x["outer_before"]) for x in units) == {
        ("link", None): 64,
        ("composed", False): 64,
        ("composed", True): 64,
        ("direct", True): 64,
        ("direct", False): 64,
    }
    _, logs = score.records(True)
    for old in logs.values():
        other = dict(old, line=1 - old["line"])
        lines = old["record"].splitlines()
        other["record"] = "\n".join(lines[:2] + lines[2:][::-1])
        for j in range(2):
            tr, f, n, ltr, words = study.printed_order(old, j)
            assert study.printed_order(other, j) == (tr, 1 - f, n, ltr, words)
            with pytest.raises(ValueError):
                study.printed_order(old | dict(line=other["line"]), j)


def test_sentinel_preserves_both_directions_and_missingness(panel):
    tok, units, labels, delta = panel
    data = key_answers(labels)
    clean = flip.table(units, labels, list(data.values()), tok)
    assert clean["direct"]["bare"]["difference_histogram"] == {"0": 128}
    assert clean["link"]["bare"]["paired"] == 64
    for u in units:
        if u["kind"] == "link":
            continue
        # Synthetic failure rule: Workspace always fails at the physical edge.
        edge = u["workspace"][0 if u["outer_before"] else 1]
        data[edge]["token_ids"] = [2]
    table = flip.table(units, labels, list(data.values()), tok)
    for kind in ("direct", "composed"):
        for name, n in (("", 128), ("/inner_first", 64), ("/outer_first", 64)):
            r = table[kind + name]["bare"]
            assert r["mean_delta"] == 1 and r["difference_histogram"] == {"1": n}
            assert r["by_route"] == {"workspace": {"01": n}, "inline": {"11": n}}
    missing = flip.table(units, labels, [x for k, x in data.items() if k not in delta], tok)
    assert missing["composed"]["bare"]["paired"] == 0
    assert missing["direct"]["first"]["mean_delta"] is None
    extra = next(iter(data.values()))
    with pytest.raises(ValueError):
        flip.table(units, labels, [extra, extra], tok)
    with pytest.raises(ValueError):
        flip.table(units, labels, [extra | {"key": "unknown"}], tok)


def test_case_cannot_become_binding(panel):
    tok, units, labels, _ = panel
    data = key_answers(labels)
    for u in units:
        if u["kind"] != "link":
            edge = u["workspace"][0 if u["outer_before"] else 1]
            data[edge]["token_ids"] = [labels[edge]["alternate_id"], 2]
    r = flip.table(units, labels, list(data.values()), tok)["composed"]
    assert r["first"]["mean_delta"] == r["bare"]["mean_delta"] == 0
    assert r["literal"]["mean_delta"] == 1


def test_shift_is_not_a_correct_choice():
    o = dict(desired="moon", scores={"moon": 7, "stone": 9}, text="stone", cap=False)
    i = dict(desired="stone", scores={"moon": 1, "stone": 9}, text="Stone", cap=False)
    assert study.gap(o, i, "scores") == dict(outer_query=2, inner_query=8, bias=5, cue=3)
    assert study.ordinal_result(o, i) == "repeat_inner"
    assert study.ordinal_result(o | dict(cap=True), i) == "other"
    assert study.match(dict(T="a", O="b", D="a"), "a") == "TD"
