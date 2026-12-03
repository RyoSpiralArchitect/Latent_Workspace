"""V26 Phase B windows: frozen V22 windows plus alternating distillation rows."""

import copy

import pytest

from latent_workspace import phase_b_schedule as ps


def frozen(n=3):
    return [[f"w{w}:r{i}" for i in range(2 + w)] for w in range(n)]


def test_frozen_rows_and_order_are_unchanged():
    windows = frozen()
    before = copy.deepcopy(windows)
    out = ps.extend_windows(windows, [f"b{i}" for i in range(9)], [f"s{i}" for i in range(9)],
                            per_window=2)  # fmt: skip
    assert windows == before
    for old, new in zip(before, out, strict=True):
        assert new[: len(old)] == old
    assert out[0][2:] == ["b0", "s0", "b1", "s1"]
    assert out[2][4:] == ["b4", "s4", "b5", "s5"]


def test_exposure_separates_ce_from_distillation():
    windows = ps.extend_windows(frozen(2), ["b0", "b1"], ["s0", "s1"], per_window=1)
    tokens = {k: 10 for w in frozen(2) for k in w} | {"b0": 2, "b1": 2, "s0": 5, "s1": 7}
    out = ps.exposure(windows, tokens, {"b0", "b1", "s0", "s1"})
    assert out == dict(ce_tokens=50, d_positions=16, ce_rows=5, d_rows=4, windows=2)


@pytest.mark.parametrize(
    ("boolq", "squad", "per_window", "match"),
    [
        (["b0"], ["s0", "s1"], 1, "At least 2"),
        (["b0", "b1"], ["s0", "b1"], 1, "distinct"),
        (["b0", "w0:r0"], ["s0", "s1"], 1, "collide"),
        (["b0", "b0"], ["s0", "s1"], 1, "unique"),
        (["b0", "b1"], ["s0", "s1"], 0, "Positive"),
        (["b0", ""], ["s0", "s1"], 1, "nonempty"),
    ],
)
def test_refusals(boolq, squad, per_window, match):
    with pytest.raises(ValueError, match=match):
        ps.extend_windows(frozen(2), boolq, squad, per_window=per_window)


def test_missing_token_counts_are_refused():
    with pytest.raises(ValueError, match="Token count"):
        ps.exposure([["a", "b"]], {"a": 1}, set())
