"""Competition measured against the whole head; the alternative set is a sensitivity check."""

import math

import numpy as np
import v27_station_separator_competition as comp


def test_exclusion_and_tie():
    v = np.full(32768, -12.0)
    v[8774], v[8021], v[1158], v[17251] = 5.0, 1.0, 5.0, 6.0
    p = comp.probe(v, "fish")
    assert p["other_id"] == 17251 and p["lead"] == -1
    assert p["wide_lead"] == 1
    v[17251] = -1.0
    p = comp.probe(v, "fish")
    assert p["other_id"] == 1158 and p["lead"] == 0 and v.argmax() == 1158
    assert comp.probe(v, "stone")["lead"] == -4
    assert v[8774] == 5 and v[8021] == 1


def test_clean_crossing_is_the_historical_subset():
    clean = comp.sources()
    assert len(clean) == 64
    assert sum(int(x["bare1"]) for x in clean.values()) == 35
    assert sum(int(x["bare2"]) for x in clean.values()) == 64


def test_public_competition_tables_match_projection():
    files = comp.products()
    assert all((comp.ROOT / k).read_bytes() == v for k, v in files.items())
    rows = comp.tab(comp.ROOT / "COMMA.tsv")
    assert len(rows) == 256
    assert {r["ask"] for r in rows} == {"1", "2"}
    for r in rows:
        if float(r["best_vs_other"]) != 0:
            assert (float(r["best_vs_other"]) > 0) == bool(int(r["hit"]))
        assert float(r["expanded_vs_other"]) >= float(r["best_vs_other"])
        assert math.isfinite(float(r["case_gap"]))
