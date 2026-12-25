"""Offline adapter for one future original-body calibration route, never a dispatcher.

Inputs are a closed role manifest, its exact UTF-8 JSONL bytes and a pinned tokenizer
file. The envelope binds policy and observed data to one another; it cannot attest that
a physical forward took place, substitute for the outer source/runtime admission or
establish model quality. An absent planned row stays missing. A malformed or mixed
envelope raises rather than turning an integrity fault into a scientific loss.
"""

import hashlib
import json
import sys
from pathlib import Path

ENGINEERING = Path(__file__).resolve().parent.parent
DEV = ENGINEERING / "v27_binding_dev_bank_20261204"
SCRIPTS = ENGINEERING.parents[1] / "scripts"
sys.path[:0] = [str(SCRIPTS), str(DEV)]
import prepare_v27_selectivity_inputs as form  # noqa: E402
import scoring  # noqa: E402

SPLIT_SHA = "9c850f8663021b121da1f05c24691d01d64c2a36b9cbda8e29ddb567a0c49d9f"
BASE_SHA = "9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189"
SCHEMA = "v27-binding-original-calibration-receipts-v1"
CAP = 24


def _need(value, why):
    if not value:
        raise ValueError(why)


def _json(raw):
    def unique(pairs):
        obj = {}
        for name, value in pairs:
            _need(name not in obj, "duplicate JSON member")
            obj[name] = value
        return obj

    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique)


def _digest(raw):
    return hashlib.sha256(raw).hexdigest()


def _rows(raw):
    return [_json(line) for line in raw.splitlines()]


def _ints(values, limit):
    return isinstance(values, list) and all(type(i) is int and 0 <= i < limit for i in values)


def _expected(route):
    _need(route in ("inline", "workspace"), "unknown route")
    return dict(
        schema=SCHEMA,
        split_sha256=SPLIT_SHA,
        body="original",
        body_before_sha256=BASE_SHA,
        body_after_sha256=BASE_SHA,
        tokenizer_sha256=form.TOKENIZER_HASH,
        route=route,
        cut=4 if route == "workspace" else None,
        policy="greedy_full_vocab_full_prefix_cache_off",
        max_new_tokens=CAP,
        eos_id=2,
    )


def _adapt(tok, route, manifest_bytes, raw_rows):
    contract = _expected(route)
    manifest = _json(manifest_bytes)
    # Compare canonical JSON so e.g. True cannot silently stand in for the integer 1.
    _need(
        isinstance(manifest, dict)
        and set(manifest) == set(contract) | {"raw_rows_sha256", "recorded_rows"},
        "manifest schema",
    )
    _need(
        form.canonical({k: manifest[k] for k in contract}) == form.canonical(contract),
        "wrong original body, split, policy, or route",
    )
    _need(_digest(raw_rows) == manifest["raw_rows_sha256"], "raw rows digest mismatch")
    records = _rows(raw_rows)
    _need(
        type(manifest["recorded_rows"]) is int and len(records) == manifest["recorded_rows"],
        "recorded row count",
    )
    raw_split = (DEV / "CALIBRATION.jsonl").read_bytes()
    _need(_digest(raw_split) == SPLIT_SHA, "unrecognized development calibration split")
    rows = _rows(raw_split)
    cells = {scoring.key(r): r for r in rows}
    _need(len(cells) == len(rows) == 64, "calibration census")
    limit = tok.get_vocab_size(with_added_tokens=True)
    predictions = {}
    fields = set(scoring.FIELDS) | {
        "route",
        "cut",
        "query_ids",
        "memory_ids",
        "token_ids",
        "stop_reason",
        "text",
    }
    for record in records:
        _need(isinstance(record, dict) and set(record) == fields, "raw row schema")
        _need(
            all(type(record[k]) is int for k in ("side", "subject_order", "value_order"))
            and all(isinstance(record[k], str) for k in ("family", "group_id", "question_role")),
            "invalid cell identity",
        )
        k = scoring.key(record)
        _need(k in cells and k not in predictions, "unplanned or duplicate cell")
        _need(
            record["route"] == route
            and form.canonical(record["cut"]) == form.canonical(contract["cut"]),
            "mixed read route",
        )
        m, q, ids = (record[name] for name in ("memory_ids", "query_ids", "token_ids"))
        _need(all(_ints(v, limit) for v in (m, q, ids)), "invalid token id")
        expected = cells[k]["input_ids_sha256"]
        _need(_digest(form.canonical(q)) == expected[f"{route}_query"], "wrong query")
        _need(
            (
                _digest(form.canonical(m)) == expected["workspace_memory"]
                if route == "workspace"
                else m == []
            ),
            "wrong memory",
        )
        _need(1 <= len(ids) <= CAP and 2 not in ids[:-1], "bad generated ids or internal EOS")
        if ids[-1] == 2:
            _need(record["stop_reason"] == "eos", "terminal EOS mismatch")
            visible, stop = ids[:-1], "eos"
        else:
            _need(len(ids) == CAP and record["stop_reason"] == "length", "cap mismatch")
            visible, stop = ids, "cap"
        # Tokenizer.decode (tokenizers) does not do HF text cleanup. Remove only terminal EOS.
        text = tok.decode(visible, skip_special_tokens=False)
        _need(text == record["text"], "saved text is not the raw generated continuation")
        predictions[k] = {"text": text, "stop": stop}
    return rows, predictions


def adapt(tokenizer_path, *, route, manifest_bytes, raw_rows):
    """Verified (bank rows, keyed predictions) for scoring.score; retain original bytes."""
    return _adapt(form.tokenizer(Path(tokenizer_path)), route, manifest_bytes, raw_rows)
