"""Synthetic controls independent of the actual development outcomes."""

import pytest
from replay import CUE, nm
from span_location import locate


@pytest.mark.parametrize(
    ("text", "golds", "where"),
    [
        ("The blue badge!", ["blue badge"], "exact"),
        ("Blue badge belongs here.", ["blue badge"], "start"),
        ("Look for the blue badge.", ["blue badge"], "end"),
        ("He held his blue badge yesterday.", ["blue badge"], "interior_only"),
        (
            "The blue badge is a blue badge.",
            ["blue badge"],
            "either_boundary_via_different_occurrences_or_aliases",
        ),
        ("A blueberry.", ["blue"], "missing"),
    ],
)
def test_gold_assisted_boundaries(text, golds, where):
    row = {
        "answer": text,
        "contains": nm.squad_contains(text, golds),
        "exact": nm.squad_exact(text, golds),
    }
    assert locate(row, golds) == where


def test_cue_is_not_ground_truth_or_an_answer_judge():
    assert CUE.search("It does not provide a date.") is not None
    assert CUE.search("It does not contain a date, but the answer is 1907.") is not None
    assert CUE.search("1907") is None
