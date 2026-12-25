"""Fixtures for the independent Booth-O design diagnostic, no model or tokenizer."""

import itertools
import random
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import full_vectors as full  # noqa: E402
import route_bounds as bounds  # noqa: E402


def project(values, known):
    ids = range(len(values))
    win = min(ids, key=lambda i: (-values[i], i))
    out = min((i for i in ids if i not in known), key=lambda i: (-values[i], i))
    return dict(
        logits=[[i, values[i]] for i in sorted(known)],
        best_outside=[out, values[out]],
        token_ids=[win],
        first=(win in (1, 2)),
        bare=False,
        origin=str(win),
        ties=values.count(values[win]),
    )


def test_symmetric_mixture_completes_new_start():
    known = [1, 2, 3, 4]
    left = [18, 15.9375, 12.875, 10.5625, 11]
    right = [12, 18.25, 15.875, 21.125, 17.75]
    a, b = (project(x, known) for x in (left, right))
    obs = bounds.combine(a, b, [1, 2])
    assert not any(obs["first"]) and obs["mix"]["low"] and obs["mix"]["high"]
    assert obs["mix"]["candidate"] == 1
    assert obs["wrong"] == "different_roles"


@pytest.mark.parametrize(
    ("left", "right", "state", "low", "high"),
    [
        # Tied outside in both; lowest displayed wins against both maximal outsiders.
        ([0, 4, 0, 4, 0, 0], [0, 4, 0, 4, 0, 0], "inside", True, True),
        # Same but one shared outside ID smaller than displayed ID.
        ([4, 4, 0, 0, 0, 0], [4, 4, 0, 0, 0, 0], "outside", False, False),
        # Different maxima: can still guarantee the displayed ID wins the tie.
        ([4, 4, 0, 0, 0, 0], [0, 4, 0, 4, 0, 0], "inside", True, True),
        # Ambiguity: projected facts alone admit two opposite full means.
        ([5, 4, 0, 0, 0, 0], [0, 4, 0, 5, 0, 0], "unresolved", False, True),
        ([5, 4, 0, 5, 0, 0], [0, 4, 0, 5, 0, 0], "unresolved", False, True),
    ],
)
def test_compact_logic(left, right, state, low, high):
    known = [1, 2, 4, 5]
    a, b = (project(x, known) for x in (left, right))
    x = bounds.combine(a, b, [1, 2])["mix"]
    assert (x["state"], x["low"], x["high"]) == (state, low, high)
    extra = full.witness(np.array(left), np.array(right), known)
    s = [x + y for x, y in zip(left, right, strict=True)]
    assert full.replay(extra, a, b) == [i for i, v in enumerate(s) if v == max(s)]


def test_random_discrete_exact_and_shared_max():
    rng = random.Random(1295)
    for width in (4, 8):
        for _ in range(400):
            n = width + 4
            known = sorted(rng.sample(range(n), width))
            target = known[:2]
            left, right = ([rng.randint(-3, 3) for _ in range(n)] for _ in range(2))
            a, b = (project(x, known) for x in (left, right))
            for x in (a, b):
                x["first"] = x["token_ids"][0] in target
            tot = [x + y for x, y in zip(left, right, strict=True)]
            expected = [i for i, v in enumerate(tot) if v == max(tot)]
            w = full.witness(np.array(left), np.array(right), known)
            assert full.replay(w, a, b) == expected
            m = bounds.combine(a, b, target)["mix"]
            assert m["low"] <= (expected[0] in target) <= m["high"]
            if m["state"] != "unresolved":
                assert (expected[0] in known) == (m["state"] == "inside")
            assert bounds.vote(a, b) == bounds.vote(b, a)
            if left.index(max(left)) == right.index(max(right)):
                assert expected[0] == left.index(max(left))


def test_bad_witness_and_projection():
    raw = [5, 4, 0, 0, 0, 0]
    a = project(raw, [1, 2, 4, 5])
    w = full.witness(np.array(raw), np.array(raw), [1, 2, 4, 5])
    assert full.replay(w, a, a) == [0]
    for x in (
        dict(outside=[1]),
        dict(outside=[3]),
        dict(score=5.5),
        dict(winners=[2]),
        dict(score=4.0),
        dict(score=float("nan")),
    ):
        with pytest.raises(ValueError):
            full.replay(w | x, a, a)
    with pytest.raises(ValueError):
        bounds.vote(a, a | dict(logits=a["logits"][:-1]))
    with pytest.raises(ValueError):
        bounds.vote(a, a | dict(best_outside=[1, 5]))
    with pytest.raises(ValueError):
        full.witness(np.array([1.0, 0.0]), np.array([1e-24, 0.0]), [0])


@pytest.mark.parametrize(
    ("source", "display", "question"),
    [
        (lambda i, j: i, True, False),
        (lambda i, j: j, False, True),
        (lambda i, j: i ^ j, False, False),
    ],
)
def test_grouping_does_not_nest_display_and_question(source, display, question):
    items = []
    for i, j in itertools.product(range(2), repeat=2):
        flags = [source(i, j) == 0, source(i, j) == 1]
        items.append(
            dict(factors=(i,), query=(j,), first=flags, bare=flags, mix=dict(low=False, high=True))
        )
    result = bounds.unit(items)
    for f in ("first", "bare"):
        assert result[f] == dict(
            inline=False,
            workspace=False,
            unit=False,
            display=display,
            question=question,
            reply=True,
        )
    assert result["mix"] == dict(low=False, high=True)
