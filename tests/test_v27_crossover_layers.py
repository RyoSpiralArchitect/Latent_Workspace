"""Exercise the two real native graph paths on tiny Mistral; no 7B or generation."""

import pytest
import read_v27_crossover_layers as read
import run_v27_crossover_layers as run
import torch
from transformers import MistralConfig, MistralForCausalLM
from v27_crossover_lens import metrics, trace

from latent_workspace.native_evaluation import tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM

ALT = {
    "red": 7,
    "Red": 8,
    "blue": 9,
    "Blue": 10,
    "black": 11,
    "Black": 12,
    "green": 13,
    "Green": 14,
}


def tiny():
    cfg = MistralConfig(
        vocab_size=48,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=6,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
    )
    cfg._attn_implementation = "eager"
    torch.manual_seed(47)
    return NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4).eval().requires_grad_(False)


@pytest.mark.parametrize("memory", [[], [21, 22, 23, 24, 25], [25, 24, 23]])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_real_query_branch_transparent_and_endpoint_exact(memory, dtype):
    graph = tiny().to(dtype)
    q = [1, 2, 3, 4, 5]
    device = next(graph.parameters()).device
    guards = []
    with torch.inference_mode():
        actual = graph(**tensor_batch(q, memory, device)).logits[0, -1]
        expected = metrics(actual, ALT)
        z = trace(graph, q, memory, ALT, expected, guard=guards.append)
        plain = graph(**tensor_batch(q, memory, device)).logits[0, -1]
        assert torch.equal(actual, plain)
        m = graph.model.model
        h = m.embed_tokens(torch.tensor([q]))
        assert (
            z["curve"][0]["alternatives"]
            == metrics(graph.host.head(m.norm(h))[0, -1], ALT)["alternatives"]
        )
        query_at_cut = graph.host.to_cut(
            torch.tensor([q]), torch.ones(1, len(q), dtype=torch.long), 4
        )
        assert (
            z["curve"][4]["alternatives"]
            == metrics(graph.host.head(m.norm(query_at_cut))[0, -1], ALT)["alternatives"]
        )
    assert [(d["depth"]) for d in z["curve"]] == list(range(7)) and z["curve"][-1] == dict(
        depth=6, **expected
    )
    assert (
        len(z["events"]) == (12 if memory else 7)
        and z["native_forwards"] == 1
        and z["final_lens_equal_native"]
    )
    assert guards == ["native", "lens:0", "lens:4", "lens:5", "lens:6"]
    assert not any(layer._forward_hooks for layer in graph.model.model.layers)


def test_wrong_historical_endpoint_and_unexpected_calls_rejected():
    g = tiny()
    with torch.inference_mode(), pytest.raises(ValueError, match="historical"):
        trace(g, [1, 2, 3], [], ALT, {})
    assert not any(layer._forward_hooks for layer in g.model.model.layers)

    def abort(phase):
        raise RuntimeError("guard abort")

    with torch.inference_mode(), pytest.raises(RuntimeError, match="guard abort"):
        trace(g, [1, 2], [3, 4], ALT, {}, guard=abort)
    assert not g.model.model.embed_tokens._forward_hooks


def test_fixed_bank_and_crossed_labels():
    rows = run.bank()
    for p, c in zip(rows[::2], rows[1::2], strict=True):
        assert (
            p["gold"] == c["gold"] and p["neighbor"] == c["neighbor"] and p["record"] != c["record"]
        )
        assert p["inline"]["reply"].lower() == c["workspace"]["reply"].lower() == p["neighbor"]
        assert p["workspace"]["reply"].lower() == c["inline"]["reply"].lower() == p["gold"]


def test_independent_contrasts():
    x = {"red": 1.0, "Red": 4.0, "green": -1.0, "Green": 6.0}
    assert read.scores(x, "red", "green") == dict(
        binding=2.0, spelling=3.0, binding_bal=0.0, spelling_bal=5.0
    )
    a = read.scores({k: v + (2 if k.istitle() else 0) for k, v in x.items()}, "red", "green")
    assert a["binding_bal"] == 0 and a["spelling_bal"] == 7
    b = read.scores({k: v + (2 if k.lower() == "red" else 0) for k, v in x.items()}, "red", "green")
    assert b["binding_bal"] == 2 and b["spelling_bal"] == 5


@pytest.mark.parametrize(
    "curve,expected",
    [
        ([5.0, 5, 5, 5, 5], (None, None, None)),
        ([0.0, 1, 0, 1, 1, 1], (1, 3, 3)),
        ([0.0, -2, -2, -2, 3, 3, 3], (1, 1, 4)),
        ([3.0, 2, 2, 2, 3.2], (1, 1, None)),
        ([0.0, 1, -1, 1, -1], (1, None, None)),
        ([2.0, 1, 1, 1], (1, 1, 1)),
    ],
)
def test_onset_consecutive_direction_centering_and_missing(curve, expected):
    out = read.onset(curve)
    assert tuple(out[k] for k in ("first_nonzero", "first_three_either", "primary")) == expected


def test_scoring_rejects_missing_swapped_and_wrong_route():
    bank = run.bank()
    for data in ([], [{"id": r["id"], "route": k} for r in bank for k in reversed(run.ROUTES)]):
        with pytest.raises(ValueError, match="ordered"):
            read.analyze(bank, data)
    obs = [
        {
            "id": r["id"],
            "route": k,
            "pair": r["pair"],
            "join_sha256": r["join_sha256"],
            "native_forwards": 2,
            "final_lens_equal_native": True,
            "historical_endpoint_equal": True,
            "endpoint": r[k]["endpoint"],
            "final_native_bytes_sha256": "f" * 64,
        }
        for r in bank
        for k in run.ROUTES
    ]
    with pytest.raises(ValueError, match="lineage"):
        read.analyze(bank, obs)


def test_tally_keeps_censoring_and_paired_order():
    def item(b, s):
        return {
            "onsets": {"delta": {"1.0": {"binding": {"primary": b}, "spelling": {"primary": s}}}}
        }

    rows = [item(*p) for p in ((3, 7), (6, 1), (4, 4), (3, None), (None, 5), (None, None))]
    out = read.tally(rows, "delta", 1.0)
    assert set(out["counts"].values()) == {1} and out["comparable"] == 3


def test_full_panel_replay_nulls_and_wrong_memory_branch_rejected():
    data = run.bank()
    obs = []
    for r in data:
        for route in run.ROUTES:
            b = r[route]
            n = len(b["query_ids"])
            m = len(b["memory_ids"])
            d = b["endpoint"]
            events = (
                [[i, "query", n] for i in range(5)]
                + [[i, "memory", m] for i in range(5)]
                + [[i, "packed", n + m] for i in range(5, 33)]
                if m
                else [[i, "inline", n] for i in range(33)]
            )
            obs.append(
                dict(
                    id=r["id"],
                    route=route,
                    pair=r["pair"],
                    join_sha256=r["join_sha256"],
                    endpoint=d,
                    events=events,
                    curve=[dict(depth=i, **d) for i in range(33)],
                    native_forwards=1,
                    final_lens_equal_native=True,
                    historical_endpoint_equal=True,
                    final_native_bytes_sha256="a" * 64,
                )
            )
    rep = read.analyze(data, obs)
    assert rep["counts"]["all"]["delta"]["1.0"]["primary"]["counts"]["neither"] == 14
    assert rep["counts"]["pairs"]["pair"]["1.0"]["balanced"]["counts"]["neither"] == 7
    obs[1]["events"][5][1] = "query"
    with pytest.raises(ValueError, match="observed modules"):
        read.analyze(data, obs)
