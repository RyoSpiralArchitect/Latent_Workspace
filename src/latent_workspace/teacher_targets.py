"""Original-host teacher targets: eval-mode FP32 log probabilities over the full vocabulary.

Promoted verbatim from V23's teacher role, which built the 89-row, 18,727-position
preservation bank at ``b46f04ca``: the two loops, the exclusive safetensors body and
the receipt of ``teacher`` in ``scripts/run_v23_preservation_ft.py``, and ``batch``
in ``scripts/run_native_7b_canary.py`` (``ORIGIN`` pins both files, which equal V23's
source seal). A runner keeps its plan, census and receipt files; the engine owns the
computation:

- ``extract``: eval mode, ``no_grad``. A row without memory takes the exact native
  bypass of ``NativeMemoryCausalLM``. Every active causal position (``logits[j - 1]``
  for ``label[j]``) becomes an FP32 ``log_softmax`` over the full vocabulary: one
  tensor per row, keyed ``str(i)`` in bank order, with its index entry.
- ``same_weight_sentinels``: the same weights in training mode, ``no_grad``, against
  those targets (KL, max |difference|, bitwise). A numerical sentinel, not a quality
  gate; zero KL is neither assumed nor forced.
- ``build``: the role body. RNG bracket, both loops, exclusive body, storage forecast,
  a receipt in the format ``preservation_binding`` binds, and the check that the
  teacher never updated native weights.

Departures from the script, none on the computed path: the device and the plan's
values are arguments; and ``build`` checks native weights before returning, where the
script checked them after writing its two JSON receipts. ``build`` also admits, by the
rules the bank applies at load, everything it will bind before any forward: every
registered row (V23's runner checked its registry before the teacher role), the
selected rows, the receipt's commit, host digest and policy, the storage forecast, and
the host itself against its pinned hash; and its tensors before writing the body. A
body is therefore never written for inputs ``PreservationTargets.load`` would reject.
Parity: ``tests/test_teacher_targets.py`` runs the script's own ``teacher`` on tiny
hosts and compares tensors, body bytes, receipt and sentinels bit for bit. No model is
loaded at import.

Numerics: on CPU, FP32 ``log_softmax`` over 32,768 entries can miss the bank's 2e-6
log-normalisation tolerance (about 1e-5 observed for a moderately spread tiny-host
distribution; CUDA and MPS stay near 4e-7, and V23's real bank passed). ``build``
then refuses the body rather than write one the bank would reject: build 32,768-way
banks on CUDA, as V23 did.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import torch
from safetensors.torch import save_file

from .execution import digest, plan_hash, require
from .optimizer_state import restore_rng, rng_state, tree_hash
from .preservation_binding import _digest as preservation_digest
from .preservation_binding import _positions as preservation_positions
from .preservation_objective import PreservationTargets
from .preservation_objective import _context as registry_context

ORIGIN_COMMIT = "b46f04caefcfd596ccde3b0af8fd886d859f11b7"
ORIGIN = {
    "scripts/run_v23_preservation_ft.py": (
        "f6eb5231563fbbe3306c16bd31b547bc0b753285cb17d3eb848c99608fffd8c3"
    ),
    "scripts/run_native_7b_canary.py": (
        "7371cf85f09d6c8c0d2f5c464d77fee149d8e156c6c134451566ae2bd3cfcc80"
    ),
}
TARGET_DTYPE = "float32"
TEMPERATURE = 1.0
TARGET_BYTES = 4  # one FP32 log probability
# The fields the bank's registry rule reads from every registered row.
_ROW_FIELDS = frozenset(
    {"key", "split", "language", "memory_ids", "input_ids", "labels", "supervised_tokens"}
)


def target_bytes(positions, vocabulary):
    """FP32 payload of ``positions`` full-vocabulary rows (131,072 B each at 32,768)."""
    require(type(positions) is int and positions >= 0, "Nonnegative target positions")
    require(type(vocabulary) is int and vocabulary >= 2, "Full vocabulary")
    return positions * vocabulary * TARGET_BYTES


def _unguarded(label):
    return None


def batch(row, device):
    import torch

    result = {
        "input_ids": torch.tensor([row["input_ids"]], dtype=torch.long, device=device),
        "labels": torch.tensor([row["labels"]], dtype=torch.long, device=device),
    }
    result["attention_mask"] = torch.ones_like(result["input_ids"])
    if row["memory_ids"]:
        result["memory_ids"] = torch.tensor([row["memory_ids"]], dtype=torch.long, device=device)
        result["memory_mask"] = torch.ones_like(result["memory_ids"])
    return result


def extract(graph, rows, keys, *, vocabulary, device, guard=None):
    """Eval-mode teacher log probabilities for ``keys``, in order; leaves ``graph`` in eval.

    ``rows`` is the registry the keys index (V23: every scheduled row). Returns
    ``(tensors, index)``: ``tensors[str(i)]`` is the CPU FP32 ``[supervised, vocabulary]``
    target of ``keys[i]`` and ``index[i]`` its receipt entry.
    """
    guard = _unguarded if guard is None else guard
    lookup = {r["key"]: r for r in rows}
    tensors, index = {}, []
    graph.eval()
    with torch.no_grad():
        for i, key in enumerate(keys):
            guard(f"teacher:{i}")
            row = lookup[key]
            data = batch(row, device)
            result = graph(**data)
            active = data["labels"][:, 1:] != -100
            value = result.logits[:, :-1][active].float().log_softmax(-1).cpu().contiguous()
            require(
                value.shape == (row["supervised_tokens"], vocabulary)
                and bool(torch.isfinite(value).all()),
                "Finite full target tensor",
            )
            tensors[str(i)] = value
            index.append(
                dict(
                    index=str(i),
                    key=key,
                    row_sha256=plan_hash(row),
                    supervised_tokens=row["supervised_tokens"],
                    shape=list(value.shape),
                )
            )
            del result, data, value
    return tensors, index


def same_weight_sentinels(graph, rows, keys, tensors, *, device, guard=None):
    """Training-mode forwards of the same weights against ``extract``'s targets.

    Every selected complete context, same unchanged weights, eval teacher vs
    training-mode forward; leaves ``graph`` in training mode. Dropout, if the host
    has any, consumes RNG here: ``build`` restores it.
    """
    guard = _unguarded if guard is None else guard
    lookup = {r["key"]: r for r in rows}
    graph.train()
    sentinels = []
    with torch.no_grad():
        for i, key in enumerate(keys):
            guard(f"same_weight:{i}")
            data = batch(lookup[key], device)
            result = graph(**data)
            active = data["labels"][:, 1:] != -100
            actual = result.logits[:, :-1][active].float().log_softmax(-1).cpu()
            target = tensors[str(i)]
            kl = (target.exp() * (target - actual)).sum(-1)
            require(bool(torch.isfinite(kl).all()), "Finite same-weight sentinel")
            sentinels.append(
                dict(
                    key=key,
                    targets=len(kl),
                    mean_kl=float(kl.mean()),
                    max_abs_log_probability_difference=float((target - actual).abs().max()),
                    bitwise_log_probabilities=torch.equal(actual, target),
                )
            )
            del data, result, actual, target, kl
    return sentinels


def admit(rows, keys, vocabulary):
    """Reject, before any forward, rows ``PreservationTargets.load`` would reject.

    The selection: unique keys inside the registry, each a complete English train row
    without memory (``preservation_binding``'s row rule). The registry, selected or
    not: unique keys, canonical JSON (the receipt's ``input_sha256`` hashes all of it)
    and the bank's registry rule on every row (``preservation_objective._context``:
    English train, native token IDs, causal labels, positive count, no padding), as
    V23's runner checked every registered row before the teacher role.
    """
    require(type(rows) in (list, tuple) and rows, "Frozen complete row registry")
    require(all(isinstance(r, dict) and "key" in r for r in rows), "Complete registered rows")
    lookup = {r["key"]: r for r in rows}
    require(len(lookup) == len(rows), "Unique registered rows")
    require(type(keys) in (list, tuple) and keys, "Explicit teacher rows")
    require(len(set(keys)) == len(keys) and set(keys) <= lookup.keys(), "Teacher row coverage")
    require(type(vocabulary) is int and vocabulary >= 2, "Full vocabulary")
    for key in keys:
        preservation_positions(lookup[key], vocabulary)
    try:
        plan_hash(rows)
    except (TypeError, ValueError) as error:
        raise ValueError("Canonical JSON row registry") from error
    for row in rows:
        require(_ROW_FIELDS <= row.keys(), "Complete registered rows")
        registry_context(row, vocabulary)


def _admit_plan(
    rows,
    keys,
    *,
    vocabulary,
    native_sha256,
    source_commit,
    teacher_policy,
    expected_tensor_bytes,
    max_file_bytes,
):
    """Reject, before any forward, plan values the receipt or the forecast would reject.

    The receipt's rules are ``bind_preservation_targets``' own (its digest helper and
    policy rule); the payload is exact before any forward (``supervised x vocabulary``
    FP32 values), and a file always exceeds its payload. The file's exact size, header
    included, is still checked after the save.
    """
    preservation_digest(native_sha256)
    preservation_digest(source_commit, 40)
    require(
        isinstance(teacher_policy, str) and teacher_policy.strip(),
        "Pinned teacher execution policy required",
    )
    lookup = {r["key"]: r for r in rows}
    payload = target_bytes(sum(lookup[k]["supervised_tokens"] for k in keys), vocabulary)
    require(
        type(expected_tensor_bytes) is int
        and expected_tensor_bytes == payload
        and type(max_file_bytes) is int
        and max_file_bytes > payload,
        "Target storage forecast",
    )


def admit_targets(tensors, index):
    """Reject, before a body is written, a tensor ``PreservationTargets`` could not load.

    Contiguous canonical keys; each tensor detached, FP32, finite, of its indexed shape
    and log-normalised within the bank's own tolerance (its ``_validate_tensor``).
    """
    require(
        list(tensors) == [entry["index"] for entry in index] == [str(i) for i in range(len(index))],
        "Contiguous canonical tensor index",
    )
    for entry in index:
        PreservationTargets._validate_tensor(
            tensors[entry["index"]], SimpleNamespace(shape=tuple(entry["shape"]))
        )


def build(
    graph,
    rows,
    keys,
    *,
    path,
    vocabulary,
    device,
    native_sha256,
    source_commit,
    teacher_policy,
    expected_tensor_bytes,
    max_file_bytes,
    guard=None,
):
    """The V23 teacher role body over ``graph``, the pinned original host.

    Writes the exclusive safetensors body at ``path`` and returns ``(receipt,
    sentinels)``; the runner records both. ``rows`` is the complete registry
    (``input_sha256`` binds all of it), ``keys`` the bank rows in order. Before any
    forward: the rows (``admit``), the receipt's values and the storage forecast
    (``_admit_plan``), and ``graph``'s native weights against ``native_sha256``; tensors
    before the body is written. The process RNG is restored after both loops; the graph
    is left in training mode, as V23's role left it.
    """
    guard = _unguarded if guard is None else guard
    admit(rows, keys, vocabulary)
    _admit_plan(
        rows,
        keys,
        vocabulary=vocabulary,
        native_sha256=native_sha256,
        source_commit=source_commit,
        teacher_policy=teacher_policy,
        expected_tensor_bytes=expected_tensor_bytes,
        max_file_bytes=max_file_bytes,
    )
    require(
        tree_hash(graph.model.state_dict()) == native_sha256,
        "Teacher is the pinned original host",
    )
    before_rng = rng_state()
    tensors, index = extract(graph, rows, keys, vocabulary=vocabulary, device=device, guard=guard)
    sentinels = same_weight_sentinels(graph, rows, keys, tensors, device=device, guard=guard)
    restore_rng(before_rng)
    admit_targets(tensors, index)
    path = Path(path)
    require(not path.exists(), "Exclusive teacher targets")
    save_file(tensors, str(path))
    tensor_bytes = sum(t.numel() * 4 for t in tensors.values())
    require(
        tensor_bytes == expected_tensor_bytes and path.stat().st_size <= max_file_bytes,
        "Target storage forecast",
    )
    receipt = dict(
        native_sha256=native_sha256,
        source_commit=source_commit,
        input_sha256=plan_hash(rows),
        rows=index,
        bytes=path.stat().st_size,
        sha256=digest(path),
        tensor_bytes=tensor_bytes,
        teacher_policy=teacher_policy,
        vocabulary=vocabulary,
        target_dtype=TARGET_DTYPE,
        temperature=TEMPERATURE,
    )
    require(
        tree_hash(graph.model.state_dict()) == native_sha256,
        "Teacher never updates native weights",
    )
    return receipt, sentinels
