"""Check opposite-order identity and score literal suffixes only."""

import json
import os
from collections import Counter
from pathlib import Path

import pytest
import v27_address_mirror as m


def test_mirror_is_exact_pair_reversal():
    rows = {x["id"]: x for x in map(json.loads, m.prev.INLINE.read_bytes().splitlines())}
    old = {(x["record"], x["question"]): x for x in rows.values()}
    paired = {}
    labels = Counter()
    for k, x in rows.items():
        y = m.flip(x)
        labels[y["gold"]] += 1
        j = x["line"] - 1
        before = x["record"].splitlines()
        after = y["record"].splitlines()
        assert before[1 - j] == after[1 - j]
        assert after[j] == before[j].split(": ")[0] + ": " + x["gold"] + ", " + x["neighbor"] + "."
        assert y["question"] == x["question"] and y["anchor"] == x["anchor"]
        assert y["overlap"] == m.REV[x["overlap"]]
        assert rows[y["same_level_parent"]]["overlap"] == y["overlap"]
        if y["overlap"] == "none":
            paired[k] = old[y["record"], y["question"]]["id"]
        else:
            assert (y["record"], y["question"]) not in old
    assert len(paired) == 384 and all(paired[v] == k and k != v for k, v in paired.items())
    assert labels == dict.fromkeys(m.BASE.PALETTE, 288)
    if "V27_TOKENIZER" in os.environ:
        raw, manifest = m.freeze(m.prev.form.tokenizer(Path(os.environ["V27_TOKENIZER"])))
        seal = json.loads(manifest)
        assert m.sha(raw) == seal["sha256"]
        actual = [x for x in map(json.loads, raw.splitlines()) if x["reuse"] is None]
        assert len(actual) * 2 == seal["additional_replies_if_admitted"] == 1536


def test_reversal_case_eos_and_caps():
    def ans(s):
        return dict(token_ids=[m.BASE.ALTERNATIVES[s], 2], stop_reason="eos")

    g, n = ans("Blue"), ans("red")

    def score(x, y):
        return m.reversal_score(x, y, "blue", "red")

    assert score(g, n) == "both_correct" and score(n, g) == "both_neighbor"
    assert score(g, ans("blue")) == "constant_blue" and score(n, n) == "constant_red"
    assert score(g, dict(token_ids=[3528, 6, 2], stop_reason="eos")) == "off_pair"
    assert score(g, dict(token_ids=[3528] * 24, stop_reason="length")) == "off_pair"
    with pytest.raises(ValueError):
        score(g, dict(token_ids=[3528], stop_reason="length"))
