"""Scratch models only: the observer must not change either native route."""

import base64
import os
import zlib
from pathlib import Path

import numpy as np
import pytest
import read_v27_station_pilot as reader
import run_v27_binding_calibration as g
import torch
import v27_station_pilot as p
import v27_station_pilot_ceiling as ceiling
import v27_station_rectangle as st
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import generate, tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


def test_pilot_question_lookup_and_absolute_ordinals():
    limits, cells = ceiling.breakdown()
    assert limits == {"link": (64, 64), "direct": (80, 128), "composed": (80, 128)}
    assert len(cells) == 20 and all(len(v) == 16 for v in cells.values())


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    tok = Path(os.environ["V27_TOKENIZER"])
    data, _ = st.subset(*st.material(tok))
    folder = tmp_path_factory.mktemp("prompts").resolve()
    (folder / "rows.jsonl").write_bytes(data)
    t = st.tokenizer(tok)
    return t, p.parent(folder, t)


def test_only_frozen_opaque_queries(panel, tmp_path):
    tok, rows = panel
    assert [r["id"] for _, (r,) in p.groups(rows)] == [r["key"] for r in rows]
    assert len(rows) == p.COUNT == 640
    (tmp_path / "rows.jsonl").write_bytes(b"{}\n")
    with pytest.raises(ValueError, match="pilot prompts"):
        p.parent(tmp_path.resolve(), tok)
    for change in ({"answer": "tree"}, {"query_ids": [1, 3, 4]}, {"memory_ids": [12]}):
        with pytest.raises(ValueError):
            p.verify([rows[0] | change, *rows[1:]])
    with pytest.raises(ValueError):
        p.verify(rows[::-1])
    with pytest.raises(ValueError):
        p.verify([*rows, rows[0]])
    with pytest.raises(ValueError):
        reader.replay(rows, [], tok)


@pytest.mark.parametrize("route", ["inline", "workspace"])
@pytest.mark.parametrize("dtype", [torch.bfloat16, torch.float32])
def test_passive_full_prefix_and_verifier(panel, route, dtype):
    torch.set_num_threads(1)
    torch.manual_seed(2747)
    tok, rows = panel
    row = next(r for r in rows if r["route"] == route)
    cfg = MistralConfig(
        vocab_size=p.VOCAB,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=6,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
        use_cache=False,
    )
    cfg._attn_implementation = "eager"
    net = (
        NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4).to(dtype).eval().requires_grad_(False)
    )
    q, m = row["query_ids"], row["memory_ids"]
    phases = []
    with torch.inference_mode():
        clean = generate(net, q, m, guard=lambda _: None, **p.POLICY)
        v = net(**tensor_batch(q, m, torch.device("cpu"))).logits[0, -1].float().numpy()
        (wrapped,) = p.capture(net, next(p.groups([row])), 8, phases.append)
    assert not net._forward_hooks
    assert clean["token_ids"] == wrapped["token_ids"]
    assert clean["stop_reason"] == wrapped["stop_reason"]
    assert reader.vector(wrapped["first"]).tobytes() == v.astype("<f4").tobytes()
    wrapped.update(g.output_tokens(tok, wrapped, 24))
    assert phases == reader.validate(wrapped, row, 8, tok)
    assert len(phases) == len(wrapped["token_ids"])
    for change in (
        dict(index=9),
        dict(key="0"),
        dict(text="edited"),
        dict(route="unknown"),
        dict(token_ids=[True, 2]),
        dict(token_ids=[wrapped["token_ids"][0], 2, 2]),
        dict(first=wrapped["first"] | dict(sha256="0")),
        dict(stop_reason="truncated"),
    ):
        with pytest.raises(ValueError):
            reader.validate(wrapped | change, row, 8, tok)
    with torch.inference_mode(), pytest.raises(ValueError, match="route"):
        list(p.capture(net, ("wrong", [row]), 0, phases.append))


def test_ties_and_nonfinite():
    vec = np.zeros(p.VOCAB, dtype="<f4")
    vec[8] = vec[205] = 3

    def pack():
        data = vec.tobytes()
        return dict(
            native_dtype="torch.bfloat16",
            sha256=g.sha(data),
            vector=base64.b64encode(zlib.compress(data)).decode(),
            argmax_id=8,
            top_ties=2,
        )

    assert reader.vector(pack()).argmax() == 8
    for change in [dict(top_ties=1), dict(argmax_id=205), dict(native_dtype="torch.float64")]:
        with pytest.raises(ValueError):
            reader.vector(pack() | change)
    vec[8] = np.nan
    with pytest.raises(ValueError):
        reader.vector(pack())
