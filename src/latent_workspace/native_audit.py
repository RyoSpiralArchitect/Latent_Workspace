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

from .offload import CompleteCPUWindow
from .optimizer_state import require, rng_state

_BLOCK = 1 << 20
_PARALLEL_BYTES = 64 << 20
_EXPONENT = {torch.float32: (torch.int32, 0x7F800000), torch.bfloat16: (torch.int16, 0x7F80)}
_MIN_ELEMENTS = 65536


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


def _exponent_blocks(value, *, block_size=None):
    # Integer views retain signalling NaNs. Removing sign and mantissa gives
    # exactly one maximal exponent code, shared by infinities and all NaNs.
    integer, mask = _EXPONENT[value.dtype]
    bits = value.detach().view(-1).view(integer)
    for block in bits.split(_BLOCK if block_size is None else block_size):
        yield block.bitwise_and(mask)


def finite_tree(value):
    if isinstance(value, torch.Tensor):
        # Keep a single reduction on accelerators and never allocate an
        # entire contiguous copy just to split a non-contiguous tensor.
        if (
            value.device.type == "cpu"
            and value.is_contiguous()
            and not value.is_neg()
            and value.dtype in _EXPONENT
            and value.numel() >= _MIN_ELEMENTS
        ):
            mask = _EXPONENT[value.dtype][1]
            return all(int(exp.amax()) != mask for exp in _exponent_blocks(value))
        return bool(torch.isfinite(value).all())
    if isinstance(value, dict):
        return all(finite_tree(v) for v in value.values())
    if isinstance(value, (tuple, list)):
        return all(finite_tree(v) for v in value)
    return not isinstance(value, float) or math.isfinite(value)


@torch.no_grad()
def gradients_finite(named):
    """All native gradients, one CUDA verdict; no tensor-sized host transfer."""
    gradients = [p.grad for _, p in named]
    if not gradients or any(g is None for g in gradients):
        return False
    if gradients[0].device.type != "cuda":
        return all(finite_tree(g) for g in gradients)
    flags = []
    for g in gradients:
        if (
            g.dtype in _EXPONENT
            and g.numel() >= _MIN_ELEMENTS
            and g.is_contiguous()
            and not g.is_neg()
        ):
            mask = _EXPONENT[g.dtype][1]
            # Keep the temporary integer mask at or below 32 MiB per block.
            for exp in _exponent_blocks(g, block_size=(32 << 20) // g.element_size()):
                flags.append(exp.amax().ne(mask))
                del exp
        else:
            flags.append(torch.isfinite(g).all())
    return bool(torch.stack(flags).all())


class AuditedCPUWindow(CompleteCPUWindow):
    """Same spill and complete-window contract, with bounded CPU finite checks.

    Keep the promoted CompleteCPUWindow source-identical for direct reference.
    No ownership is released until every gradient and the full window pass.
    """

    @torch.no_grad()
    def take(self, expected_spills):
        self._require_active()
        require(type(expected_spills) is int and expected_spills > 0, "Positive window length")
        require(self._spill_count == expected_spills, "Incomplete accumulation window")
        require(
            set(self._buffers) == set(self._specs_by_id) == self._seen_parameter_ids,
            "Missing gradient ownership",
        )
        values = {}
        for spec in self._specs:
            self._validate_parameter(spec)
            require(spec.parameter.grad is None, "Unspilled gradient")
            buffer = self._buffers[id(spec.parameter)]
            self._validate_buffer(spec, buffer)
            require(finite_tree(buffer), "Nonfinite accumulation")
            values[spec.name] = buffer
        receipt = self.statistics()
        receipt.update(consumed_parameter_count=len(values), consumer="CPU master plus FP32 bridge")
        # All device gradients were checked absent. Reset window bookkeeping;
        # values is now the sole owner of the CPU sums, not the staging bank.
        self.discard()
        return values, receipt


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
