"""Paired synthetic owner microbenchmark, not the 7B run or a quality test."""

# ruff: noqa: E402 -- isolate imports to the selected source tree under -I.
from __future__ import annotations

import gc
import hashlib
import importlib.util
import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(Path(__file__).resolve().parent)]

import run_native_7b_canary as classic
import torch
import v27_x2_host as host
from measure_cuda import admit_cuda, check
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace import native_audit, native_owner
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.optimizer_state import require, tree_hash

BASE = "d3fe0506d0eec110420b8a086c67284c00cc9cd8"
OWNER = "8f7e7592e78d9bd5f9fa4bd6440c67a0dbda12ce809628c463b5372cba2f7326"
POOL = "424bbe5e7eb267ce49a5d8f98e617ee16a5a4baf7110e6e5ae7dea8181e1c3ef"
MIB = 1 << 20
GROUP = 4 * MIB
PLAN = [(f"fixture/{i}", 10) for i in range(3)]


def frozen(root, path, pin, name):
    source = root / path
    require(hashlib.sha256(source.read_bytes()).hexdigest() == pin, "Baseline hash")
    spec = importlib.util.spec_from_file_location(name, source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def setup(engine, device):
    torch.manual_seed(2727)
    cfg = MistralConfig(
        hidden_size=512,
        intermediate_size=1536,
        num_hidden_layers=6,
        num_attention_heads=8,
        head_dim=64,
        num_key_value_heads=4,
        vocab_size=256,
        max_position_embeddings=128,
        attention_dropout=0.0,
        pad_token_id=0,
        sliding_window=None,
        use_cache=False,
    )
    cfg._attn_implementation = "eager"
    model = MistralForCausalLM(cfg).to(device=device, dtype=torch.bfloat16).train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    graph = NativeMemoryCausalLM(model, cut=3)
    rows = []
    for i in range(len(PLAN)):
        ids = torch.arange(32, device=device).unsqueeze(0) + 4 + i
        labels = ids.clone()
        labels[:, :-10] = -100
        row = dict(input_ids=ids, attention_mask=torch.ones_like(ids), labels=labels)
        if i != 0:
            memory = ids[:, :12].contiguous() + 40
            row.update(memory_ids=memory, memory_mask=torch.ones_like(memory))
        rows.append(row)
    contract = dict(
        source_commit=BASE,
        original_base_sha256=tree_hash(model.state_dict()),
        data_sha256=tree_hash(rows),
        objective="query_only_token_weighted_causal_nll",
    )
    owner = engine.NativeFullUpdateOwner(
        graph,
        config=engine.NativeOptimizerConfig(learning_rate=1e-3, max_grad_norm=0.1),
        run_contract=contract,
    )
    require(native_audit._parallel(owner.masters), "Must exercise two-lane CPU path")
    return owner, rows


def sample(mode, original, old_host, device):
    import random

    import numpy as np

    prior = mode == "reference"
    cuda = device == "cuda"
    gc.collect()
    if cuda:
        check()
        torch.cuda.synchronize()
        torch.accelerator.memory.empty_host_cache()
        torch.cuda.reset_peak_memory_stats()
    random.seed(27)
    np.random.seed(27)
    owner, batches = setup(original if prior else native_owner, device)
    audit = classic if prior else native_audit
    encode = tree_hash if prior else native_audit.tree_hash
    proof = {"initial": tree_hash(audit.fingerprint(owner))}
    seconds = {}
    drains = []
    for key, checking in (("checks", True), ("training_shape", False)):
        if cuda:
            torch.cuda.synchronize()
        started = time.monotonic()
        owner.begin_window(PLAN)
        receipts = []
        for (k, _), batch in zip(PLAN, batches, strict=True):
            record = owner.accumulate(k, batch)
            if checking:
                record["accumulated_gradient_sha256"] = encode(
                    {s.name: owner.window._buffers[id(s.parameter)] for s in owner.window._specs}
                )
            receipts.append(record)
        if cuda:
            torch.cuda.synchronize()
        split = time.monotonic()
        callback = None
        events = []
        if cuda:
            if prior:
                callback = old_host.ReturnIdle(
                    old_host.CudaPool(device), 24 << 30, events.append, bf16=True
                )
            else:
                callback = host.GroupedReturn(
                    host.CudaPool(device), 24 << 30, events.append, group_bytes=GROUP
                )
        result = owner.step(host_boundary=callback)
        updated = time.monotonic()
        state = audit.fingerprint(owner)
        if cuda:
            torch.cuda.synchronize()
        end = time.monotonic()
        seconds[key] = dict(
            rows=split - started,
            update=updated - split,
            fingerprint=end - updated,
            total=end - started,
        )

        if cuda:
            require(
                callback.index == 2 and (len(events) == 2 if prior else len(events) > 2),
                "Host returns",
            )
        drains.append(len(events))
        require(any(c["native_changed_elements"] for c in result["changes"]), "No visible change")
        proof[key] = dict(
            rows=tree_hash(receipts),
            step=tree_hash(result),
            state=tree_hash(state),
            payload=tree_hash(owner.payload()),
        )
    return dict(
        mode=mode,
        seconds=seconds,
        proof=proof,
        drains=drains,
        parameters=sum(p.numel() for p in owner.masters.values()),
        peak_reserved=torch.cuda.max_memory_reserved() if cuda else None,
    )


def main():
    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    device = os.environ["LTWS_TEST_DEVICE"]
    require(device in ("cpu", "cuda"), "Fixture device")
    cuda = device == "cuda"
    if not cuda:
        require(os.environ["CUDA_VISIBLE_DEVICES"] == "", "CPU mask")
        torch.backends.mkldnn.enabled = False
    ref = Path(os.environ["LTWS_X2_BASELINE_ROOT"]).resolve()

    def head(path):
        require(
            not subprocess.check_output(["git", "status", "--porcelain"], cwd=path),
            "Use clean checkouts",
        )
        return subprocess.check_output(["git", "rev-parse", "HEAD"], text=True, cwd=path).strip()

    require(head(ref) == BASE, "Reference checkout")
    src = head(ROOT)
    changed = subprocess.check_output(
        ["git", "diff", "--name-only", BASE, src, "--", "src", "scripts/run_native_7b_canary.py"],
        text=True,
        cwd=ROOT,
    ).splitlines()
    require(
        changed == ["src/latent_workspace/native_audit.py", "src/latent_workspace/native_owner.py"],
        "Shared dependencies must match",
    )
    original = frozen(
        ref, "src/latent_workspace/native_owner.py", OWNER, "latent_workspace._reference_owner"
    )
    old_host = frozen(ref, "scripts/v27_x2_host.py", POOL, "_reference_host")
    admission = admit_cuda() if cuda else None
    order = ("reference", "candidate")
    samples = []
    for i in range(7 if cuda else 2):
        for mode in order if i % 2 == 0 else order[::-1]:
            result = sample(mode, original, old_host, device)
            if samples:
                require(
                    samples[0]["proof"] == result["proof"], "Nonidentical receipts, state or RNG"
                )
            samples.append(result)

    if cuda:
        check()
        require(max(s["peak_reserved"] for s in samples) <= 4 << 30, "Fixture cap")
    else:
        require(not torch.cuda.is_initialized(), "CPU must not initialize CUDA")
    median = {
        mode: {
            k: {
                col: statistics.median(
                    s["seconds"][k][col] for s in samples[2:] if s["mode"] == mode
                )
                for col in ("rows", "update", "fingerprint", "total")
            }
            for k in ("checks", "training_shape")
        }
        for mode in order
    }
    print(
        json.dumps(
            dict(
                scope="Random Mistral, two synthetic CE steps. No original weights or task score.",
                reference=BASE,
                source=src,
                device=device,
                torch=torch.__version__,
                admission=admission,
                warmups=2,
                samples=samples,
                median=median,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
