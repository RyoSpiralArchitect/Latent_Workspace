"""Native CPU sentinels for transport, graph restoration and closed replay."""

import copy
import os
from collections import Counter
from pathlib import Path

import pytest
import read_v27_station_relay as reader
import run_v27_station_relay as run
import torch
import v27_station_relay_probe as p
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import generate, tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


def material():
    path = Path(os.environ["V27_TOKENIZER"])
    tok = run.base.pilot.form.tokenizer(path)
    inputs = run.parent(Path(os.environ["RELAY_PROMPTS"]), tok)
    return tok, inputs


def test_grid_and_lineage():
    tok, raw = material()
    need_ids = {tok.id_to_token(i) for i in p.IDS.values()}
    assert all("▁" + x in need_ids for x in set(p.IDS) - {"eos", "."})
    assert tok.id_to_token(p.IDS["."]) == "."
    assert p.IDS["eos"] == 2
    ops = list(p.operations())
    assert run.lineage()["planned"] == 12480 == len(ops) * 80
    assert len(set(ops)) == len(ops) == 156
    assert Counter(op[0] for op in ops) == dict(
        clean=4, self=24, memory=24, query=24, end=24, ask_end=24, ask_rest=24, service=4, facts=4
    )
    for _, block in run.groups(raw):
        for name, d, r, j in ops:
            if name.startswith("ask"):
                assert block[r]["memory_ids"] == block[j]["memory_ids"]
                assert block[r]["query_ids"] != block[j]["query_ids"]
            elif name not in ("clean", "self"):
                assert block[r]["query_ids"] == block[j]["query_ids"]
                assert block[r]["memory_ids"] != block[j]["memory_ids"]
            assert (name, d, j, r) in ops
    with pytest.raises(ValueError):
        run.validate(raw[:3] + [raw[5]])
    with pytest.raises(ValueError):
        run.validate([raw[i] for i in (1, 0, 3, 2)])


def test_replace_is_nonmutating_and_exact():
    x = torch.arange(70).reshape(1, 70, 1)
    y = x + 110
    for site, (i, j) in p.SITE.items():
        z = p.replace(x, x.clone(), y, site)
        assert z.data_ptr() != x.data_ptr()
        assert (z != x).nonzero()[:, 1].tolist() == list(range(i, j))
        assert torch.equal(z[:, i:j], y[:, i:j])
        with pytest.raises(ValueError, match="recipient"):
            p.replace(x, y, y, site)


@pytest.fixture(scope="module")
def session():
    tok, raw = material()
    route, block = next(run.groups(raw))
    torch.manual_seed(718)
    torch.set_num_threads(1)
    cfg = MistralConfig(
        vocab_size=32768,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=32,
        num_attention_heads=2,
        num_key_value_heads=1,
        max_position_embeddings=128,
    )
    cfg._attn_implementation = "eager"
    graph = (
        NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4)
        .to(torch.bfloat16)
        .eval()
        .requires_grad_(False)
    )
    phases = []
    with torch.inference_mode():
        for r in block:
            q, m = r["query_ids"], r["memory_ids"]
            r["expected"] = p.scores(graph(**tensor_batch(q, m, "cpu")).logits[0, -1])["sha256"]
            r.update(generate(graph, q, m, guard=lambda i: None, **run.base.pilot.POLICY))
        rows = list(p.capture(graph, (route, block), 0, phases.append))
        for row in rows:
            row.update(run.base.pilot.g.output_tokens(tok, row, 24))
        assert all(not m._forward_hooks and not m._forward_pre_hooks for m in graph.modules())
        orig = graph(**tensor_batch(block[0]["query_ids"], block[0]["memory_ids"], "cpu"))
        assert p.scores(orig.logits[0, -1]) == rows[0]["decision"]
    return tok, block, rows, phases


def test_actual_graph(session):
    _, block, rows, phases = session
    assert len(rows) == 156 and phases[0] == "generation:0:0"
    for k, row in enumerate(rows):
        assert row["index"] == k
        if not row["depth"]:
            assert row["lens"][32] == row["decision"]
            assert row["token_ids"] == block[k]["token_ids"]


def test_every_phase_and_control(session):
    tok, block, rows, phases = session
    assert reader.verify_block(block, rows, 0, tok) == phases
    for idx, key, val in (
        (4, "after", "a" * 64),
        (0, "tail_ref", 18),
        (1, "recipient", "x"),
        (22, "kind", "other"),
        (2, "lens", []),
        (27, "text", "bad"),
        (13, "donor", None),
    ):
        altered = copy.deepcopy(rows)
        altered[idx][key] = val
        with pytest.raises(ValueError):
            reader.verify_block(block, altered, 0, tok)
    with pytest.raises(ValueError):
        reader.verify_block(block, rows[:-1], 0, tok)
