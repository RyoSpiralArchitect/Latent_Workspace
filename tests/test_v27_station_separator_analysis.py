"""Frozen SEP01 interactions, using historical controls or artificial outcomes only."""

import copy
import json
import math
import os
from pathlib import Path

import analyze_v27_station_separator as a
import numpy as np
import pytest


def test_native_join():
    grid, old = a.prior_grid()
    assert len(grid) == 768 and len(old) == 1280
    assert a.Counter(r["chosen"] for r in grid if r["replay"]) == {29493: 10, 1093: 86, 781: 8}
    assert all(r["ask"] == 2 for r in grid if r["replay"])
    assert len({r["control"] for r in grid if not r["replay"] and r["chosen"] == 2}) == 152


def test_rank_and_spelling():
    v = np.zeros(32768)
    v[[0, 1, 8774]] = 3
    v[23552] = 1
    assert a.rank(v, "fish") == 1 and a.rank(v, "stone") == 5
    assert a.classify(23552) == "fish" and a.classify(2) == "eos"
    assert a.occurrences('x stone Stonefish "FiSH." fishery') == ["stone", "fish"]
    assert math.exp(
        a.word_logprob({"logits": {"fish": 1, "Fish": 1}, "z": 2}, "fish")
    ) == pytest.approx(2 / math.e)


def test_matching_history_rejects_drift():
    grid, old = a.prior_grid()
    steps = hits = 0
    tok = a.run.pilot.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    for r in grid:
        if not r["replay"]:
            continue
        y = old[r["control"]]
        # Fixture: truncate only the supplied prefix's step. No new observations.
        x = dict(
            y,
            index=r["index"],
            forced=y["token_ids"][:2],
            route="workspace",
            tail=y["tail"][1:],
            ranks={"fish": 1, "stone": 1},
        )
        steps += a.match(r, x, old)
        for w in a.IDS:
            z = x["tail"][0]
            if max(z["logits"][w], z["logits"][w.title()]) != z["max"]:
                x["ranks"][w] = 2
        path = a.score(r, x, tok)
        hits += path["follows"]
        assert json.loads(path["reply"]) == y["text"]
        altered = copy.deepcopy(x)
        altered["tail"][-1]["sha256"] = "0" * 64
        with pytest.raises(ValueError, match="prior suffix"):
            a.match(r, altered, old)
        with pytest.raises(ValueError, match="condition"):
            a.match(dict(r, ask=1, key="wrong"), x, old)
    assert (steps, hits) == (1513, 8)


def fake():
    grid, _ = a.prior_grid()
    for r in grid:
        target = r["second"]
        match = r["ask"] == 2 and r["separator"] == 29493
        h = 1.0 if target == "stone" else -1.0
        yield dict(
            **{
                k: r[k]
                for k in (
                    "index",
                    "ask",
                    "layout",
                    "control",
                    "second",
                    "background",
                    "memory",
                    "platform",
                    "gap",
                    "row",
                )
            },
            sep=a.panel.LABELS[r["separator"]],
            form="lower" if r["word"] == 12143 else "title",
            follows=int(match),
            choice=target if match else "other",
            top=a.IDS[target][0] if match else 781,
            first_mention=target if match else "none",
            mentions=int(match),
            mentions_other=0,
            cross=0,
            tied=0,
            rank=1 if match else 50,
            h=h,
            d=1.0,
            mass=0.9 if match else 1e-8,
            p_stone=0.0,
            p_fish=0.0,
            p_eos=0.0,
            n_free=2,
            ending="eos",
            replayed=int(r["replay"]),
        )


def test_count_matched_swaps_not_singletons():
    sample = list(fake())
    info, s, z = a.summarize(sample, 1513)
    assert len(s) == len(z) == 384
    for mode in ("swaps", "addresses"):
        b = info[mode]["comma"]
        assert b["Q1"]["follows"] == 0 and b["Q1"]["separates"] == 64
        assert b["shift"]["follows"] == {"0->1": 64}
        assert b["net_per_background"]["positive"] == 16
        assert info[mode]["paren_to_comma_Q2"]["follows"] == {"0->1": 64}
        assert info[mode]["newline_to_comma_Q1"]["follows"] == {"0->0": 64}
    sample[1]["follows"] = 0
    assert a.summarize(sample, 1513)[0]["swaps"]["comma"]["Q2"]["follows"] == 63
    with pytest.raises(ValueError, match="exact prior"):
        a.summarize(sample, 1512)
    with pytest.raises(ValueError, match="duplicated"):
        a.exchanges(sample + [sample[0]], "swap")
    with pytest.raises(ValueError, match="align conditions"):
        a.compare(s[:1], s[-1:])
