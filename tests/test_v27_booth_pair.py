"""FT03 identity, inference-only restoration and the one-way two-body gate."""

import copy
import gzip
import json
from pathlib import Path

import pytest
import run_v27_booth_pair as run
import torch
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_audit import tree_hash
from latent_workspace.native_memory import NativeMemoryCausalLM

RECORDS = run.ROOT / "provenance/engineering/v27_x2_ft03_20261227"
BOOTH = run.ROOT / "provenance/engineering/v27_booth01_original_20261226"


@pytest.mark.parametrize("arm", run.ROLES)
def test_record_identity(tmp_path, arm, monkeypatch):
    end = run.read(BOOTH / "FINISHED.json")
    assert run.digest(BOOTH / "FINISHED.json") == run.REFERENCE
    assert all(v == end[k] for k, v in run.booth.lineage().items())
    audit = run.read(RECORDS / "TRAINING_VERIFICATION.json")
    archive = json.loads(gzip.decompress((RECORDS / "TRAINING_RECEIPTS.json.gz").read_bytes()))
    root = tmp_path.resolve()
    for name, value in archive.items():
        if name in ("raw/FINISHED.json", "training/FINISHED.json") or (
            name.startswith(f"raw/arm_{arm}/")
            and Path(name).name.startswith(("CHECKPOINT_", "STATE_", "CURSORS_", "CONTEXT."))
        ):
            file = root / name
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(value)
    monkeypatch.setattr(run, "FT", root)
    rec, _, state, cur = run.metadata(arm)
    assert rec == {
        k: v for k, v in audit["bodies"][rec["path"]].items() if k != "save_receipt_sha256"
    }
    assert state["native"] == run.NATIVE[arm] and len(cur["X"]) == len(state["history"]) == 32
    monkeypatch.setitem(run.NATIVE, arm, run.NATIVE["I" if arm == "W" else "W"])
    with pytest.raises(ValueError, match="step 32"):
        run.metadata(arm)
    (root / f"raw/arm_{arm}/CONTEXT.json").write_text("{}")
    with pytest.raises(ValueError, match="training record"):
        run.metadata(arm)


@pytest.fixture()
def pair():
    torch.manual_seed(47)
    cfg = MistralConfig(
        vocab_size=128,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=5,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
        use_cache=False,
    )
    cfg._attn_implementation = "eager"
    graph = (
        NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4)
        .to(torch.bfloat16)
        .eval()
        .requires_grad_(False)
    )
    model = graph.model
    named = dict(model.named_parameters())
    payload = dict(
        masters={k: v.float().clone() for k, v in named.items()},
        buffers=copy.deepcopy(dict(model.named_buffers(remove_duplicate=False))),
        execution=dict(graph=graph.contract()),
        native_sha256=tree_hash(model.state_dict()),
        aliases={k: k for k in named},
        schema={
            k: dict(shape=list(v.shape), stride=list(v.stride()), dtype=str(v.dtype))
            for k, v in named.items()
        },
    )
    next(model.parameters()).zero_()
    return graph, payload


def test_restore_no_optimizer(pair):
    graph, payload = pair
    assert tree_hash(graph.model.state_dict()) != payload["native_sha256"]
    assert run.apply_masters(graph, payload) == payload["native_sha256"]
    assert all(not x.requires_grad and x.grad is None for x in graph.parameters())


@pytest.mark.parametrize("kind", ["dtype", "missing", "graph", "alias", "byte", "mode"])
def test_bad_restore(pair, kind):
    graph, payload = pair
    name = next(iter(payload["masters"]))
    if kind == "dtype":
        payload["masters"][name] = payload["masters"][name].half()
    if kind == "missing":
        del payload["masters"][name]
    if kind == "graph":
        payload["execution"]["graph"] = {}
    if kind == "alias":
        payload["aliases"][name] = "missing"
    if kind == "byte":
        payload["masters"][name].fill_(1)
    if kind == "mode":
        graph.train()
    with pytest.raises(ValueError):
        run.apply_masters(graph, payload)


def test_no_retry_or_fallthrough(monkeypatch, tmp_path):
    op = tmp_path.resolve()
    monkeypatch.setattr(run, "OUT", op / "trial")
    monkeypatch.setattr(run, "OP", op)
    monkeypatch.delenv("CUDA_VISIBLE_DEVICES", raising=False)
    for k in ("PREFLIGHT.json", "PREIMPORT.json"):
        (op / k).write_text("{}")
    issued = []

    def fail(cmd, **kwargs):
        issued.append(cmd)
        if len(issued) > 1:
            raise RuntimeError("interruption")

    monkeypatch.setattr(run.subprocess, "run", fail)
    with pytest.raises(RuntimeError):
        run.launch("test")
    assert issued[-1][-3] == "I"
    assert run.read(run.OUT / "FAILED.json")["closed"] == {}
    with pytest.raises(ValueError):
        run.launch("test")
    assert len(issued) == 2 and not (run.OUT / "FINISHED.json").exists()
