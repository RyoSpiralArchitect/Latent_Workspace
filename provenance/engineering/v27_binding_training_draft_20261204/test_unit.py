import copy
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("worked_desk_unit", HERE / "make_unit.py")
unit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(unit)


def worksheet():
    return json.loads((HERE / "EXAMPLE.json").read_bytes())


def test_coverage_targets_and_status():
    doc = worksheet()
    unit.validate(doc["rows"])
    assert (
        doc["distinct_groups"] == 1 and doc["status"] == "EXPOSED_DESIGN_EXAMPLE_NOT_TRAIN_OR_DEV"
    )
    assert (
        doc["token_ce_denominator_per_arm_if_used_once"]
        == sum(len(r["target_ids"]) for r in doc["rows"])
        == 16
    )
    assert doc["model_calls"] == doc["weight_updates"] == 0
    assert all(r["routes"]["inline"]["memory_tokens"] == 0 for r in doc["rows"])


@pytest.mark.parametrize("op", ["alias", "stable", "target", "context"])
def test_incompatible_cases_refused(op):
    rows = copy.deepcopy(worksheet()["rows"])
    if op == "alias":
        rows[-1] = rows[0]
    elif op == "stable":
        rows[1]["gold"] = "red"
    elif op == "target":
        rows[0]["target_ids"] = [3528]
    else:
        rows[1]["record"] = rows[2]["record"]
    with pytest.raises(ValueError):
        unit.validate(rows)
