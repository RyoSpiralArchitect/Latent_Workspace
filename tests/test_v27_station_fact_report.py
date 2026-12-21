"""Regression checks on the frozen literal answers; no inference."""

import csv
import io
import json
import os
from collections import Counter
from pathlib import Path

import pytest
import report_v27_station_fact as pub


def test_orientation_and_spelling_are_separate():
    right = dict(first=True, bare=True, literal=False)
    wrong = dict(first=False, bare=False, literal=False)
    longer = dict(first=True, bare=False, literal=False)
    row = dict(outer_before=False, inline=[right, right], workspace=[right, wrong])
    assert pub.transition(row, "workspace", "bare") == "01"
    assert pub.transition(row, "workspace", "literal") == "00"
    for side in (True, None):
        assert pub.transition(row | dict(outer_before=side), "workspace", "bare") == "10"
    row["inline"] = [longer, right]
    assert pub.paired_values(row, "first") == dict(inline=0, workspace=1)
    assert pub.paired_values(row, "bare") == dict(inline=-1, workspace=1)


def test_published_literals_and_absent_orders():
    data = pub.reports(Path(os.environ["V27_TOKENIZER"]), None)
    pub.save_files(data, pub.HERE, True)
    scores = json.loads(data["SCORES.json"])
    table = list(csv.DictReader(io.StringIO(data["CONTRIBUTIONS.tsv"].decode()), delimiter="\t"))
    assert Counter(t["kind"] for t in table) == dict(link=64, direct=128, composed=128)
    assert len(set((r["log"], r["question"]) for r in table)) == 320
    for kind in pub.KINDS:
        rows = [r for r in table if r["kind"] == kind]
        for m in pub.METRICS:
            z = scores["pairs"][kind][m]
            for rt in pub.ROUTES:
                assert Counter(r[m + "_" + rt] for r in rows) == z["by_route"][rt]
            h = Counter(r[m + "_delta"] for r in rows)
            assert dict(h) == z["difference_histogram"]
            assert sum(int(k) * n for k, n in h.items()) / len(rows) == z["mean_delta"]
    assert Counter(r["bare_workspace"] for r in table if r["kind"] == "direct") == {
        "00": 5,
        "01": 41,
        "11": 82,
    }
    matched = [r for r in table if r["controls"] == "matched"]
    assert len(matched) == 79
    assert sum(r["first_workspace"] != r["bare_workspace"] for r in matched) == 8
    partial = json.loads((pub.HERE / "ORDERS_PARTIAL.json").read_bytes())
    assert (
        partial["observed"] * 2 == partial["planned"] == 2560 and partial["status"] == "INCOMPLETE"
    )
    for rt in pub.ROUTES:
        x = partial["routes"][rt]["pairs"]
        assert x["train_order"]["observed"] == 0
        assert x["fact_order"]["observed"] == 128
        for m in pub.METRICS:
            assert x["fact_order"][m] == scores["pairs"]["composed"][m]["by_route"][rt]["11"]


def test_missing_corner_is_not_a_full_square():
    with pytest.raises(ValueError):
        pub.sensitivity([])


def test_no_overwrite(tmp_path):
    blob = {"a": b"one"}
    pub.save_files(blob, tmp_path, False)
    with pytest.raises(FileExistsError):
        pub.save_files(blob, tmp_path, False)
    with pytest.raises(ValueError):
        pub.save_files({"a": b"two"}, tmp_path, True)
