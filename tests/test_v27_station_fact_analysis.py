"""Constructed answers, never new observations or a model invocation."""

import os
from pathlib import Path

import analyze_v27_station_fact as fact
import numpy as np
import pytest


@pytest.fixture(scope="module")
def panel():
    p = Path(os.environ["V27_TOKENIZER"])
    units, labels, delta = fact.flip.load_panel(p)
    return units, labels, fact.st.tokenizer(p), delta


def truth(labels):
    return {
        k: dict(key=k, token_ids=[x["answer_id"], 2], stop_reason="eos") for k, x in labels.items()
    }


def run(panel, replies):
    units, labels, tok, _ = panel
    return fact.analyze(units, labels, list(replies.values()), tok)


def test_same_word_is_not_same_position(panel):
    units, labels, tok, _ = panel
    correct = truth(labels)
    lookup = {(u["pilot"], u["entity"], u["slot"]): u for u in units if u["kind"] == "direct"}
    for follow_position in (True, False):
        data = correct.copy()
        for (name, j, s), u in lookup.items():
            for order, k in enumerate(u["workspace"]):
                # Repeat the initially inner word or follow the new physical middle.
                if u["outer_before"] != bool(order and follow_position):
                    other = lookup[name, j, 1 - s]["workspace"][order]
                    data[k] = correct[k] | {"token_ids": correct[other]["token_ids"]}
        report, obs = run(panel, data)
        patterns = report["ordinal_patterns"]["direct"]
        assert patterns["inline"] == {"both->both": 64}
        assert report["pairs"]["direct"]["bare"]["mean_delta"] == int(follow_position)
        assert report["pairs"]["composed/matched"]["bare"]["planned"] == (
            0 if follow_position else 64
        )
        if follow_position:
            assert patterns["workspace"] == {"repeat_inner->repeat_inner": 64}
            assert report["pairs"]["direct"]["bare"]["by_route"]["workspace"] == {"01": 128}
            assert report["physical"]["direct/workspace/reversed"]["00"]["bare"] == 0
            assert report["physical"]["direct/workspace/reversed"]["10"]["bare"] == 32
        else:
            assert patterns["workspace"] == {"repeat_inner->repeat_outer": 64}
            assert report["pairs"]["direct"]["bare"]["by_route"]["workspace"] == {
                "00": 64,
                "11": 64,
            }
        assert len(obs) == 1280
        joined = fact.paired_rows(units, obs)
        assert len(joined) == 320 and all(
            row["target"] == row["workspace"][1]["desired"] for row in joined
        )


def test_control_intersection_across_both_orders_and_views(panel):
    units, labels, _, _ = panel
    data = truth(labels)
    link = next(x for x in units if x["kind"] == "link")
    data[link["workspace"][1]]["token_ids"] = [2]
    rep, _ = run(panel, data)
    assert rep["pairs"]["link"]["bare"]["by_route"]["workspace"] == {"11": 63, "10": 1}
    assert rep["pairs"]["link"]["bare"]["mean_delta"] == -1 / 64
    assert rep["pairs"]["composed/matched"]["bare"]["paired"] == 126
    assert rep["pairs"]["composed/outside"]["bare"]["paired"] == 2
    assert rep["pairs"]["composed/unknown"]["bare"]["planned"] == 0
    del data[link["inline"][0]]
    partial, _ = run(panel, data)
    assert partial["pairs"]["composed/unknown"]["bare"]["planned"] == 2
    assert partial["pairs"]["link"]["bare"]["missing_any"] == 1
    assert partial["status"] == "INCOMPLETE"
    assert partial["pairs"]["direct"]["F"]["difference"]["mean"] is None


def test_case_only_and_off_list(panel):
    units, labels, _, delta = panel
    data = truth(labels)
    for u in units:
        if u["kind"] == "direct":
            k = fact.ordered_keys(u, "workspace")[0]
            data[k]["token_ids"] = [labels[k]["alternate_id"], 2]
    full, obs = run(panel, data)
    assert full["pairs"]["direct"]["literal"]["mean_delta"] == 1
    assert full["pairs"]["direct"]["bare"]["mean_delta"] == 0
    assert full["ordinal_patterns"]["direct"]["workspace"] == {"both->both": 64}
    key = next(u["workspace"][0] for u in units if u["kind"] == "direct")
    data[key]["token_ids"] = [labels[key]["answer_id"]] * 24
    data[key]["stop_reason"] = "length"
    missing, _ = run(panel, {k: v for k, v in data.items() if k not in delta})
    assert missing["pairs"]["direct"]["bare"]["mean_delta"] is None
    assert missing["ordinal_patterns"]["direct"]["workspace"] == {"missing": 64}
    assert missing["route_transitions"]["direct/outer"]["missing"] == 64
    assert sum(x["cap"] for x in missing["physical"]["direct/workspace/pilot"].values()) == 1


