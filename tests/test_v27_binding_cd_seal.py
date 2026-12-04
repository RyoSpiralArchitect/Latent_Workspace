"""No model or optional library needed for on-disk prospective inputs/edges."""

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "provenance/engineering/v27_binding_cd_seal_20261204"
sys.path.insert(0, str(HERE))
import seal  # noqa: E402


def test_manifest_binds_files_and_recipe():
    manifest = json.loads((HERE / "SEAL.json").read_bytes())
    assert manifest["model_calls"] == 0
    assert manifest["recipe_sha256"] == hashlib.sha256((HERE / "seal.py").read_bytes()).hexdigest()
    for name, h in manifest["data_sha256"].items():
        assert hashlib.sha256((HERE / name).read_bytes()).hexdigest() == h
    assert set(manifest["data_sha256"]) == {"C.jsonl", "D.jsonl", "C_EDGES.json", "D_EDGES.json"}


@pytest.mark.parametrize("split", ["C", "D"])
def test_groups_projections_and_directions(split):
    rows = [json.loads(line) for line in (HERE / f"{split}.jsonl").read_bytes().splitlines()]
    keys = {r["id"]: r for r in rows}
    assert len(keys) == len(rows) == 148
    assert Counter(r["kind"] for r in rows) == {"binding": 36, "direct": 112}
    expected_views = Counter()
    groups = Counter()
    edges = json.loads((HERE / f"{split}_EDGES.json").read_bytes())
    assert len(edges) == len({e["id"] for e in edges}) == 12
    for e in edges:
        target = [keys[k] for k in e["target"]]
        stable = [keys[k] for k in e["stable"]]
        assert target[0]["gold"] != target[1]["gold"] and stable[0]["gold"] == stable[1]["gold"]
        assert stable[0]["gold"] not in {r["gold"] for r in target}
        assert target[0]["question"] == target[1]["question"]
        groups[e["group_id"]] += 1
        for v, h in e["equal_projection_sha256"].items():
            values = [seal.projection(r, v) for r in target]
            assert values[0] == values[1] and hashlib.sha256(values[0]).hexdigest() == h
            expected_views[v] += 1
        for x, y in zip(target, stable, strict=True):
            assert x["world_id"] == y["world_id"] and x["record"] == y["record"]
            for r in (x, y):
                assert r["direct_ids"] == e["direct_ids_by_binding"][r["id"]]
                direct = [keys[k] for k in r["direct_ids"]]
                assert len(direct) == (2 if e["family"] == "revisions" else 4)
                assert all(
                    d["subject"] == r["subject"]
                    and d["world_id"] == r["world_id"]
                    and d["record"] == r["record"]
                    for d in direct
                )
    assert sorted(groups.values()) == [2, 2, 4, 4]
    assert expected_views == {
        "target_number_blind": 4,
        "question_plus_bag": 6,
        "target_current_blind": 4,
        "target_permit_blind": 2,
    }
    for r in rows:
        if r["kind"] == "binding":
            module = seal.revisions if r["family"] == "revisions" else seal.intersections
            solve = module.solve
        else:
            solve = seal.solve_direct
        assert solve(r["record"], r["question"]) == r["gold"]


def test_unknown_direct_address_fails():
    with pytest.raises(ValueError):
        seal.solve_direct("no entries", "Which code is printed beside revision 4 in log T?")
