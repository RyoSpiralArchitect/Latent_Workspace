"""Read the pinned 7B tensor files without PyTorch, a model process or a CUDA context.

This predicts the two state identities from storage. It never replaces a
live post-load check or authorizes use of a different tensor order.
"""

import hashlib
import json
import math
import struct
from pathlib import Path

ROOT = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v27-x2-ft03-20261227"
)
REPO = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-workspace-ft-v12-calibrated-route/runs/v12/calibrated_route/model_cache/models--mistralai--Mistral-7B-Instruct-v0.3/snapshots/c170c708c41dac9275d15a8fff4eca08d52bab71"
)
STORE = Path("/home/ryospiralarchitect/model-weight-store/sha256")


def need(ok):
    if not ok:
        raise ValueError("Unexpected original model layout or bytes")


def names():
    yield "model.embed_tokens.weight"
    for layer in range(32):
        for suffix in (
            "self_attn.q_proj",
            "self_attn.k_proj",
            "self_attn.v_proj",
            "self_attn.o_proj",
            "mlp.gate_proj",
            "mlp.up_proj",
            "mlp.down_proj",
            "input_layernorm",
            "post_attention_layernorm",
        ):
            yield f"model.layers.{layer}.{suffix}.weight"
    yield "model.norm.weight"
    yield "lm_head.weight"


def digest(items, *, tree):
    h = hashlib.sha256()
    if tree:
        h.update(b"dict{")
    for key in sorted(items) if tree else names():
        path, pos, size, shape = items[key]
        if tree:
            h.update(json.dumps(["str", key]).encode())
            h.update(json.dumps(["tensor", "torch.bfloat16", shape]).encode())
        else:
            h.update(key.encode())
            h.update(b"torch.bfloat16")
            h.update(str(tuple(shape)).encode())
        with path.open("rb") as f:
            f.seek(pos)
            while size:
                part = f.read(min(4 << 20, size))
                need(len(part))
                h.update(part)
                size -= len(part)
    if tree:
        h.update(b"}")
    return h.hexdigest()


def audit():
    plan = json.loads((ROOT / "configs/v22/FULL_FT_RECOVERY_01.json").read_bytes())["backbone"]
    need(plan["revision"] == REPO.name)
    base = Path(json.loads((ROOT / "configs/v27/X2_FT_03.json").read_bytes())["tokenizer"]).parent
    index = json.loads((REPO / "model.safetensors.index.json").read_bytes())["weight_map"]
    need(len(index) == len(set(names())) == 291 and set(index) == set(names()))
    tensors = {}
    shards = []
    for name in sorted(set(index.values())):
        path = (REPO / name).resolve(strict=True)
        need(path.parent == base and path.name == name)
        with path.open("rb") as f:
            sha = hashlib.file_digest(f, "sha256").hexdigest()
        need(path.samefile(STORE / (sha + ".safetensors")))
        with path.open("rb") as f:
            (n,) = struct.unpack("<Q", f.read(8))
            need(0 < n < (1 << 24))
            header = json.loads(f.read(n))
        header.pop("__metadata__", None)
        need(set(header) == {k for k in index if index[k] == name})
        last = 0
        for key, row in sorted(header.items(), key=lambda kv: kv[1]["data_offsets"]):
            first, final = row["data_offsets"]
            shape = row["shape"]
            need(first == last and row["dtype"] == "BF16")
            need(math.prod(shape) * 2 == final - first > 0)
            tensors[key] = (path, first + n + 8, final - first, shape)
            last = final
        need(path.stat().st_size == 8 + n + last)
        shards.append(
            dict(
                name=name,
                tensors=len(header),
                parameters=last // 2,
                bytes=path.stat().st_size,
                sha256=sha,
            )
        )
    need(sum(s["parameters"] for s in shards) == plan["parameters"])
    observed = dict(
        legacy_state_v1_sha256=digest(tensors, tree=False),
        state_tree_v1_sha256=digest(tensors, tree=True),
    )
    result = dict(
        predicted_from_storage=observed,
        expected=plan["identity"],
        match=observed == plan["identity"],
        revision=plan["revision"],
        shards=shards,
        tokenizer=hashlib.sha256((REPO / "tokenizer.json").read_bytes()).hexdigest(),
        model_loaded=False,
        dispatched=False,
    )
    print(json.dumps(result, sort_keys=True))
    need(result["match"])


if __name__ == "__main__":
    audit()