def test_whole_vocab_probability_not_choice_ratio():
    vector = np.array([1000, 999, 1000, 998, 1002], dtype=np.float32)
    p = fact.probability(vector, [0, 1])
    assert p == pytest.approx((1 + np.exp(-1)) / (2 + np.exp(-1) + np.exp(-2) + np.exp(2)))
    assert p < 0.2
    assert fact.probability(vector - 2000, [0, 1]) == p
    with pytest.raises(ValueError):
        fact.probability(vector, [0, 0])
    with pytest.raises(ValueError):
        fact.probability(np.array([0, 1, np.nan]), [0, 1])


def test_continuous_signs_match_physical_direction(panel):
    units, _, _, _ = panel
    direct = [u for u in units if u["kind"] == "direct"]
    obs = {}
    for u in direct:
        for rt in fact.ROUTES:
            for i, k in enumerate(u[rt]):
                edge = u["outer_before"] != bool(i)
                obs[k] = dict(G=0 if edge else 3 if rt == "inline" else 2)
    c = fact.paired_continuous(direct, obs, "G")
    assert c["inline"]["mean"] == 3 and c["workspace"]["mean"] == 2
    assert c["difference"]["negative"] == 128
    assert c["difference"]["mean"] == -1
    del obs[direct[0]["inline"][0]]
    assert fact.paired_continuous(direct, obs, "G")["paired"] == 127


def test_output_is_exclusive_and_byte_replayable(tmp_path):
    out = tmp_path / "evidence"
    data = {"A.json": b"{}\n"}
    fact.save(out, data, False)
    fact.save(out, data, True)
    with pytest.raises(FileExistsError):
        fact.save(out, data, False)
    with pytest.raises(ValueError):
        fact.save(out, {"A.json": b"{}"}, True)


@pytest.mark.parametrize("a,b,c,j", [(0, 0, 1, 0), (4, 0, 0, 0), (0, 3, 0, 0), (-2, 3, 7, -2)])
def test_signed_margin_components(a, b, c, j):
    h = {(z, q): a + b * z + c * q + j * z * q for z in (-1, 1) for q in (-1, 1)}
    assert fact.decomposition.square(h) == dict(
        fixed_second=a, inner=b, cue=c, interaction=j, worst=min(q * v for (_, q), v in h.items())
    )
    h.pop((1, -1))
    with pytest.raises(ValueError):
        fact.decomposition.square(h)
    with pytest.raises(ValueError):
        fact.decomposition.square(h | {(1, -1): float("nan")})


def test_both_orders_signed_right_word_and_missing(panel):
    units, labels, _, _ = panel
    data = truth(labels)
    rep, obs = run(panel, data)
    assert rep["physical"]["direct/workspace/reversed/by_id"]["id2/10"]["bare"] == 8
    same = {(u["pilot"], u["kind"], u["entity"], u["slot"]): u for u in units}
    for u in units:
        if u["kind"] == "link":
            continue
        other = same[u["pilot"], u["kind"], u["entity"], 1 - u["slot"]]
        for rt in fact.ROUTES:
            for i, key in enumerate(u[rt]):
                q = 1 if u["slot"] else -1
                z = 1 if (u["slot"] == 0) == (u["outer_before"] != bool(i)) else -1
                margin = q * (1 + (2 if rt == "workspace" else 0) * z + 5 * q + z * q)
                obs[key].update(neighbor=labels[other[rt][i]]["answer"], F=margin, G=margin / 2)
    squares = fact.decomposition.complete_units(units, obs)
    assert len(squares) == 128
    s = fact.decomposition.summaries(squares)
    assert s["direct"]["difference"]["F"]["inner"]["mean"] == 2
    assert s["composed"]["workspace"]["G"]["cue"]["mean"] == 2.5
    assert s["composed"]["workspace"]["G"]["interaction"]["mean"] == 0.5
    assert s["direct"]["inline"]["F"]["fixed_second"]["mean"] == 1
    del obs[next(u["inline"][1] for u in units if u["kind"] == "direct")]
    s = fact.decomposition.summaries(fact.decomposition.complete_units(units, obs))
    assert s["direct"]["paired"] == 63 and s["composed"]["paired"] == 64
    assert s["direct"]["workspace"]["G"]["inner"]["n"] == 63
