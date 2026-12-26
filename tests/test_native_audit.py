"""Exact audit streams against the untouched promoted implementations."""

import threading

import numpy as np
import pytest
import run_native_7b_canary as reference
import test_native_owner as fixture
import torch

from latent_workspace import native_audit as audit
from latent_workspace import optimizer_state as old


@pytest.mark.parametrize("dtype", [torch.bfloat16, torch.float16, torch.float32, torch.float64])
def test_buffer_protocol_matches_frozen_hash_and_stride(dtype):
    data = torch.tensor([float("nan"), float("-inf"), 0, -0.0, 7, 1 / 3], dtype=dtype)
    column = torch.nn.Parameter(data.reshape(2, 3).T)
    value = {
        2: [data[:0], data[1:], data[3], column, column[:, ::2]],
        "a": (False, None, {"nested": "🌀", "bytes": data.view(torch.uint8)}),
    }
    assert old.tree_hash(value) == audit.tree_hash(value)
    assert audit.tree_hash(data[2]) != audit.tree_hash(data[3])
    with pytest.raises(ValueError):
        audit.tree_hash({"metadata": float("nan")})


def test_no_python_tensor_sized_bytes(monkeypatch):
    class ExposeBufferOnly(np.ndarray):
        def tobytes(self, *args, **kwargs):
            pytest.fail("allocated Python bytes for a tensor")

    tensor = torch.zeros(1 << 20, dtype=torch.bfloat16)
    reference_hash = old.tree_hash(tensor)
    numpy = torch.Tensor.numpy
    monkeypatch.setattr(torch.Tensor, "numpy", lambda t: numpy(t).view(ExposeBufferOnly))
    assert audit.tree_hash(tensor) == reference_hash


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_bounded_finite_full_coverage(monkeypatch, dtype):
    monkeypatch.setattr(audit, "_BLOCK", 64)
    tensor = torch.ones(257, dtype=dtype)
    for position in (0, 63, 64, 255, 256):
        tensor.fill_(1)
        assert audit.finite_tree(tensor)
        for bad in (float("inf"), -float("inf"), float("nan")):
            tensor[position] = bad
            for item in (tensor, tensor[::2], tensor[:0], tensor[position], tensor[4:]):
                nested = {"a": [(item, None)]}
                assert audit.finite_tree(nested) == old.finite_tree(nested)
    assert not audit.finite_tree([{"a": float("nan")}])


def test_two_lanes_join_and_retain_order(monkeypatch):
    monkeypatch.setattr(audit, "_PARALLEL_BYTES", 1)
    monkeypatch.setattr(torch, "get_num_threads", lambda: 2)
    masters = {str(n): torch.arange(n) for n in (8, 256, 11, 15, 200)}
    expected = {k: old.tree_hash(v) for k, v in masters.items()}
    seen = set()
    real = audit.tree_hash

    def record(item):
        seen.add(threading.get_ident())
        return real(item)

    monkeypatch.setattr(audit, "tree_hash", record)
    assert list(audit.master_hashes(masters).items()) == list(expected.items())
    assert len(seen) == 2
    seen.clear()
    monkeypatch.setattr(torch, "get_num_threads", lambda: 1)
    assert audit.master_hashes(masters) == expected
    assert seen == {threading.get_ident()}


def test_worker_error_join_before_optimizer(monkeypatch):
    monkeypatch.setattr(audit, "_PARALLEL_BYTES", 1)
    monkeypatch.setattr(torch, "get_num_threads", lambda: 2)
    owner, batch = fixture.setup(dtype=torch.bfloat16)
    thread = threading.get_ident()
    start = old.tree_hash(owner.masters)
    real = audit.tree_hash

    def fail_worker(item):
        if threading.get_ident() != thread:
            raise RuntimeError("broken worker")
        return real(item)

    monkeypatch.setattr(audit, "tree_hash", fail_worker)
    with pytest.raises(RuntimeError, match="broken worker"):
        fixture.update(owner, batch)
    assert owner.failed and owner.completed_steps == 0
    assert not owner.optimizer.state and all(m.grad is None for m in owner.masters.values())
    assert old.tree_hash(owner.masters) == start


def test_parallel_fingerprint_identical(monkeypatch):
    monkeypatch.setattr(audit, "_PARALLEL_BYTES", 1)
    owner, batch = fixture.setup(dtype=torch.bfloat16)
    for step in range(2):
        assert audit.fingerprint(owner) == reference.fingerprint(owner)
        assert audit.tree_hash(owner.payload()) == old.tree_hash(owner.payload())
        if not step:
            fixture.update(owner, batch)
