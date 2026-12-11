"""Synthetic receipts only. Exercise a real frozen input key, never a model."""

import json
import os
import sys
from pathlib import Path

import pytest

AUDIT = (
    Path(__file__).resolve().parents[1]
    / "provenance/engineering/v27_binding_evidence_audit_20261204"
)
sys.path.insert(0, str(AUDIT))
import receipt_contract as rc  # noqa: E402

# The actual token streams of the first frozen calibration item. All three hashes are rechecked.
QW = [
    1,
    3,
    6706,
    1633,
    1040,
    3163,
    29491,
    27075,
    1163,
    1040,
    3464,
    2475,
    5179,
    29491,
    781,
    781,
    25762,
    29515,
    10363,
    3464,
    1117,
    1124,
    2328,
    10450,
    29477,
    29510,
    29481,
    13516,
    1072,
    2636,
    2223,
    29572,
    4,
]
MEM = [
    13264,
    29515,
    1169,
    24963,
    29510,
    29481,
    13516,
    29515,
    3455,
    29493,
    6112,
    29491,
    781,
    29521,
    12304,
    29510,
    29481,
    13516,
    29515,
    3528,
    29493,
    5813,
    29491,
    781,
    29533,
    24963,
    29510,
    29481,
    2636,
    2223,
    29515,
    5813,
    29493,
    3455,
    29491,
    781,
    29533,
    24963,
    29510,
    29481,
    18325,
    2223,
    29515,
    3528,
    29493,
    6112,
    29491,
    781,
    29521,
    12304,
    29510,
    29481,
    18325,
    2223,
    29515,
    3528,
    29493,
    3455,
    29491,
    781,
    29521,
    12304,
    29510,
    29481,
    2636,
    2223,
    29515,
    5813,
    29493,
    6112,
    29491,
]
QI = QW[:16] + [7847] + MEM[1:] + [781, 781] + QW[16:]


class FixtureDecoder:
    def get_vocab_size(self, *, with_added_tokens):
        assert with_added_tokens
        return 32768

    def decode(self, ids, *, skip_special_tokens):
        assert not skip_special_tokens
        return " ".join({1: "<s>", 5813: "blue", 13117: "blue"}[i] for i in ids)


def sample(route, ids=None, text="blue", stop="eos"):
    return dict(
        family="intersections",
        group_id="intersections-cal-01",
        side=0,
        question_role="changed",
        subject_order=0,
        value_order=0,
        route=route,
        cut=4 if route == "workspace" else None,
        query_ids=list(QW if route == "workspace" else QI),
        memory_ids=list(MEM if route == "workspace" else []),
        token_ids=[5813, 2] if ids is None else ids,
        text=text,
        stop_reason=stop,
    )


def envelope(route, records, **overrides):
    raw = b"".join(rc.form.canonical(r) + b"\n" for r in records)
    manifest = rc._expected(route) | dict(
        recorded_rows=len(records), raw_rows_sha256=rc._digest(raw)
    )
    return rc.form.canonical(manifest | overrides), raw


def replay(route, records, **overrides):
    return rc._adapt(FixtureDecoder(), route, *envelope(route, records, **overrides))


@pytest.mark.parametrize("route", ["inline", "workspace"])
@pytest.mark.parametrize(
    "ids,text,stop,expected",
    [
        ([13117, 2], "blue", "eos", "exact_eos"),
        ([1, 5813, 2], "<s> blue", "eos", "unparsed_eos"),
        ([2], "", "eos", "unparsed_eos"),
        ([5813] * 23 + [2], " ".join(["blue"] * 23), "eos", "unparsed_eos"),
        ([5813] * 24, " ".join(["blue"] * 24), "length", "cap"),
    ],
)
def test_raw_literal_and_denominator(route, ids, text, stop, expected):
    rows, preds = replay(route, [sample(route, ids, text, stop)])
    counts = rc.scoring.score(rows, preds)["total"]["status_counts"]
    assert counts["missing"] == 63 and counts[expected] == 1 and sum(counts.values()) == 64


@pytest.mark.parametrize(
    "updates",
    [
        {"text": "changed"},
        {"token_ids": [1, 5813, 2]},
        {"token_ids": [5813, 2, 2]},
        {"token_ids": []},
        {"token_ids": [False, 2]},
        {"token_ids": [32768, 2]},
        {"route": "inline"},
        {"cut": 8},
        {"query_ids": QI},
        {"memory_ids": []},
        {"group_id": "intersections-dev-01"},
        {"stop_reason": "length"},
        {"token_ids": [5813], "stop_reason": "length"},
        {"side": False},
    ],
)
def test_poison_fails_closed(updates):
    with pytest.raises(ValueError):
        replay("workspace", [sample("workspace") | updates])


@pytest.mark.parametrize(
    "updates",
    [
        {"split_sha256": "primary"},
        {"body_before_sha256": "bad"},
        {"body_after_sha256": "bad"},
        {"raw_rows_sha256": "bad"},
        {"tokenizer_sha256": "bad"},
        {"policy": "sample"},
        {"max_new_tokens": 2},
        {"recorded_rows": False},
        {"route": "inline"},
    ],
)
def test_wrong_envelope_rejected(updates):
    route = "workspace"
    with pytest.raises(ValueError):
        rc._adapt(FixtureDecoder(), route, *override_by_route(route, updates))


def override_by_route(route, updates):
    m, raw = envelope(route, [sample(route)])
    return rc.form.canonical(json.loads(m) | updates), raw


def test_duplicate_and_absent():
    with pytest.raises(ValueError):
        replay("inline", [sample("inline"), sample("inline")])
    with pytest.raises(ValueError):
        rc._json(b'{"text":"red","text":"blue"}')
    rows, preds = replay("inline", [])
    assert rc.scoring.score(rows, preds)["total"]["status_counts"]["missing"] == 64


def test_public_entry_rejects_unpinned_bytes():
    manifest, raw = envelope("inline", [sample("inline")])
    with pytest.raises(ValueError, match="pinned original tokenizer"):
        rc.adapt(__file__, route="inline", manifest_bytes=manifest, raw_rows=raw)


@pytest.mark.skipif(
    not os.environ.get("V27_TOKENIZER"), reason="no pinned local tokenizer supplied"
)
@pytest.mark.parametrize("route", ["inline", "workspace"])
def test_public_entry_with_pinned_tokenizer(route):
    for ids, text in [([1, 5813, 2], "<s> blue"), ([13117, 2], "blue"), ([2], "")]:
        m, raw = envelope(route, [sample(route, ids, text)])
        _, preds = rc.adapt(
            os.environ["V27_TOKENIZER"], route=route, manifest_bytes=m, raw_rows=raw
        )
        assert next(iter(preds.values())) == {"text": text, "stop": "eos"}
