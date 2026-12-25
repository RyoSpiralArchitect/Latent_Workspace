"""Post-hoc contrasts: frozen input identity, matched spelling, censoring, no divergent tails."""

import csv
import io
import json
import math
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import v27_station_tail_followthrough as ft  # noqa: E402
import v27_station_tail_swaps as sw  # noqa: E402


def records(name):
    return list(map(json.loads, (ft.ROOT / name).read_bytes().splitlines()))


def rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode()), delimiter="\t", quoting=csv.QUOTE_NONE))


@pytest.fixture(scope="module")
def post():
    return ft.products()


@pytest.fixture(scope="module")
def swap():
    return sw.products()


def test_literal_boundaries():
    assert ft.has(' (the word is "Fish.")', "fish")
    assert ft.has("fish\n", "fish")
    assert not ft.has("fishing", "fish")
    assert not ft.has("bluefish", "fish")


def test_pool_is_sum_not_max():
    z = {"logits": {"moon": 5, "Moon": 5}, "z": 6}
    assert math.exp(ft.lp(z, "moon")) == pytest.approx(2 / math.e)


def test_exclusive_grid():
    p = rows((ft.ROOT / "PAIRS.tsv").read_bytes())
    with pytest.raises(ValueError, match="duplicate condition"):
        ft.by_layout([*p, p[0]])
    with pytest.raises(ValueError, match="condition grid"):
        ft.by_layout(p[:-1])


def test_pins_and_replay(post, swap, tmp_path):
    for k, b in {**post, **swap}.items():
        assert (ft.ROOT / k).read_bytes() == b
    altered = tmp_path / "EVIDENCE.json"
    altered.write_bytes((ft.ROOT / altered.name).read_bytes() + b" ")
    with pytest.raises(ValueError, match="wrong evidence"):
        ft.products(root=tmp_path)


def test_portable_logsum_does_not_use_system_log1p(monkeypatch):
    from decimal import localcontext

    ft.correction.cache_clear()
    monkeypatch.setattr(math, "log1p", lambda _: pytest.fail("platform log1p used"))
    with localcontext() as ctx:
        ctx.prec = 4
        assert ft.correction(-100) == math.exp(-100)
        assert ft.sha(ft.products()["FOLLOWUP.json"]) == ft.SUPPLEMENT


def test_summary_drift_is_not_tolerated(monkeypatch):
    original = ft.cross_summary

    def drift(rows):
        stats = original(rows)
        group = stats["groups"]["all"]["interaction"]
        group["mean"] = math.nextafter(group["mean"], math.inf)
        return stats

    monkeypatch.setattr(ft, "cross_summary", drift)
    with pytest.raises(ValueError, match="summary drift"):
        ft.products()


def test_private_projection(swap):
    if not os.getenv("RELAY_PROMPTS"):
        pytest.skip("private prompt ledger not supplied")
    parent = Path(os.environ["RELAY_PROMPTS"])
    assert sw.products(parent) == swap
    prompts = list(map(json.loads, (parent / "rows.jsonl").read_bytes().splitlines()))
    prompts[1]["query_ids"][23] += 1
    with pytest.raises(ValueError, match="not an ordinal pair"):
        ft.context(records("SUPPORT.jsonl"), prompts)


def test_path_counts(post):
    a = rows(post["CONTINUATIONS.tsv"])
    assert len(a) == 168 and len({x["index"] for x in a}) == 168
    assert sum(int(x["mentions_second"]) for x in a) == 19
    assert sum(int(x["after_entry_second"]) for x in a) == 10
    assert sum(x["mentions_second"] == "1" and x["ending"] == "cap" for x in a) == 8
    assert sum(x["ending"] == "cap" for x in a) == 44
    assert all(x["ending"] == "cap" for x in a if x["entry"] == "newline")
    assert all(json.loads(x["reply"]).startswith(x["supplied"]) for x in a)


def test_spelling_and_placement(post):
    a = json.loads(post["FOLLOWUP.json"])
    assert a["paired"]["gap"]["index"]["extension"] == {"0->0": 14, "1->1": 26}
    assert a["paired"]["gap"]["all"]["next_ids"]["2->1093"] == 30
    assert a["paired"]["row"]["all"]["extension"]["1->0"] == 8
    assert a["motion"]["1"]["both_stop"]["d_pair"]["positive"] == 66
    distinct = a["motion"]["1"]["distinct_all"]
    assert (distinct["layouts"], distinct["d_address"]["positive"]) == (128, 109)
    assert a["motion"]["2"]["all"]["d_pair"]["negative"] == 9
    assert a["crossover"]["groups"]["all"]["brighter_fish"] == 31


def test_no_prefix_drift():
    a, b = records("RESPONSES.jsonl")[1:4:2]
    with pytest.raises(ValueError, match="different forced"):
        list(sw.common(a, b))
    b["forced"] = b["token_ids"][0] = a["forced"]
    b["tail"][0]["top"] = -1
    with pytest.raises(ValueError, match="prefix drift"):
        list(sw.common(a, b))


def test_divergence_is_last_compared(swap):
    cases = rows(swap["SWAPS.tsv"])
    steps = rows(swap["COMMON.tsv"])
    seq = records("RESPONSES.jsonl")
    assert len(steps) == 336 and len(cases) == 64
    for pair in cases:
        rs = [s for s in steps if s["pair"] == pair["pair"]]
        a, b = [seq[int(pair[k])]["token_ids"] for k in ("fish_q2", "stone_q2")]
        d = next((i for i, (t, u) in enumerate(zip(a, b, strict=False)) if t != u), 0)
        assert d == int(pair["first_difference"])
        assert len(rs) == (d or len(a) - 1)
        assert all(int(r["same_top"]) for r in rs[:-1])
        assert bool(int(rs[-1]["same_top"])) == (not d)
    info = json.loads(swap["SWAPS.json"])
    assert info["stages"]["2"]["separate"] == info["stages"]["2"]["n"] == 37
    assert info["stages"]["3"]["separate"] == 15
    assert info["groups"]["all"]["same_seen"] == 17
    assert info["groups"]["all"]["same_complete"] == 16


def test_double_contrast_and_direction(swap, post):
    m = json.loads(swap["SWAPS.json"])
    g = m["groups"]["all"]
    z = json.loads(post["FOLLOWUP.json"])["crossover"]["groups"]["all"]
    assert g["n"] == z["n"] == 64 and m["backgrounds"]["n"] == 16
    assert g["interaction"]["mean"] == pytest.approx(z["interaction"]["mean"])
    assert g["interaction"]["min"] != z["interaction"]["min"]
    assert (g["sep1"], g["sep2"]) == (63, 64)
    assert g["interaction"]["positive"] == 64
    a = rows(swap["SWAPS.tsv"])[56]
    assert a["fish_layout"] == "30" and a["stone_layout"] == "62"
    assert a["text_fish"] == a["text_stone"]
    assert float(a["ask2_fish"]) < 0 < float(a["ask2_stone"])


def test_wrong_partner_rejected():
    masks = records("SWAP_KEYS.jsonl")
    masks[0]["questions"] = "0" * 64
    with pytest.raises(ValueError, match="address or row changed"):
        sw.assembly(
            records("SUPPORT.jsonl"), records("CONTEXT.jsonl"), masks, records("RESPONSES.jsonl")
        )
