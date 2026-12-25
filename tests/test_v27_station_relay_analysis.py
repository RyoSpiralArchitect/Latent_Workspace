"""Exercise RELAY01 contrasts and the compact answer path without a model load."""

import copy
import csv
import math
import os
from pathlib import Path

import analyze_v27_station_relay as a
import pytest
import v27_station_relay_context as context
import v27_station_relay_paths as paths


class Tokens:
    def decode(self, ids, **kwargs):
        return "".join({value: k for k, value in a.p.IDS.items()}[u] for u in ids)


def sample(word):
    return [a.p.IDS[word], 1, 6.0, 7.0, *[6.0 if k == word else -10.0 for k in a.ORDER]]


def dummy():
    x = sample("moon")
    eos = sample("eos")
    return [
        [i, x.copy(), [x[0], 2], "eos", r, [eos] if i == r else [], [x] * 33 if not d else []]
        for i, (_, d, r, _) in enumerate(a.p.operations())
    ]


def test_axes_preserve_bias_and_miss():
    assert a.axes(1, 5) == (2, 3, -1)
    assert a.axes(-5, -1) == (2, -3, -1)
    assert a.axes(-2, 2) == (2, 0, 2)
    assert a.axes(2, -2) == (-2, 0, -2)
    v = sample("tree")
    v[4 + a.ORDER.index("Tree")] = 6.0
    v[1] = 2
    a.validate(v)
    h, m = a.margin(v, ("tree", "moon"))
    assert h == pytest.approx(-16.0)
    assert m == pytest.approx(2 * math.exp(-1) + 2 * math.exp(-17))
    assert a.margin(v, ("moon", "tree")) == pytest.approx((-h, m))


