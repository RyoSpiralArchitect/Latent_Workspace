"""Synthetic, unforced native IDs. Check the projection independently of raw receipts."""

import base64
import json
import os
import runpy
import zlib
from pathlib import Path

import numpy as np
import pytest
import verify_v27_booth_original as verify

panel = verify.panel


@pytest.fixture(scope="module")
def keys():
    path = Path(os.environ["V27_TOKENIZER"])
    return panel.tokenizer(path), panel.material(path)[1]


@pytest.mark.parametrize(
    "idx",
    [
        ((0,) * 9, ("link", 0, None), "inline"),
        ((1,) * 9, ("composed", 1, 1), "workspace"),
        ((0,) * 9, ("direct", 0, 1), "inline"),
    ],
)
@pytest.mark.parametrize("winner", ["printed", "outside", "alternate", "end", "tie"])
def test_projection_consistency(keys, idx, winner):
    tok, labels = keys
    y = labels[idx]
    a, b = y["answer_ids"]
    v = np.full(32768, -4.0, dtype="<f4")
    v[a] = 1.5
    v[b] = 0.5
    v[104] = 1.25
    v[{"printed": a, "outside": 104, "alternate": b, "end": 2, "tie": 104}[winner]] = 2.0
    if winner == "tie":
        v[a] = 2.0
    raw = v.tobytes()
    first = dict(
        native_dtype="torch.bfloat16",
        vector=base64.b64encode(zlib.compress(raw)).decode(),
        sha256=verify.sha(raw),
        argmax_id=int(v.argmax()),
        top_ties=int((v == 2).sum()),
    )
    seq = [first["argmax_id"]] if winner == "end" else [first["argmax_id"], 2]
    row = dict(
        first=first,
        token_ids=seq,
        key=y["key"],
        route=idx[2],
        text=tok.decode(seq[:-1], skip_special_tokens=False),
        path=[dict(peak=1.0, eos=1.0)] * len(seq),
    )
    x = verify.grading.project(tok, idx, labels, row)
    assert verify.verify_row(tok, labels, idx, x) == dict(
        key=y["key"], token_ids=seq, stop_reason="eos"
    )
    for drift in (
        dict(bare=not x["bare"]),
        dict(text="invalid"),
        dict(pair_mass=1.0),
        dict(margin=x["margin"] + 0.01),
        dict(step2_eos_deficit=3),
        dict(winner_set=[]),
        dict(logits=x["logits"][:-1]),
        dict(token_ids=[1, 1, 2], step2_eos_deficit=2),
        dict(best_outside=[a, 40]),
        dict(stop="cap"),
    ):
        with pytest.raises(ValueError):
            verify.verify_row(tok, labels, idx, x | drift)


def test_empty_projection_receipt_rejected(tmp_path):
    (tmp_path / "EVIDENCE.json").write_bytes(b"{}\n")
    with pytest.raises(ValueError, match="pinned evidence"):
        verify.verify(None, folder=tmp_path)


def test_closed_position_report_replays():
    """From the compact evidence, including the cases outside the four words."""
    scope = runpy.run_path(str(verify.HERE / "position.py"))
    report = scope["main"](Path(os.environ["V27_TOKENIZER"]))
    serial = json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n"
    assert (verify.HERE / "POSITION.json").read_bytes() == serial.encode()
    for cells in ("ordinal", "layout", "by_vocabulary_and_ordinal", "link_by_row_name"):
        counts = report[cells].values()
        n = 1024 if cells == "link_by_row_name" else 2048
        assert sum(v["bare"]["n"] for v in counts) == n
        for cell in counts:
            assert sum(cell["origins"].values()) == cell["first"]["n"]
            if "resolved_origins" in cell:
                assert sum(cell["resolved_origins"].values()) == cell["first"]["n"]


def test_outside_classification_uses_first_id_not_a_later_mention(keys):
    tok, _ = keys
    scope = runpy.run_path(str(verify.HERE / "position.py"))
    for text, category in (
        ("Lucy", "asked_name"),
        ("Henry", "other_name"),
        ("V", "assigned_letter"),
        ("P", "other_letter"),
        ("The", "unclassified"),
    ):
        ids = tok.encode(text, add_special_tokens=False).ids
        assert len(ids) == 1
        x = dict(
            origin="outside",
            factors=[1, 1, 0, 0, 0, 0, 0, 0, 0],
            question_id=["composed", 0, 0],
            token_ids=ids + tok.encode("Lucy", add_special_tokens=False).ids + [2],
        )
        assert scope["word_origin"](tok, x) == category
        assert scope["word_origin"](tok, x | dict(origin="sibling")) == "sibling"
