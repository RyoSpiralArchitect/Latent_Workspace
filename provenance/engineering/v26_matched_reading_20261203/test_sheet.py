import json

import pytest
import sheet


def test_input_only_selection_pins_eight_distinct_sources():
    chosen = json.loads((sheet.HERE / "SELECTION.json").read_bytes())["selection"]
    assert len(chosen) == len({r["article"] for r in chosen}) == len({r["id"] for r in chosen}) == 8
    assert sheet.digest((sheet.HERE / "SELECTION.json").read_bytes()) == sheet.CHOICE


def test_cut_filter_preserves_literal_whitespace_and_rejects_duplicates():
    raw = dict(
        id="i",
        route="right",
        cut=4,
        text=" two spaces  \n",
        answer="two spaces",
        token_ids=[7, 2],
        stop_reason="eos",
        generated_tokens=2,
        exact=0,
        contains=1,
        f1=0.5,
    )
    stream = "\n".join(json.dumps(r) for r in [raw, {**raw, "cut": 8}]).encode()
    assert sheet.select_cells(stream, 4, {"i"})["i", "right"]["text"] == raw["text"]
    with pytest.raises(ValueError, match="duplicate"):
        sheet.select_cells(stream + b"\n" + stream, 4, {"i"})
