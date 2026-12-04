"""No model here: fixed provenance, input partition, controls and missingness."""

import copy
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_continuation as reader  # noqa: E402
import v27_card_slot_continuation as p  # noqa: E402


@pytest.fixture(scope="module")
def original():
    tok = p.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, *p.historical(tok)


def gold(r):
    return {k: r[k] for k in ("id", "memory_ids", "query_ids")} | dict(
        text=r["gold"], token_ids=r["target_ids"], stop_reason="eos"
    )


def test_literal_partition(original):
    tok, report, rows, old = original
    assert p.verified(tok) == rows[43:]
    raw = p.parent.ROWS.read_bytes()
    assert p.ROWS.read_bytes() == b"".join(raw.splitlines(keepends=True)[43:])
    assert json.loads(p.PLAN.read_bytes())["selected"][0]["parent_ordinal"] == 44
    assert p.partition(rows, old, report, raw)[0][0]["id"] == p.FIRST


@pytest.mark.parametrize(
    "edit", ["repeat_prior", "include_gap", "swap_new", "rewrite_bytes", "wrong_report"]
)
def test_reject_bad_partition(original, edit):
    _, rep, rows, old = original
    report = copy.deepcopy(rep)
    raw = p.parent.ROWS.read_bytes()
    if edit == "repeat_prior":
        old = [*old[:-1], old[0]]
    if edit == "include_gap":
        report["never_entered_ids"][0] = p.INTERRUPTED
    if edit == "swap_new":
        rows = [*rows[:43], rows[44], rows[43], *rows[45:]]
    if edit == "rewrite_bytes":
        raw = raw.replace(b'"question":', b'"other_question":', 1)
    if edit == "wrong_report":
        report["interrupted_no_saved_reply"] = p.FIRST
    with pytest.raises(ValueError):
        p.partition(rows, old, report, raw)


def test_combined_custody_and_literals(original):
    tok, rep, rows, old = original
    new = [gold(r) for r in rows[43:]]
    combined = reader.combine(rows, old, new, tok)
    assert combined["by_acquisition"]["continuation_85"]["all"]["strict"]["exact"] == 85
    assert combined["by_acquisition"]["original_42"]["all"]["strict"]["exact"] == 34
    assert combined["by_acquisition"]["observed_127"]["second_on_first_printed"]["planned"] == 32
    for axis in p.parent.AXES:
        ds = combined["pair_custody"][axis]
        assert sum(s["planned"] for s in ds.values()) == 64
        assert ds["unavailable"]["planned"] == 1
    text = reader.literals(combined, rows, old + new)
    assert (
        text.count("— interrupted; no saved reply") == 1 and text.count(" / continuation |") == 85
    )
    assert rep["after_body_hash"] == "UNAVAILABLE"


@pytest.mark.parametrize("kind", ["gap", "overlap", "short", "invalid"])
def test_no_repair_or_invalid_row(original, kind):
    tok, _, rows, old = original
    new = [gold(r) for r in rows[43:]]
    if kind == "gap":
        new[0] = gold(rows[42])
    elif kind == "overlap":
        new[0] = old[-1]
    elif kind == "short":
        new.pop()
    elif kind == "invalid":
        new[0]["text"] = "suffix did not decode"
    with pytest.raises(ValueError):
        reader.combine(rows, old, new, tok)


def test_operational_buffer():
    spec = importlib.util.spec_from_file_location("cont_window", p.FOLDER / "window.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    rows = [
        dict(
            mono=i * 15,
            disk=53 * m.GIB,
            gpu_free_mib=32000,
            host=110 * m.GIB,
            gpu_uuid="one",
            clients=[],
        )
        for i in range(5)
    ]
    assert m.passing(rows)
    for k, v in (
        ("disk", 52 * m.GIB),
        ("disk", 51 * m.GIB),
        ("host", 99 * m.GIB),
        ("clients", ["other"]),
        ("mono", 59.9),
        ("gpu_uuid", "other"),
    ):
        assert not m.passing([*rows[:-1], rows[-1] | {k: v}])
