"""Offline checks for the same-body diagnostic and the exposed literal cases."""

import json
import os
import runpy
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import step0 as s  # noqa: E402

examples = runpy.run_path(str(HERE / "examples.py"))
literal = runpy.run_path(str(HERE / "audit.py"))


@pytest.fixture(scope="module")
def base():
    if not os.environ.get("V27_TOKENIZER"):
        pytest.skip("set V27_TOKENIZER for original replay")
    p = Path(os.environ["V27_TOKENIZER"])
    tasks, labels = s.pair.panel.material(p)
    folder = s.pair.reader.compact.HERE
    pin = s.pair.reader.run.read(folder / "EVIDENCE.json")["products"]["DECISIONS.jsonl"]
    data = s.pair.a.load_decisions(folder / "DECISIONS.jsonl", tasks, labels, pin)
    tok = s.pair.panel.tokenizer(p)
    return tasks, labels, data, tok


def test_reproduce_original_selection_and_mean(base):
    _, labels, o, tok = base
    fixed = s.pair.eligibility(labels, o)
    rows = s.cells_for(o, labels)
    extra = list(s.pair.reader.lines(s.PRIOR / "MEAN_WITNESSES.jsonl"))
    view = s.reproduce_o(o, labels, fixed, rows, extra)
    assert view["assignment"]["all"]["bare"]["reply"] == 11
    assert view["mean"]["composed"]["all"]["hits"] == 1565

    def same(x):
        return dict.fromkeys(s.pair.BODIES, x)

    result = s.diagnose(same(rows), same(extra), labels)
    for field in ("either_first", "either_bare", "same_wrong_id", "mean_first"):
        for direction in ("O_to_W", "O_to_I", "I_to_W"):
            stats = result["assignments"][direction][field]
            assert stats["n"] == 128 and stats["gain"] == stats["loss"] == 0
    witnesses = {tuple(e["keys"]): e["winners"] for e in extra}
    text = examples["matching"](same(o), labels, tok, same(witnesses), examples["ANCHORS"]).decode()
    assert text.count("Requested:") == 12
    assert "lake (Booth P's first word is lake)" in text and "f23bd3c3" in text
    extra[0]["keys"].reverse()
    with pytest.raises(ValueError, match="witness"):
        s.diagnose(same(rows), same(extra), labels)


def test_literal_case_identity():
    assert examples["query"]("011011100", "David", 1)[1] == ("composed", 1, 0)
    with pytest.raises(ValueError):
        examples["query"]("011011100", "Lucy", 2)
    with pytest.raises(ValueError):
        examples["query"]("01101110", "Alice", 1)
    text = " x|`\n y "
    assert json.loads(examples["quoted"](text)[1:-1]) == text


def test_independent_null_panel_from_plain_prompts(base, monkeypatch):
    tasks, labels, o, tok = base
    rows = {}
    for idx, task in tasks.items():
        ref, layout, answers = literal["parse"](tok, task)
        x = o[idx]
        assert answers["target"] == x["target"]
        rows[task["route"], ref] = dict(
            **x, layout=layout, word=answers["target"], cap=x["stop"] == "cap", tied=x["ties"] > 1
        )
    data = s.pair.analyze(tasks, labels, dict.fromkeys(s.pair.BODIES, o), tok)
    audit = literal["check_scores"]
    monkeypatch.setitem(audit.__globals__, "read", lambda path: json.loads(data[path.name]))
    stats = audit(dict.fromkeys(s.pair.BODIES, rows), HERE)
    assert stats["fixed_523"]["workspace"]["O"] == 391
    assert stats["both_controls"]["W"] == 9
    damaged = json.loads(data["ADDRESS.json"])
    damaged["edits"]["composed"]["bare"]["double"]["workspace"]["counts"]["I"] -= 1
    data["ADDRESS.json"] = json.dumps(damaged).encode()
    with pytest.raises(AssertionError):
        audit(dict.fromkeys(s.pair.BODIES, rows), HERE)
