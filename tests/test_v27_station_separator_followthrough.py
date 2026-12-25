"""Synthetic-only checks for the full assignment × address and question readings."""

import copy

import pytest
import v27_station_separator_followthrough as f


def test_surfaces():
    assert [
        f.surface(z) for z in ("Fish:", " stone\n", "fishbone", "the fish", ' "stone"', "Stone.")
    ] == ["fish", "stone", "none", "none", "none", "stone"]
    assert f.kind("FSFS") == "addressed" and f.kind("SFSF") == "opposite"
    assert f.kind("FSSF") == "upper" and f.kind("SFFS") == "lower"
    assert f.kind("FS-E") == "incomplete"


def test_literal_divergence():
    def make(ids):
        return dict(
            forced=[12143, 29493],
            token_ids=[12143, 29493] + ids,
            stop_reason="eos" if ids[-1] == 2 else "length",
        )

    for ids, other, want in [
        ([2], [1, 2], (1, "Q1_eos")),
        ([9, 2], [9, 2], (0, "same_to_eos")),
        ([4] * 22, [4] * 22, (0, "same_to_cap")),
        ([5, 1, 2], [5, 2], (2, "Q2_eos")),
        ([32, 2], [56, 2], (1, "different_continuation")),
    ]:
        assert f.difference(make(ids), make(other)) == want


def test_square_rejects_a_fixed_row_shortcut():
    grid, _ = f.main.prior_grid()
    rows = []
    for g in grid:
        upper = g["row"] == "upper"
        addressed = g["ask"] == 2
        token = g["second"] if upper or addressed else f.main.OTHER[g["second"]]
        mark = f.MARK[token]
        r = dict(
            form="lower" if g["word"] == 12143 else "title",
            sep=f.main.panel.LABELS[g["separator"]],
            first_mention=token,
            d="1" if upper or addressed else "-1",
            tied=0,
            rank=1,
            mass=0.5,
        )
        rows.append(dict(g, r=r, ending="eos", initial=mark, surface=token))
    all_squares = f.squares(rows)
    for sep in f.main.SEPS:
        stats = f.compare_squares([x for x in all_squares if x["sep"] == sep])
        assert stats["Q1"]["pattern"] == {"upper": 32}
        assert stats["Q2"]["pattern"] == {"addressed": 32}
        assert stats["all"]["0->1"] == 32
        assert stats["Q1"]["strict_h"] == 0 and stats["Q2"]["strict_h"] == 32
        assert stats["Q2"]["backgrounds_with_both"] == 16
    with pytest.raises(ValueError, match="four corners"):
        f.squares(rows[:-1])
    mixed = copy.deepcopy(rows)
    mixed[0]["memory"] = "different"
    with pytest.raises(ValueError, match="address and content"):
        f.squares(mixed)
