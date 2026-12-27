"""Checks for the post hoc tables; read the existing FT03 records only."""

import gzip
import json
import sys
from collections import Counter
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import paired_readout as post  # noqa: E402


@pytest.fixture
def inputs():
    bank = list(map(json.loads, post.BANK.read_bytes().splitlines()))
    cells = json.loads(gzip.decompress((HERE / "CELLS.json.gz").read_bytes()))
    return cells, bank


def test_reproduces_portable_report_and_windows(inputs):
    table = post.report()
    assert table == json.loads(post.REPORT.read_bytes())
    rows = list(post.joined(*inputs))
    assert len(table["strict_crossovers"]) == 4
    assert len(table["positions"]) == 8
    for metric in ("first", "literal_eos"):
        whole = post.tally(rows)[metric]
        for dimension in ("positions", "clusters", "roles", "alias_shapes"):
            for name in (*post.OUTCOMES, "n"):
                assert sum(g[metric][name] for g in table[dimension].values()) == whole[name]
    counts = table["layout0_to_layout1"]
    assert sum(sum(row.values()) for row in counts.values()) == 128
    assert counts["W_only"]["I_only"] == counts["I_only"]["W_only"] == 2
    assert table["fixed_dev"]["W/boolq"]["higher"] == 85


def test_order_robustness_by_competing_word_collision(inputs):
    """Reproduce the two 64-pair strata in READOUT without splitting a pair."""
    counts = Counter()
    for left, right in post.twin_rows(post.joined(*inputs)):
        collision = left[0]["shared_wrong"]
        for i, arm in enumerate(post.ARMS):
            for item in (left[i], right[i]):
                assert item["shared_wrong"] is collision
                assert ("NO" in item["cell_shape"]) == collision
            counts[arm, collision, left[i]["first"] + right[i]["first"]] += 1
    for key, expected in {
        ("I", True): (54, 7, 3),
        ("W", True): (33, 26, 5),
        ("I", False): (57, 6, 1),
        ("W", False): (51, 11, 2),
    }.items():
        assert tuple(counts[*key, n] for n in (2, 1, 0)) == expected


@pytest.mark.parametrize("attack", ["permuted", "duplicate", "moved", "flag", "wrong_join"])
def test_rejects_misaligned_rows(inputs, attack):
    cells, bank = inputs
    right = cells["W"]["rows"]
    if attack == "permuted":
        right[0], right[1] = right[1], right[0]
    elif attack == "duplicate":
        bank[-1] = bank[0]
    elif attack == "moved":
        right[4]["physical"][0] ^= 1
    elif attack == "flag":
        right[0]["first"] = int(right[0]["first"])
    elif attack == "wrong_join":
        bank[4]["record"] = bank[0]["record"]
    with pytest.raises(ValueError):
        post.order_swaps(list(post.joined(cells, bank)))


def test_save_observation_and_allocators_remain_distinct():
    raw = json.loads(gzip.decompress((HERE / "TRAINING_RECEIPTS.json.gz").read_bytes()))
    host = json.loads((HERE / "TRAINING_HOST.json").read_bytes())
    replay = json.loads((HERE / "TRAINING_REPLAY.json").read_bytes())
    assert host["terminal_sha256"] == replay["terminal_sha256"]
    for role, item in host["arms"].items():
        stats = replay["resources"][role]
        assert item["host_gpu_journal_pairs"] == stats["pairs"]
        assert (
            item["host_available_before_write_bytes"]
            == stats["snapshot_available"]["checkpoint_write"]
        )
        swaps = [
            json.loads(body)[side]["swap_free"]
            for name, body in raw.items()
            if name.startswith(f"raw/{role}/HOST_RETURN_")
            for side in ("before", "after")
        ]
        assert len(swaps) == item["return_boundary_samples"] == 2 * stats["pinned_host"]["calls"]
        assert min(swaps) == item["min_swap_free_at_return_bytes"]
        assert swaps.count(0) == item["zero_swap_free_at_return_samples"]
    receipt = host["arms"]["arm_W"]["external_save_observation"]
    assert receipt["status"] == "UNKNOWN" and receipt["min_swap_free_bytes"] is None
