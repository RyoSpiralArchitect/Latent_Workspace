"""No original calls. Check the two views and compare against untouched tiny native generation."""

import copy
import os
from pathlib import Path

import numpy as np
import prepare_v27_booth_original as export
import pytest
import read_v27_booth_original as read
import run_v27_booth_original as run
import score_v27_booth_original as scoring
import torch
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import generate, tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    source = Path(os.environ["V27_TOKENIZER"])
    root = tmp_path_factory.mktemp("booth").resolve() / "grid"
    info = export.export(source, root)
    assert info["inputs"] == 10240 and info["lock"] == run.PIN
    tok = run.pilot.form.tokenizer(source)
    return root / "prompts", tok, run.parent(root / "prompts", tok)


@pytest.fixture(scope="module")
def labels():
    return scoring.panel.material(Path(os.environ["V27_TOKENIZER"]))[1]


def test_position_sentinel_and_stratum(labels):
    records = {k: text for k, text, _ in scoring.panel.displays()}
    scored = {}
    for idx, lab in labels.items():
        k, q, route = idx
        same = q[0] != "composed" or (
            scoring.score.same_row(records[k], lab["question"]) == lab["answer"]
        )
        scored[idx] = dict(
            route=route,
            question_id=q,
            key=lab["key"],
            ties=1,
            token_ids=[100, 2],
            stop="eos",
            immediate_eos=True,
            origin="target" if same else "other_same",
            **dict.fromkeys(scoring.BINARY, same),
        )
    views, eligible, edits = scoring.decisions(labels, scored)
    assert len(eligible) == 256 and all(x["controls_24"] == "right" for x in eligible)
    assert len(edits) == 256 * 4 * 2 * 2
    for route in run.ROUTES:
        original = views[route]["composed"]["edits"]["bare"]
        assert original["joint"] == {"right": 128, "wrong": 128}
        assert original["both_assignments"] == {"wrong": 128}
        assert views[route]["direct"]["edits"]["bare"]["joint"] == {"right": 256}
    for idx, outcome in scored.items():
        if idx[1][0] == "link":
            outcome["bare"] = False
            break
    assert sum(r["controls_24"] == "wrong" for r in scoring.decisions(labels, scored)[1]) == 1
    scored.pop(idx)
    with pytest.raises(ValueError, match="all questions"):
        scoring.decisions(labels, scored)


def test_prompts_only(panel, tmp_path):
    folder, tok, tasks = panel
    assert [row["route"] for row in tasks] == ["inline"] * 5120 + ["workspace"] * 5120
    assert all(set(row) == {"route", "query_ids", "memory_ids", "key"} for row in tasks)
    assert len({row["key"] for row in tasks}) == run.COUNT == 10240
    with pytest.raises(ValueError, match="complete cohort"):
        read.replay(tasks, [], tok)
    (tmp_path / "inline.jsonl").write_bytes((folder / "workspace.jsonl").read_bytes())
    with pytest.raises(ValueError, match="prompt pin"):
        run.parent(tmp_path.resolve(), tok)
    (tmp_path / "inline.jsonl").write_bytes((folder / "inline.jsonl").read_bytes() + b"{}\n")
    with pytest.raises(ValueError, match="prompt pin"):
        run.parent(tmp_path.resolve(), tok)


@pytest.fixture(scope="module")
def tiny():
    torch.set_num_threads(1)
    torch.manual_seed(47)
    cfg = MistralConfig(
        vocab_size=32768,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=6,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
        use_cache=False,
    )
    cfg._attn_implementation = "eager"
    net = NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4)
    return net.to(torch.bfloat16).eval().requires_grad_(False)


@pytest.mark.parametrize("n", [0, 5119, 5120, 10239])
def test_natural_path_and_rejections(panel, tiny, n, labels):
    _, tok, tasks = panel
    row = tasks[n]
    q, m = row["query_ids"], row["memory_ids"]
    guards = []
    with torch.inference_mode():
        raw = generate(tiny, q, m, guard=lambda _: None, **run.pilot.POLICY)
        (actual,) = run.capture(tiny, next(run.groups([row])), n, guards.append)
        assert not tiny._forward_hooks
        assert raw["token_ids"] == actual["token_ids"]
        assert len(actual["path"]) == raw["generated_tokens"]
        assert raw["stop_reason"] == actual["stop_reason"]
        for j, step in enumerate(actual["path"]):
            batch = tensor_batch(q + raw["token_ids"][:j], m, torch.device("cpu"))
            v = tiny(**batch).logits[0, -1].float().numpy()
            assert step["chosen"] == int(v.argmax())
            assert step["ties"] == int((v == v.max()).sum())
            assert step["vector_sha256"] == run.sha(v.astype("<f4").tobytes())
            if j == 0:
                assert np.array_equal(read.pilot.vector(actual["first"]), v)
    actual.update(run.pilot.g.output_tokens(tok, raw, 24))
    assert guards == read.validate(row, actual, n, tok)
    idx = next(k for k, lab in labels.items() if lab["key"] == row["key"])
    scored = scoring.project(tok, idx, labels, actual)
    assert scored["route"] == row["route"] and scored["key"] == row["key"]
    assert scored["winner_set"][0] == raw["token_ids"][0]
    assert len(scored["winner_set"]) == actual["first"]["top_ties"]
    assert scored["stop"] == ("cap" if raw["stop_reason"] == "length" else "eos")
    assert scored["text"] == actual["text"]
    assert len(scored["logits"]) == (4 if idx[1][0] == "link" else 8)
    for change in (
        {"key": tasks[n - 1]["key"]},
        {"route": "other"},
        {"path": actual["path"][:-1]},
        {"text": "false"},
        {"stop_reason": "invalid"},
        {"index": False},
        {"token_ids": [True, 2]},
        {"first": actual["first"] | {"top_ties": 0}},
    ):
        with pytest.raises(ValueError):
            read.validate(row, actual | change, n, tok)
    for change in (
        {"prefix": "0" * 64},
        {"chosen": -1},
        {"ties": True},
        {"peak": float("nan")},
        {"eos": float("inf")},
        {"vector_sha256": "invalid"},
    ):
        corrupted = copy.deepcopy(actual)
        corrupted["path"][-1].update(change)
        with pytest.raises(ValueError, match="trajectory"):
            read.validate(row, corrupted, n, tok)
    tiny.model.config.use_cache = True
    try:
        with torch.inference_mode(), pytest.raises(ValueError, match="cache"):
            list(run.capture(tiny, next(run.groups([row])), n, guards.append))
    finally:
        tiny.model.config.use_cache = False
    assert not tiny._forward_hooks
