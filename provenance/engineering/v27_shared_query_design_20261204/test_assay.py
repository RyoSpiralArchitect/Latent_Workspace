import importlib.util
import json
from collections import Counter
from pathlib import Path

import pytest

DIR = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("gate_log_assay", DIR / "assay.py")
assay = importlib.util.module_from_spec(spec)
spec.loader.exec_module(assay)


def test_balanced_questions_and_unordered_edits():
    rows = assay.make_cases()
    edits = assay.audit(rows)
    assert len(set(x["record"] for x in rows)) == 36
    assert Counter(x["label"] for x in rows) == {"Yes": 36, "No": 36, "Unknown": 36}
    pairs = set()
    for swapped, edges in edits.items():
        assert len(edges) == 18
        for order, left, right in edges:
            pairs.add((order, *sorted([left, right])))
            same = [a for a, b in zip(left, right, strict=True) if a == b]
            assert set(same) == set("YNU") - set(swapped) and len(same) == 1
    assert len(pairs) == 54


@pytest.mark.parametrize("change", ["drop", "duplicate", "relabel", "reverse-negation", "question"])
def test_contradictory_or_missing_cells_refused(change):
    rows = assay.make_cases()
    if change == "drop":
        rows.pop()
    elif change == "duplicate":
        rows[-1] = rows[0].copy()
    elif change == "relabel":
        rows[0]["label"] = "Unknown"
    elif change == "reverse-negation":
        rows[0]["record"] = rows[0]["record"].replace("was not open", "was open")
    else:
        rows[0]["question"] = rows[1]["question"]
    with pytest.raises(ValueError):
        assay.audit(rows)


def test_checked_receipt_is_only_an_input_receipt():
    r = json.loads((DIR / "INPUT_PREFLIGHT.json").read_bytes())
    assert r["literals_sha256"] == assay.digest(assay.make_cases())
    assert r["edit_keys_sha256"] == assay.digest(assay.audit(assay.make_cases()))
    assert r["edits_using_same_108_cells"] == {"YN": 18, "YU": 18, "NU": 18}
    assert {k: len(v) for k, v in r["appended_surface_tokens"].items()} == {
        "Yes": 1,
        "No": 1,
        "Unknown": 2,
    }
    assert r["model_calls"] == r["training_updates"] == 0
