"""CPU tests for TAIL01: prefix identity, real model and tamper rejection."""

import copy
import os
from pathlib import Path

import pytest
import read_v27_station_tail as reader
import run_v27_station_tail as run
import torch
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import generate
from latent_workspace.native_memory import NativeMemoryCausalLM


def panel():
    tok = run.pilot.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, run.parent(Path(os.environ["RELAY_PROMPTS"]), tok)


def test_square():
    tok, rows = panel()
    points = set()
    for _, pair in run.groups(rows):
        ids = run.prefix_ids(pair)
        q, m = pair[0]["query_ids"], pair[0]["memory_ids"]
        side = 0 if q[26] == m[27] else 1
        words = [m[29 + 8 * side], m[31 + 8 * side]]
        assert list(ids[::2]) == words
        for i in (0, 2):
            assert tok.decode([ids[i + 1]]) == tok.decode([ids[i]]).title()
        for x, k in run.cells(pair):
            points.add((x["key"], k))
    assert len(points) == run.lineage()["planned"] == 1280
    assert sum((x["key"], x["token_ids"][0]) in points for x in rows) == 320
    with pytest.raises(ValueError, match="ordinal"):
        run.prefix_ids([rows[0], rows[0]])
    with pytest.raises(ValueError, match="ordinal"):
        run.prefix_ids([rows[0], rows[3]])
    altered = copy.deepcopy(rows[:2])
    altered[1]["query_ids"][25] = 1
    with pytest.raises(ValueError, match="ordinal"):
        run.prefix_ids(altered)


@pytest.fixture(scope="module")
def trace():
    tok, rows = panel()
    group = next(run.groups(rows))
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
        results = list(run.capture(graph, group, 0, phases.append))
        assert not graph._forward_hooks and not graph._forward_pre_hooks
        for k, ((row, forced), x) in enumerate(zip(run.cells(group[1]), results, strict=True)):
            x.update(run.pilot.g.output_tokens(tok, x, 24))
            expected = generate(
                graph,
                row["query_ids"] + [forced],
                row["memory_ids"],
                guard=lambda s: None,
                **(run.pilot.POLICY | {"cap": 23}),
            )
            assert x["token_ids"] == [forced] + expected["token_ids"]
            assert x["stop_reason"] == expected["stop_reason"]
            reader.check(x, row["key"], forced, k, tok)
    return tok, results, phases


def test_unpatched_native_tail(trace):
    _, results, phases = trace
    assert len(results) == 8
    assert phases == [
        f"generation:{i}:{j}" for i, x in enumerate(results) for j in range(1, len(x["token_ids"]))
    ]
    assert all(
        len(x["token_ids"]) <= 24 and x["first"]["argmax_id"] == x["token_ids"][1] for x in results
    )


def test_reject_tamper(trace):
    tok, results, _ = trace
    orig = results[0]
    for key, value in (
        ("forced", 2),
        ("text", "?"),
        ("route", "inline"),
        ("key", ""),
        ("index", 1),
        ("token_ids", orig["token_ids"][1:]),
    ):
        with pytest.raises(ValueError):
            reader.check(dict(orig, **{key: value}), orig["key"], orig["forced"], 0, tok)
    rec = copy.deepcopy(orig)
    rec["tail"][0]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="unrestricted"):
        reader.check(rec, orig["key"], orig["forced"], 0, tok)
    with pytest.raises(ValueError, match="support"):
        reader.replay(panel()[1], results, tok)
