"""Bounded reads of quiescent native state, byte compatible with optimizer_state.

The promoted reference stays source-identical to its historical implementation.
Never use a digest while a writer can mutate the underlying storage.
"""

from __future__ import annotations

import hashlib
import json
import math
from concurrent.futures import ThreadPoolExecutor

import torch

from .optimizer_state import rng_state

_BLOCK = 1 << 20
_PARALLEL_BYTES = 64 << 20


def tree_hash(value):
    """Hash tensor contents plus dtype/shape, containers and scalar metadata."""
    digest = hashlib.sha256()

    def visit(item):
        if isinstance(item, torch.Tensor):
            tensor = item.detach().cpu().contiguous()
            digest.update(json.dumps(["tensor", str(tensor.dtype), list(tensor.shape)]).encode())
            # hashlib consumes the buffer before returning. Avoid a second
            # Python bytes object for every (potentially 512 MiB) tensor.
            digest.update(memoryview(tensor.reshape(-1).view(torch.uint8).numpy()))
        elif isinstance(item, dict):
            digest.update(b"dict{")
            for key in sorted(item, key=lambda k: (type(k).__name__, str(k))):
                visit(key)
                visit(item[key])
            digest.update(b"}")
        elif isinstance(item, (tuple, list)):
            digest.update(type(item).__name__.encode() + b"[")
            for part in item:
                visit(part)
            digest.update(b"]")
        else:
            digest.update(json.dumps([type(item).__name__, item], allow_nan=False).encode())

    visit(value)
    return digest.hexdigest()


def finite_tree(value):
    if isinstance(value, torch.Tensor):
        # Keep a single reduction on accelerators and never allocate an
        # entire contiguous copy just to split a non-contiguous tensor.
        if value.device.type == "cpu" and value.is_contiguous() and value.numel() > _BLOCK:
            return all(
                bool(torch.isfinite(chunk).all()) for chunk in value.detach().view(-1).split(_BLOCK)
            )
        return bool(torch.isfinite(value).all())
    if isinstance(value, dict):
        return all(finite_tree(v) for v in value.values())
    if isinstance(value, (tuple, list)):
        return all(finite_tree(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


def _parallel(masters):
    """At most one CPU helper, and no implicit copies on that helper."""
    return (
        len(masters) > 1
        and torch.get_num_threads() >= 2
        and all(v.device.type == "cpu" and v.is_contiguous() for v in masters.values())
        and sum(v.nbytes for v in masters.values()) >= _PARALLEL_BYTES
    )


def _pair(left, right):
    # Only independent streams. Always join (also on exceptions) before a
    # caller can clip, update, release storage or publish an audit result.
    with ThreadPoolExecutor(max_workers=1, thread_name_prefix="native-hash") as worker:
        future = worker.submit(right)
        return left(), future.result()


def master_hashes(masters):
    """Use two lanes for independent per-parameter SHA streams, not tree fragments."""

    def lane(names):
        return {name: tree_hash(masters[name]) for name in names}

    if not _parallel(masters):
        return lane(masters)
    bins = ([], [])
    sizes = [0, 0]
    for name in sorted(masters, key=lambda k: -masters[k].nbytes):
        i = int(sizes[0] > sizes[1])
        bins[i].append(name)
        sizes[i] += masters[name].nbytes
    a, b = _pair(lambda: lane(bins[0]), lambda: lane(bins[1]))
    a.update(b)
    return {name: a[name] for name in masters}


def fingerprint(owner):
    """Same schema as the native 7B canary. CUDA reads stay on the owning thread."""

    def native():
        return tree_hash(owner.model.state_dict())

    def masters():
        return tree_hash(owner.masters)

    n, m = _pair(native, masters) if _parallel(owner.masters) else (native(), masters())
    return dict(
        native=n,
        masters=m,
        optimizer=tree_hash(owner.optimizer.state_dict()),
        rng=tree_hash(rng_state()),
        buffers=tree_hash(dict(owner.model.named_buffers(remove_duplicate=False))),
        execution=tree_hash(owner.execution),
        history=owner.history,
        completed_steps=owner.completed_steps,
        tokens_seen=owner.tokens_seen,
    )
