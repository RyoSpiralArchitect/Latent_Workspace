"""Verify the committed input panel even in a checkout without the original tokenizer."""

import ast
import copy
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as p  # noqa: E402


@pytest.fixture
def panel():
    return json.loads(p.RECEIPT.read_bytes())


def test_locked_design_and_token_streams(panel):
    p.validate(panel)
    assert p.receipt_bytes(panel) == p.RECEIPT.read_bytes()
    assert (panel["independent_families"], len(panel["blocks"]), panel["literal_cells"]) == (
        1,
        8,
        32,
    )
    streams = panel["token_ids_by_sha256"]
    questions, ids, records = set(), set(), set()
    golds = Counter()
    for block in panel["blocks"]:
        questions.add(block["empty_query"])
        for cell in block["cells"]:
            ids.add(cell["id"])
            records.add(cell["record"])
            golds.update([cell["expected"]])
            assert (
                streams[cell["inline_query"]][:2] == streams[cell["workspace_query"]][:2] == [1, 3]
            )
            assert streams[cell["inline_query"]][-1] == streams[cell["workspace_query"]][-1] == 4
            assert len(streams[cell["inline_query"]]) > len(streams[cell["workspace_query"]])
    assert len(ids) == 32 and len(records) == 8 and len(questions) == 4
    assert golds == {"Yes": 8, "No": 8, "Unknown": 16}
    assert (
        streams[panel["encoding"]["empty_memory"]]
        == streams[panel["encoding"]["inline_memory"]]
        == []
    )


def test_exact_two_new_edges_no_frozen_change(panel):
    module = ast.parse((ROOT / "scripts/v27_mech_readout.py").read_text())
    pairs = next(n for n in module.body if isinstance(n, ast.Assign) and n.targets[0].id == "PAIRS")
    inherited = [list(e) for e in ast.literal_eval(pairs.value)]
    plan = panel["patch_plan"]
    assert plan["inherited"] == inherited and len(inherited) == 6
    assert plan["new_within_wrong"] == [
        ["wrong_yeslike", "wrong_nolike"],
        ["wrong_nolike", "wrong_yeslike"],
    ]
    assert len(set(map(tuple, [*inherited, *plan["new_within_wrong"]]))) == 8
    assert plan["status"] == "PLAN_ONLY_NOT_EXECUTED"


@pytest.mark.parametrize("fault", ["implicit_no", "wrong_gold", "dropped_block", "changed_query"])
def test_bad_panel_fails_closed(panel, fault):
    damaged = copy.deepcopy(panel)
    cells = damaged["blocks"][0]["cells"]
    if fault == "implicit_no":
        cells[1]["record"] = cells[1]["record"].replace(" was not lit.", " was nearby.")
    elif fault == "wrong_gold":
        cells[3]["expected"] = "No"
    elif fault == "dropped_block":
        damaged["blocks"].pop()
    else:
        cells[1]["workspace_query"] = cells[1]["inline_query"]
    with pytest.raises(ValueError):
        p.validate(damaged)


def test_hash_mismatch_rejected_before_tokenizer_parse():
    with pytest.raises(ValueError, match="pinned original"):
        p.tokenizer(p.FREE)
