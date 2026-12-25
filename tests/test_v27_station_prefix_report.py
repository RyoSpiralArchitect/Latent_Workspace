"""Replay answers and projected first metrics; exercise independent verbal aliases."""

import os
from pathlib import Path

import pytest
import report_v27_station_prefix as report
import v27_station_boundary_split as gap
import v27_station_prefix_pairs as pairs


def test_public_readback():
    path = Path(os.environ["V27_TOKENIZER"])
    data = report.products(report.SITE, path)
    assert all((report.SITE / k).read_bytes() == b for k, b in data.items())
    assert len(data["FIRST_METRICS.jsonl"].splitlines()) == 1024
    assert len(data["PAIRS.tsv"].splitlines()) == 257
    assert data["READING.md"].count(b"| inline |") == 256
    assert data["READING.md"].count(b"| workspace |") == 256


def test_alias_and_literal_status_are_different():
    item = dict(
        first=True, bare=True, literal=False, text="Moon", cap=False, neighbor="fish", ties=1
    )
    row = {rt: {k: item for k in report.BITS} for rt in report.ROUTES}
    row.update(
        site="00",
        words=dict(T="moon", N="fish", O="moon", D="stone"),
        frame=0,
        distinct=3,
        original_first=False,
        shape="TO",
    )
    summary = report.surface([row])["00"]["workspace"]["10"]
    assert summary["sources"] == {"TO": 1} and summary["case_only"] == 1
    assert summary["extra"] == 0
    item.update(text="Moon since", bare=False)
    summary = report.surface([row])["00"]["workspace"]["10"]
    assert summary["extra"] == 1 and summary["sources"] == {"other_or_format": 1}


def test_keep_both_words_and_rows_on_the_same_platform():
    p = Path(os.environ["V27_TOKENIZER"])
    root = report.SITE
    rows = report.assemble(p, root, (root / "FIRST_METRICS.jsonl").read_bytes())
    stats = pairs.coupled(rows)
    assert report.a.pilot.pretty(stats) == (root / "COUPLED.json").read_bytes()
    w = stats["outer"]["workspace"]
    assert sum(w["outer_status"].values()) == 64
    assert w["lower_second_always_wrong"]["bare_patterns"]["01"] == {"1111": 25}
    with pytest.raises(ValueError, match="unique printed site"):
        pairs.align(rows + rows[:1])
    with pytest.raises(ValueError, match="complete platform grid"):
        pairs.align(rows[1:])
    with pytest.raises(ValueError, match="same query"):
        pairs.align([dict(rows[0], question="different"), *rows[1:]])


def test_position_control_preserves_both_fact_rows():
    path = Path(os.environ["V27_TOKENIZER"])
    plan = gap.design(path)
    assert plan["model_calls"] == plan["observed"] == plan["updates"] == 0
    assert plan["new_keys"] == 4096 and plan["pairs"] == 2048
    assert report.a.pilot.pretty(plan) == gap.FILE.read_bytes()
    assert set(plan["by_route_site_nd_gap"].values()) == {64}
    assert gap.add_gap("A\nB\nC\nD", gap.GAPS[0]) == "A\n\nB\nC\nD"
    assert gap.add_gap("A\nB\nC\nD", gap.GAPS[1]) == "A\nB\n\nC\nD"
    with pytest.raises(ValueError, match="single literal newline"):
        gap.check_insert([2, 781, 9], [2, 781, 781, 8], 1, 781)
    with pytest.raises(ValueError, match="unaltered"):
        gap.line_positions([781, 781, 2, 781, 781], False, 781)
