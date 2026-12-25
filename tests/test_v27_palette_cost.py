"""Exact conditional loss vs observed word behavior."""

import json
import math
import os
from collections import Counter
from pathlib import Path

import pytest
import v27_ft_bridge as bridge

from latent_workspace.palette_cost import split

SCORES = dict(zip(bridge.PALETTE, [0.0, 2.0, 1.0, 3.0, -2.0, -3.0, 0.125, 7.0], strict=True))


@pytest.mark.parametrize("alternate", ["east", "north", "south"])
def test_canonical_conditional_loss(alternate):
    z = sum(math.exp(x) for x in SCORES.values()) + 5
    cost = math.log(z) - SCORES["north"]
    u = split(SCORES, "north", "east", alternate, full_nll=cost)
    assert sum(
        u[k] for k in ("case", "choice", "rest_of_palette", "outside_palette")
    ) == pytest.approx(cost)
    assert u["outside_palette"] == pytest.approx(math.log(z / (z - 5)))
    assert sum(u["palette_mass"].values()) == pytest.approx(1)
    assert u["roles"]["north"] == "target"
    assert (u["roles"]["east"] == "shared_wrong") == (alternate == "east")
    assert (u["alternate_gap"] is None) == (alternate == "north")
    if alternate == "south":
        assert u["roles"]["south"] == "alternate_only"
    t = split({k: v + 25 for k, v in SCORES.items()}, "north", "east", alternate)
    assert t["outside_palette"] is None
    assert t["palette_mass"] == pytest.approx(u["palette_mass"])


@pytest.mark.parametrize("change", ["missing", "nonfinite", "duplicate", "too_small"])
def test_missing_or_impossible(change):
    z = dict(SCORES)
    if change == "missing":
        del z["West"]
    if change == "nonfinite":
        z["north"] = float("nan")
    with pytest.raises(ValueError):
        split(
            z,
            "north",
            "north" if change == "duplicate" else "east",
            "south",
            full_nll=0 if change == "too_small" else None,
        )


def test_palette_cannot_borrow_an_alternate_from_another_bank(monkeypatch):
    tok = Path(os.environ["V27_TOKENIZER"]) if "V27_TOKENIZER" in os.environ else None
    books = {}
    for material in ("x1", "x2"):
        source = bridge.training_bank(material)
        if tok is None:
            # Exercise the committed rows even on machines without the optional tokenizer.
            raw = list(map(json.loads, (source.HERE / "X.jsonl").read_bytes().splitlines()))
            source.validate(raw)
            groups = [raw[i : i + 8] for i in range(0, 256, 8)]
            monkeypatch.setattr(source, "verify", lambda _, g=groups: g)
        books[material] = bridge.PaletteBook(tok, material)
    for material in ("x1", "x2"):
        book = books[material]
        foreign = books["x2" if material == "x1" else "x1"]
        rows = bridge.training_bank(material).verify(tok)
        opts = bridge.alternatives(rows)
        bank = bridge.bind([[("legacy", 1)]] * 32, rows)["workspace"]
        counts = Counter()
        for i, w in enumerate(rows):
            for row in w:
                key = row["key"]
                g, n, a = bridge._palette_roles(book, bank, i, key, opts[key], 32768)
                counts[n == a] += 1
                assert g != a
        assert counts[True] == (64 if material == "x1" else 128)
        with pytest.raises(TypeError):
            book.table["workspace", key] = ()
        with pytest.raises(ValueError):
            bridge._palette_roles(book, bank, i, key, opts[key][::-1], 32768)
        gold, title, adjacent, adjacent_title = opts[key]
        with pytest.raises(ValueError, match="alternatives"):
            bridge._palette_roles(
                book, bank, i, key, (gold, adjacent, title, adjacent_title), 32768
            )
        with pytest.raises(ValueError):
            bridge._palette_roles(dict(book.table), bank, i, key, opts[key], 32768)
        with pytest.raises(ValueError):
            bridge._palette_roles(foreign, bank, i, key, opts[key], 32768)


def test_literal_scratch_seed_covers_all_checkpoint_streams():
    import random

    import numpy as np
    import torch
    import v27_literal_x_scratch as scratch

    from latent_workspace.optimizer_state import restore_rng, rng_state

    initial = rng_state()
    try:
        results = []
        for seed in (11, 59):
            random.seed(seed)
            np.random.seed(seed)
            torch.manual_seed(seed)
            scratch.seed_host()
            results.append(scratch.state_digest({"rng": rng_state()}))
        assert results[0] == results[1]
    finally:
        restore_rng(initial)
