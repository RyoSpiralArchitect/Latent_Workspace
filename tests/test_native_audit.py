"""Exact audit streams against the untouched promoted implementations."""

import os
import threading

import numpy as np
import pytest
import run_native_7b_canary as reference
import test_native_owner as fixture
import torch

from latent_workspace import native_audit as audit
from latent_workspace import optimizer_state as old
from latent_workspace.offload import CompleteCPUWindow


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
    monkeypatch.setattr(audit, "_MIN_ELEMENTS", 1)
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


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_every_bf16_encoding_and_all_fp32_sign_exponent_pairs(dtype):
    high = torch.arange(-32768, 32768, dtype=torch.int32)
    if dtype == torch.bfloat16:
        data = high.short().view(dtype)
    else:
        # Include no low bits, a single bit (signalling NaN included), and all bits.
        data = torch.cat([(high << 16) | low for low in (0, 1, 65535)]).view(dtype)
    before = old.tree_hash(data)
    mask = audit._EXPONENT[dtype][1]
    actual = torch.cat(list(audit._exponent_blocks(data))) != mask
    assert torch.equal(actual, torch.isfinite(data))
    assert not audit.finite_tree(data)
    assert audit.finite_tree(data[actual].repeat(2))
    assert old.tree_hash(data) == before


@pytest.mark.parametrize("window_cls", [CompleteCPUWindow, audit.AuditedCPUWindow])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_nonfinite_final_element_is_rejected_before_release(window_cls, dtype):
    param = torch.nn.Parameter(torch.zeros((1 << 20) + 1, dtype=dtype))
    window = window_cls([("x", param)], merge_device="cpu")
    param.grad = torch.zeros_like(param)
    param.grad[-1] = float("nan")
    window.spill()
    with pytest.raises(ValueError, match="Nonfinite accumulation"):
        window.take(1)
    assert window._active and set(window._buffers) == {id(param)}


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


@pytest.mark.parametrize("dtype", [torch.bfloat16, torch.float32])
def test_gradient_all_elements_one_device(dtype):
    device = os.environ.get("LTWS_TEST_DEVICE", "cpu")
    hi = torch.arange(-32768, 32768, dtype=torch.int32)
    raw = hi.short() if dtype == torch.bfloat16 else (hi << 16) | 1
    values = raw.view(dtype).to(device)
    expected = torch.isfinite(values)
    assert torch.equal(
        torch.cat(list(audit._exponent_blocks(values))) != audit._EXPONENT[dtype][1], expected
    )
    a = torch.nn.Parameter(torch.zeros_like(values))
    b = torch.nn.Parameter(torch.ones(2, device=device, dtype=dtype))
    named = [("a", a), ("b", b)]
    a.grad = values
    assert not audit.gradients_finite(named)
    b.grad = torch.ones_like(b)
    assert not audit.gradients_finite(named)
    a.grad = torch.where(expected, values, 0.0)
    before = old.tree_hash(a.grad)
    assert audit.gradients_finite(named)
    assert old.tree_hash(a.grad) == before
    b.grad[1] = float("nan")
    assert not audit.gradients_finite(named)
    b.grad.fill_(0)
    a.grad[-1] = -float("inf")
    assert not audit.gradients_finite(named)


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
