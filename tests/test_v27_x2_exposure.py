"""The arithmetic counterfactual cannot leak a schedule into the binding plan."""

import json
from itertools import permutations, product

import v27_x2_exposure as q


def test_digest_and_lags():
    report = json.loads(json.dumps(q.measure()))
    assert report == json.loads((q.obs.HERE / "TIME_AUDIT.json").read_bytes())
    assert report["updates"] == 0
    frozen = report["frozen"]
    alt = report["illustration"]
    for frame, means in ((frozen, [16, 8, 4]), (alt, [9, 9, 10])):
        gaps = frame["observed_step_gaps"]
        assert [gaps[k]["mean"] for k in q.FIELDS] == means
        assert [gaps[k]["n"] for k in q.FIELDS] == [128, 128, 64]
        assert all(gaps[k]["hist"] == {"0": 128} for k in ("subject", "layout", "side"))
        assert all(
            frame["lookups"][k]["1"]["hits"] == 256
            for k in ("no_ordinal", "q_no_links", "q_no_fact_labels")
        )
    for k in q.PROJECTIONS:
        assert frozen["lookups"][k]["32"]["hits"] == alt["lookups"][k]["32"]["hits"]
    assert frozen["lookups"]["q_no_links"]["16"]["hits"] == 256
    assert alt["lookups"]["q_no_links"]["16"]["hits"] == 160
    assert frozen["lookups"]["no_ordinal"]["16"]["hits"] == 192
    assert alt["lookups"]["no_ordinal"]["16"]["hits"] == 224
    assert report["single_cluster"]["count"] == 40320
    assert report["single_cluster"]["shortest_tail_at_minimax"] == 20


def test_permitted_orders_only():
    assert q.positions(q.BASE) == list(range(32))
    pick, summary = q.alternatives()
    assert summary["total"] == 1296 and summary["tied"] == 72
    assert q.positions(pick) != list(range(32))
    assert sorted(q.positions(pick)) == list(range(32))
    for o in product(permutations(q.BITS), repeat=4):
        p = q.positions(o)
        assert all(i % 4 == v % 4 for i, v in enumerate(p))
        weighted = []
        for bit in q.BITS:
            distances = [abs(p[i] - p[i ^ (bit * 4)]) for i in range(32)]
            assert max(distances) <= 16
            weighted.append(sum(distances) / 32)
        assert sum(weighted) == 28 and max(weighted) >= 10