def test_actual_donor_is_recipient_on_identity_rows():
    with (a.ROOT / "CURVES.tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    for site, expected in (("clean", 320), ("self", 1920)):
        cells = [row for row in rows if row["site"] == site]
        assert sum(2 * int(r["n"]) for r in cells) == expected
        assert all(r["emitted_donor1"] == r["emitted_donor2"] == r["n"] for r in cells)


@pytest.mark.parametrize("smaller", [True, False])
def test_bad_greedy_tie_in_both_formats(smaller):
    v = sample("Fish")
    v[1] = 2
    if smaller:
        v[4 + a.ORDER.index("fish")] = v[2]
    else:
        v[3] = v[2] + 0.5
    with pytest.raises(ValueError, match="vocabulary consistency"):
        a.validate(v)
    full = dict(top=v[0], ties=v[1], max=v[2], z=v[3], logits=a.logits(v), sha256="0" * 64)
    with pytest.raises(ValueError, match="invalid full"):
        a.replay.decision(full)


def test_preserve_unrestricted_top_and_case():
    v = sample("The")
    v[4] = 4.0
    a.validate(v)
    w = ("tree", "moon")
    z = a.item(v, w, 0)
    assert z["h"] < 0 and not z["top"] and not z["neighbor"] and z["mass"] < 0.1
    for name, period in (("tree", False), ("Tree", False), ("Tree", True)):
        x = sample(name)
        ids = [x[0]] + ([a.p.IDS["."]] if period else []) + [2]
        text = a.decode(Tokens(), ids, "eos")
        rec = dict(text=text, stop="eos", ids=ids, tail=[sample("." if period else "eos")])
        q = a.item(x, w, 0, rec)
        assert q["top"] and q["bare"] != period and q["literal"] == (name == "tree")
        assert q["period"] == period and (q["dot"] > q["eos"]) == period


def test_replay_compact_controls():
    rows = dummy()
    trace = a.inspect_block(Tokens(), rows, 0)
    base = a.pair(trace, ("tree", "moon"), "clean", 0, 1)
    assert not base["a"]["bare"] and base["b"]["bare"] and base["C"] == 0
    assert a.pair(trace, ("tree", "moon"), "lens", 32, 1)["weak"] == base["weak"]
    for k, field, val, why in (
        (0, 5, [], "tail reference"),
        (3, 6, [], "lens"),
        (4, 4, 1, "recipient"),
        (5, 1, sample("tree"), "identity"),
        (2, 0, 1, "identity"),
    ):
        rs = copy.deepcopy(rows)
        rs[k][field] = val
        with pytest.raises(ValueError, match=why):
            a.inspect_block(Tokens(), rs, 0)
    for site, dep in (("query", 16), ("facts", 4), ("ask_rest", 24)):
        i = next(i for i, (s, d, r, j) in enumerate(a.p.operations()) if s == site and dep == d)
        rs = copy.deepcopy(rows)
        rs[i][1][3] += 0.1
        with pytest.raises(ValueError, match="complement"):
            a.inspect_block(Tokens(), rs, 0)
    with pytest.raises(ValueError, match="pulse"):
        a.inspect_block(Tokens(), rows[:-1], 0)


def test_repair_requires_clean_sibling():
    t = a.inspect_block(Tokens(), dummy(), 0)
    words = ("tree", "moon")

    def outcome(x, y):
        for j, name in enumerate((x, y)):
            vec = sample(name)
            t["clean", 0, j].update(ids=[vec[0], 2], text=name, x=vec)
        return a.pair(t, words, "clean", 0, 0)

    good = outcome(*words)
    first = outcome("moon", "moon")
    both = outcome("moon", "tree")
    z = a.compare([good] * 20, [first] * 10 + [both] * 10, [good] * 20, False)
    assert z["bare_repair_keep"] == 10 and z["bare_gain_pair"] == 20 and z["bare_gain1"] == 20
    z = a.compare([both] * 20, [good] * 20, [good] * 20, True)
    assert z["top_flip"] == z["bare_flip"] == z["negative_C"] == z["emitted_donor2"] == 20
    with pytest.raises(ValueError, match="denominator"):
        a.aggregates([good] * 19)


def test_locked_inputs():
    _, u = a.selection.inputs(Path(os.environ["V27_TOKENIZER"]))
    assert a.sha(b"".join(map(a.encoded, u))) == a.run.SELECTION
    assert a.Counter(map(a.cohort, u)) == dict.fromkeys(a.COHORTS, 20)
    assert len({x["log"] for x in u}) == 8
    assert len({(x["log"], x["platform"]) for x in u}) == 10


def test_projection_round_trip():
    path = Path(os.environ["V27_TOKENIZER"])
    data = a.products(path, a.ROOT, None, a.TERMINAL, a.SOURCE)
    assert all((a.ROOT / k).read_bytes() == v for k, v in data.items())
    assert (
        a.sha(data["EVIDENCE.json"])
        == "d13167baeecfba39e131d643374421acd61f2dd19a56b348f745df7c199c330d"
    )


def test_projection_and_receipt_tamper(tmp_path):
    for k in ("FINISHED.json", "READBACK.json"):
        (tmp_path / k).write_bytes((a.ROOT / k).read_bytes())
    (tmp_path / a.PROBES).write_bytes(b"[]\n")
    with pytest.raises(ValueError, match="observation digest"):
        a.products(None, tmp_path, None, a.TERMINAL, a.SOURCE)
    with pytest.raises(ValueError, match="receipt"):
        a.products(None, tmp_path, None, a.TERMINAL, "0" * 40)
    (tmp_path / "READBACK.json").write_bytes((a.ROOT / "READBACK.json").read_bytes() + b" ")
    with pytest.raises(ValueError, match="receipt"):
        a.products(None, tmp_path, None, a.TERMINAL, a.SOURCE)


def test_posthoc_support():
    files = context.products(Path(os.environ["V27_TOKENIZER"]))
    assert all((a.ROOT / k).read_bytes() == v for k, v in files.items())
    c = a.json.loads(files["CONTEXT.json"])
    assert c["matched"]["eligible"] == 91 and c["matched"]["missing"] == 69
    assert [r["eligible"] for r in c["matched"]["by_layout"][:2]] == [20, 0]
    assert c["caps"]["events"] == 53 and c["caps"]["distinct_tails"] == 16
    assert sum(x["n"] for x in c["tails"] if x["level"] == "owners") == 625
    t = {(x["site"], x["depth"]): x for x in c["protected"]}
    assert t["end", 28]["no_new_loss"] == 16
    assert t["end", 28]["all_four"] == 4
    assert t["query", 16]["lower_pair"] == 15
    assert t["query", 16]["upper_harm"] == 0


def test_matched_onset_tracks_missingness():
    assert paths.classify("000111", "000011") == "query_earlier"
    assert paths.classify("000111", "000000") == "end_missing"
    assert paths.classify("000000", "000000") == "both_missing"
    assert paths.classify("001000", "001111") == "same_sample"
    receipts = paths.products(Path(os.environ["V27_TOKENIZER"]))
    assert all((a.ROOT / k).read_bytes() == v for k, v in receipts.items())
    stats = a.json.loads(receipts["PATHS.json"])
    assert stats["order"]["bare"] == {"query_earlier": 18, "same_sample": 2}
    assert stats["handoff"] == {"adjacent": 7, "overlap": 8, "gap": 5}
    assert sum(stats["endings"].values()) == 91
