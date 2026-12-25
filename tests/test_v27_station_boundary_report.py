"""Compact replay and first-token / actual-response sentinels."""

import json
import os
from pathlib import Path

import pytest
import report_v27_station_boundary as pub


def test_closed_control():
    path = Path(os.environ["V27_TOKENIZER"])
    files = pub.products(pub.PLAN, path)
    assert all((pub.PLAN / k).read_bytes() == v for k, v in files.items())
    assert len(files["FIRST_METRICS.jsonl"].splitlines()) == 4096
    assert len(files["PAIRS.tsv"].splitlines()) == 2049
    assert files["READING.md"].count(b"| inline |") == 256
    assert files["READING.md"].count(b"| workspace |") == 256
    records = json.loads(files["RECORDS.json"])
    assert records["paired_records"] == 256
    ctl = records["routes"]["workspace"]
    assert ctl["first_bare_A_B"]["11"]["10/11"] == 10
    words = ctl["site_bits_A_B"]["bare"]
    assert sum(words.values()) == 256 and words["1111/1111"] == 71
    with pytest.raises(ValueError, match="frozen receipts"):
        pub.restore(pub.PLAN, path, files["FIRST_METRICS.jsonl"] + b"\n")


def test_surface_does_not_credit_a_long_answer_or_cap():
    reply = dict(
        token_ids=[27, 2],
        text="Moon",
        desired="moon",
        neighbor="stone",
        cap=False,
        stop_reason="eos",
        first=True,
        bare=True,
        literal=False,
        ties=2,
    )
    long = dict(reply, token_ids=[27, 43, 2], text="Moon.", bare=False)
    cap = dict(reply, token_ids=[27] * 24, text="Moon", bare=False, cap=True, stop_reason="length")
    s = pub.surface([reply, long, cap])
    assert s["first"] == 3 and s["case_only"] == s["bare"] == s["cap"] == 1
    assert s["ties"] == 3 and s["long"] == s["correct_start_not_bare"] == 2


def test_same_record_requires_the_other_platform_to_use_complementary_nd():
    path = Path(os.environ["V27_TOKENIZER"])
    rows, labels = pub.restore(pub.PLAN, path, (pub.PLAN / "FIRST_METRICS.jsonl").read_bytes())
    assert len(pub.record_blocks(rows, labels)) == 256
    row = next(d for d in rows if d["site"] == "10")
    for rt in pub.ROUTES:
        row[rt]["00"], row[rt]["11"] = row[rt]["11"], row[rt]["00"]
    with pytest.raises(ValueError, match="complementary"):
        pub.record_blocks(rows, labels)
    with pytest.raises(ValueError, match="duplicate physical site"):
        pub.record_blocks(rows + [row], labels)
