from copy_audit import body, grams, indicators, pair_counts


def test_surface_overlap_requires_adjacent_ids_and_competitor_exclusion():
    allowed = set(grams([0, 7, 8, 9], 3)) - set(grams([7, 8, 9], 3))
    assert indicators([7, 8, 9], [0, 7, 8], allowed, 3) == (False, True)
    assert indicators([0, 7, 8], [0, 7, 10, 8], allowed, 3) == (True, False)


def test_equal_length_audit_removes_late_hits():
    allowed = {(4, 5)}
    a, b = [1, 2, 4, 5], [1, 2]
    assert indicators(a, b, allowed, 2) == (True, False)
    assert indicators(a, b, allowed, 2, min(len(a), len(b))) == (False, False)
    assert pair_counts([(True, False), (False, True), (True, True), (False, False)]) == dict(
        base=2, trained=2, both=1, neither=1, gained=1, lost=1, n=4
    )


def test_eos_is_not_passage_text():
    assert body({"token_ids": [5, 8, 2], "stop_reason": "eos"}, 2) == [5, 8]
    assert body({"token_ids": [5, 8], "stop_reason": "length"}, 2) == [5, 8]
