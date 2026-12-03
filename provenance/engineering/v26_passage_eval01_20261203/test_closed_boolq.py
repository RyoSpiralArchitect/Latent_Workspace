"""Local-only checks on real frozen-host records, never on an active stream."""

import gzip
import json
from hashlib import sha256

import closed_boolq as reader
import pytest


@pytest.fixture(scope="module")
def frozen():
    file = (
        reader.ROOT
        / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw/boolq/cells.jsonl.gz"
    )
    base = gzip.decompress(file.read_bytes())
    routes = {"closed", "inline", "latent_empty"}
    rows = []
    for line in base.splitlines():
        r = json.loads(line)
        if r["route"] in routes or (r["route"] in ("right", "wrong") and r["cut"] in (4, 8)):
            rows.append(line)
    assert len(rows) == 22890
    return base, rows


@pytest.mark.parametrize("arm,correct,yes", [("A", 2715, 2046), ("B", 2574, 1863)])
def test_frozen_against_itself(frozen, arm, correct, yes):
    base, rows = frozen
    data = b"\n".join(rows)
    result = reader.summarize(base, data, arm, sha256(data).hexdigest())
    main = result["trained"]
    right = f"right@{result['own_cut']}"
    assert main["correct"][right] == correct
    assert main["predicted_yes"][right] == yes and main["gold_yes"] == 2033
    assert main["true_yes"][right] + main["false_yes"][right] == yes
    assert result["content_gain_net_correct"] == 0
    assert all(x == {"repaired": 0, "lost": 0} for x in result["transitions"].values())
    assert [x["items"] for x in result["fixed_length_split"].values()] == [1685, 1585]


def test_always_yes_can_repair_some_answers_and_still_be_uninformative(frozen):
    base, rows = frozen
    changed = []
    for raw in rows:
        r = json.loads(raw)
        r.update(predicted=1, correct=(r["label"] == 1))
        changed.append(json.dumps(r).encode())
    data = b"\n".join(changed)
    report = reader.summarize(base, data, "A", sha256(data).hexdigest())
    main = report["trained"]
    assert all(n == 3270 for n in main["predicted_yes"].values())
    assert all(n == 2033 for n in main["true_yes"].values())
    assert all(n == 1237 for n in main["false_yes"].values())
    assert main["right_only_correct"] == main["wrong_only_correct"] == 0
    assert report["content_gain_net_correct"] == -(2715 - 1936)
    assert min(report["transitions"]["right@4"].values()) > 0
