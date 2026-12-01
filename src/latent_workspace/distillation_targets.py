"""Prompt-to-latent distillation targets: an inline teacher bank bound to latent students.

V26 Phase B's D term (docs/v26/PHASE_B.md), KL(inline teacher || latent student) on
the answer tokens of BoolQ/SQuAD train rows, built by composition over
``PreservationTargets``. The teacher rows (inline prompt + answer, no memory) are
stored, admitted and revalidated exactly as preservation targets are: one safetensors
body from ``teacher_targets.build``, its pinned receipt, complete-row hashes and FP32
full-vocabulary log probabilities. On top, a pinned student registry binds each D
row's latent student to its teacher row and maps the answer positions between the two
layouts. The bank supplies KL targets only; whether a D row's gold NLL also enters CE
is the owner's objective (Phase B: never).

Row layout, the minimal input (rendering text into tokens belongs to the caller):

- teacher row: a preservation row. ``key``, ``split="train"``, ``language="en"``,
  ``memory_ids=[]``, ``input_ids`` (the inline prompt, then the answer), ``labels``
  (``-100`` on the prompt and the token itself on each answer position, with
  ``labels[0] == -100``), ``supervised_tokens``, an optional all-one
  ``attention_mask``, and any metadata (hashed with the row).
- student row: the same fields, with ``memory_ids`` the passage (nonempty) and
  ``input_ids`` the latent prompt followed by the same answer tokens; optional
  all-one ``attention_mask`` and ``memory_mask``.
- position maps: answer token ``k`` is predicted at student logit ``s_k`` and teacher
  logit ``t_k``, the position before the k-th active label. Each row is its prompt
  followed by the answer, labelled on the answer only, so for prompts of ``p_s`` and
  ``p_t`` tokens ``s_k = p_s - 1 + k`` and ``t_k = p_t - 1 + k``
  (``answer_positions``, the design's map). Maps are derived from the labels and any
  other layout is rejected (a labelled prompt token, a token after the answer); a
  renderer may pass its own maps, which must agree. The answer IDs must be identical
  in both layouts.

``student_registry`` binds the pairs before any teacher forward: per D row the student
and teacher keys, ``student_row_sha256``, ``teacher_context_sha256`` (the complete
teacher row's canonical hash, which the teacher receipt also records), both position
maps and the target shape ``[answers, vocabulary]``, in teacher-bank order.
``DistillationTargets.load`` binds the pinned registry to the student and teacher rows
before reading the body, admits the body through ``PreservationTargets.load`` (digest,
bytes, key coverage, shapes, finite, log-normalised FP32), and rereads every target to
hold its own tensor hashes. Each use rechecks file identity and the selected tensor's
bytes.

``MAX_BYTES`` (configurable) caps one quantity at both ends: the FP32 payload,
``forecast``'s ``tensor_bytes``, ``4 * vocabulary`` bytes a position (131,072 at
Mistral's 32,768). ``student_registry`` caps it before any teacher forward, ``load``
caps the receipt's ``tensor_bytes`` before any read and requires it to equal the
registry's forecast. The file adds the safetensors header: its exact size is pinned
by the receipt and checked before the body is hashed (``PreservationTargets.load``),
and capped by the runner's ``max_file_bytes`` at build time. No model is loaded and
nothing is trained here.
"""

from __future__ import annotations

import copy
import re
from dataclasses import asdict, dataclass
from pathlib import Path

import torch
from safetensors import safe_open

from . import natural_rows
from .execution import plan_hash, require
from .objective_audit import full_vocab_kl_sum
from .optimizer_state import tree_hash
from .preservation_binding import _positions as preservation_positions
from .preservation_objective import PreservationTargets
from .teacher_targets import TARGET_DTYPE, TEMPERATURE, target_bytes

BANK_SCHEMA = "ltws-owned-distillation-targets-v1"
REGISTRY_SCHEMA = "ltws-distillation-student-registry-v1"
MAX_BYTES = 2_147_483_648
DIRECTION = "teacher_to_student"
CAUSAL_LAYOUT = "logits[j-1]_for_active_label[j]"
POSITION_MAP = "answer_token_k:student_logits[s_k]<-teacher_log_probs[k]=teacher_logits[t_k]"
_REGISTRY_KEYS = {
    "schema",
    "vocabulary",
    "direction",
    "causal_layout",
    "position_map",
    "target_dtype",
    "temperature",
    "rows",
}
_ENTRY_KEYS = {
    "key",
    "teacher_key",
    "student_row_sha256",
    "teacher_context_sha256",
    "student_positions",
    "teacher_positions",
    "shape",
}
_STUDENT_KEYS = {
    "key",
    "split",
    "language",
    "memory_ids",
    "input_ids",
    "labels",
    "supervised_tokens",
}
_PAIR_KEYS = {"student", "teacher", "student_positions", "teacher_positions"}
_BATCH_FIELDS = {"input_ids", "labels", "attention_mask", "memory_ids", "memory_mask"}


def _digest(value):
    require(
        isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value),
        "Expected lowercase content digest",
    )


def _vocabulary(value):
    require(type(value) is int and value >= 2, "Full vocabulary")


def causal_positions(labels):
    """The logit predicting each active label, in order: ``j - 1`` for ``labels[j]``.

    One home: ``natural_rows.causal_logit_positions``; this returns it as a tuple.
    """
    return tuple(natural_rows.causal_logit_positions(list(labels)))


def answer_positions(prefix_tokens, answer_tokens):
    """``p - 1 + k`` for answer token ``k`` after a prompt of ``p`` tokens (the design's map).

    One home: ``natural_rows.answer_positions``; this returns it as a tuple.
    """
    return tuple(natural_rows.answer_positions(prefix_tokens, answer_tokens))


def _student_positions(row, vocabulary):
    require(isinstance(row, dict), "Complete student row object required")
    require(_STUDENT_KEYS <= row.keys(), "Missing complete student-row fields")
    require(isinstance(row["key"], str) and row["key"], "Nonempty student row key")
    require(row["split"] == "train" and row["language"] == "en", "English train-only students")
    ids, labels, memory = row["input_ids"], row["labels"], row["memory_ids"]
    require(type(memory) is list and memory, "A latent student holds its passage as memory")
    require(type(ids) is list and len(ids) >= 2, "Complete untruncated student query")
    require(
        all(type(t) is int and 0 <= t < vocabulary for t in ids + memory),
        "Token outside vocabulary",
    )
    require(
        type(labels) is list and len(labels) == len(ids) and all(type(y) is int for y in labels),
        "Causal label extent",
    )
    require(labels[0] == -100, "First token cannot have a causal target")
    require(all(y == -100 or y == x for x, y in zip(ids, labels)), "Target/input token mismatch")
    for field, extent in (("attention_mask", len(ids)), ("memory_mask", len(memory))):
        if field in row:
            mask = row[field]
            require(
                type(mask) is list
                and len(mask) == extent
                and all(type(v) is int and v == 1 for v in mask),
                "No padded or cropped student positions",
            )
    positions = causal_positions(labels)
    require(
        type(row["supervised_tokens"]) is int and row["supervised_tokens"] == len(positions) > 0,
        "Student answer count",
    )
    return positions


def bind_pair(student, teacher, *, vocabulary, student_positions=None, teacher_positions=None):
    """One registry entry: a latent student row bound to its inline teacher row.

    The teacher row must be a preservation row (``preservation_binding``'s rule); the
    student a complete English train row with memory. In both, the labelled answer is
    the contiguous suffix after the prompt, so the maps are the design's
    ``p - 1 + k``. Explicit position maps, when a renderer supplies them, must equal
    the label-derived ones.
    """
    _vocabulary(vocabulary)
    t = preservation_positions(teacher, vocabulary)
    s = _student_positions(student, vocabulary)
    require(student["key"] != teacher["key"], "A teacher row is never a student row")
    require(len(s) == len(t), "Student and teacher answer lengths differ")
    n = len(s)
    require(
        s == answer_positions(len(student["input_ids"]) - n, n),
        "Student answer is the contiguous suffix after the latent prompt",
    )
    require(
        t == answer_positions(len(teacher["input_ids"]) - n, n),
        "Teacher answer is the contiguous suffix after the inline prompt",
    )
    require(
        [student["labels"][j + 1] for j in s] == [teacher["labels"][j + 1] for j in t],
        "Answer IDs differ between the student and teacher layouts",
    )
    for given, derived, name in (
        (student_positions, s, "student"),
        (teacher_positions, t, "teacher"),
    ):
        require(
            given is None
            or (
                type(given) in (list, tuple)
                and all(type(p) is int for p in given)
                and tuple(given) == derived
            ),
            f"Renderer {name} position map disagrees with the labels",
        )
    return dict(
        key=student["key"],
        teacher_key=teacher["key"],
        student_row_sha256=plan_hash(student),
        teacher_context_sha256=plan_hash(teacher),
        student_positions=list(s),
        teacher_positions=list(t),
        shape=[len(s), vocabulary],
    )


def _registry(registry):
    """Schema and internal consistency of a registry; returns its ordered entries."""
    require(type(registry) is dict and set(registry) == _REGISTRY_KEYS, "Student registry schema")
    require(
        registry["schema"] == REGISTRY_SCHEMA
        and registry["direction"] == DIRECTION
        and registry["causal_layout"] == CAUSAL_LAYOUT
        and registry["position_map"] == POSITION_MAP
        and registry["target_dtype"] == TARGET_DTYPE
        and type(registry["temperature"]) in (int, float)
        and registry["temperature"] == TEMPERATURE,
        "Student registry policy",
    )
    vocabulary = registry["vocabulary"]
    _vocabulary(vocabulary)
    entries = registry["rows"]
    require(type(entries) is list and entries, "Nonempty student registry")
    for entry in entries:
        require(type(entry) is dict and set(entry) == _ENTRY_KEYS, "Student registry row schema")
        require(
            all(isinstance(entry[k], str) and entry[k] for k in ("key", "teacher_key")),
            "Nonempty registry keys",
        )
        _digest(entry["student_row_sha256"])
        _digest(entry["teacher_context_sha256"])
        s, t = entry["student_positions"], entry["teacher_positions"]
        require(
            type(s) is list
            and type(t) is list
            and s
            and len(s) == len(t)
            and all(type(p) is int and p >= 0 for p in s + t)
            and s == list(range(s[0], s[0] + len(s)))
            and t == list(range(t[0], t[0] + len(t))),
            "Contiguous answer position maps",
        )
        require(entry["shape"] == [len(s), vocabulary], "Distillation target shape")
    keys = [e["key"] for e in entries]
    teachers = [e["teacher_key"] for e in entries]
    require(len(set(keys)) == len(keys), "Unique student rows")
    require(len(set(teachers)) == len(teachers), "Unique teacher rows")
    require(not set(keys) & set(teachers), "A teacher row is never a student row")
    return entries


def forecast(registry):
    """Rows, answer positions and FP32 payload bytes the registry's teacher bank holds."""
    entries = _registry(registry)
    positions = sum(len(e["student_positions"]) for e in entries)
    return dict(
        rows=len(entries),
        positions=positions,
        position_bytes=target_bytes(1, registry["vocabulary"]),
        tensor_bytes=target_bytes(positions, registry["vocabulary"]),
    )


def student_registry(pairs, *, vocabulary, max_bytes=MAX_BYTES):
    """Bind ordered D rows, before any teacher forward; returns the registry to pin.

    ``pairs`` is a sequence of dicts ``{"student": row, "teacher": row}``, optionally
    with the renderer's ``student_positions`` and ``teacher_positions``; its order is
    the teacher bank's order. The FP32 payload must fit ``max_bytes``, the quantity
    ``DistillationTargets.load`` caps too.
    """
    require(type(pairs) in (list, tuple) and pairs, "Ordered nonempty D rows")
    _vocabulary(vocabulary)
    require(type(max_bytes) is int and max_bytes > 0, "Positive distillation byte cap")
    entries = []
    for pair in pairs:
        require(
            type(pair) is dict and {"student", "teacher"} <= pair.keys() <= _PAIR_KEYS,
            "A D row is its student, its teacher and optional position maps",
        )
        entries.append(
            bind_pair(
                pair["student"],
                pair["teacher"],
                vocabulary=vocabulary,
                student_positions=pair.get("student_positions"),
                teacher_positions=pair.get("teacher_positions"),
            )
        )
    registry = dict(
        schema=REGISTRY_SCHEMA,
        vocabulary=vocabulary,
        direction=DIRECTION,
        causal_layout=CAUSAL_LAYOUT,
        position_map=POSITION_MAP,
        target_dtype=TARGET_DTYPE,
        temperature=TEMPERATURE,
        rows=entries,
    )
    require(forecast(registry)["tensor_bytes"] <= max_bytes, "Distillation bank byte cap")
    return registry


@dataclass(frozen=True)
class DistillationRow:
    """One bound D row: where its teacher targets live and where they apply."""

    key: str
    teacher_key: str
    tensor_key: str
    student_row_sha256: str
    teacher_context_sha256: str
    query_tokens: int
    student_positions: tuple[int, ...]
    teacher_positions: tuple[int, ...]
    shape: tuple[int, int]


class DistillationTargets:
    """File-verified inline-teacher targets bound to their latent students.

    Construct through ``load``. Keys are student keys; teacher keys never enter a
    training window. ``kl_sum`` is ``objective_audit.full_vocab_kl_sum`` between the
    teacher's targets and the student's logits at the mapped answer positions.
    """

    @classmethod
    def load(
        cls,
        path,
        receipt,
        teacher_rows,
        student_rows,
        registry,
        *,
        expected_receipt_plan_sha256,
        expected_registry_sha256,
        max_bytes=MAX_BYTES,
    ):
        """Admit the body as preservation targets, then bind the pinned student registry.

        Both expected digests come from the frozen plan or a source-verified
        predecessor, never from the files' self-description. ``teacher_rows`` is the
        complete teacher registry in bank order; ``student_rows`` exactly the D rows.
        ``max_bytes`` caps the receipt's FP32 payload, as ``student_registry`` capped
        the registry's, before any read.
        """
        require(type(max_bytes) is int and max_bytes > 0, "Positive distillation byte cap")
        entries = _registry(registry)
        vocabulary = registry["vocabulary"]
        _digest(expected_registry_sha256)
        require(plan_hash(registry) == expected_registry_sha256, "Pinned student registry mismatch")
        require(
            type(receipt) is dict
            and type(receipt.get("tensor_bytes")) is int
            and receipt["tensor_bytes"] <= max_bytes,
            "Distillation bank byte cap",
        )
        require(receipt.get("vocabulary") == vocabulary, "Registry/bank vocabulary")
        require(
            receipt["tensor_bytes"] == forecast(registry)["tensor_bytes"],
            "Registry/bank payload forecast",
        )
        require(
            type(teacher_rows) in (list, tuple)
            and teacher_rows
            and all(isinstance(r, dict) and "key" in r for r in teacher_rows),
            "Complete teacher rows",
        )
        teacher_keys = [r["key"] for r in teacher_rows]
        require(
            [e["teacher_key"] for e in entries] == teacher_keys,
            "Registry covers every teacher row in bank order",
        )
        require(
            type(student_rows) in (list, tuple)
            and student_rows
            and all(isinstance(r, dict) and "key" in r for r in student_rows),
            "Complete student rows",
        )
        students = {r["key"]: r for r in student_rows}
        require(len(students) == len(student_rows), "Unique student rows")
        require(
            students.keys() == {e["key"] for e in entries},
            "Student rows cover the registry exactly",
        )
        require(not students.keys() & set(teacher_keys), "A teacher row is never a student row")
        # Bind every D row before the body is read.
        for entry, teacher_row in zip(entries, teacher_rows, strict=True):
            student = students[entry["key"]]
            require(
                plan_hash(student) == entry["student_row_sha256"], "Student row content changed"
            )
            require(
                plan_hash(teacher_row) == entry["teacher_context_sha256"], "Teacher context changed"
            )
            bound = bind_pair(student, teacher_row, vocabulary=vocabulary)
            require(
                bound["student_positions"] == entry["student_positions"]
                and bound["teacher_positions"] == entry["teacher_positions"],
                "Student/teacher position map changed",
            )
            require(bound["shape"] == entry["shape"], "Distillation target shape")
            require(bound == entry, "Registry entry differs from its rows")
        teacher = PreservationTargets.load(
            path,
            receipt,
            teacher_rows,
            teacher_keys,
            expected_receipt_plan_sha256=expected_receipt_plan_sha256,
        )
        bank = teacher.manifest()
        require(bank["vocabulary"] == vocabulary, "Registry/bank vocabulary")
        rows, contexts = {}, {}
        for entry, target in zip(entries, receipt["rows"], strict=True):
            require(
                target["key"] == entry["teacher_key"]
                and target["row_sha256"] == entry["teacher_context_sha256"]
                and target["shape"] == entry["shape"],
                "Teacher bank row differs from the registry",
            )
            student = students[entry["key"]]
            rows[entry["key"]] = DistillationRow(
                key=entry["key"],
                teacher_key=entry["teacher_key"],
                tensor_key=target["index"],
                student_row_sha256=entry["student_row_sha256"],
                teacher_context_sha256=entry["teacher_context_sha256"],
                query_tokens=len(student["input_ids"]),
                student_positions=tuple(entry["student_positions"]),
                teacher_positions=tuple(entry["teacher_positions"]),
                shape=tuple(entry["shape"]),
            )
            contexts[entry["key"]] = dict(
                input_ids=tuple(student["input_ids"]),
                labels=tuple(student["labels"]),
                memory_ids=tuple(student["memory_ids"]),
                tokens=len(entry["student_positions"]),
            )
        instance = cls()
        instance._teacher = teacher
        instance._path = Path(path).resolve(strict=True)
        instance._vocabulary = vocabulary
        instance._rows = rows
        instance._contexts = contexts
        instance._teacher_keys = frozenset(teacher_keys)
        instance._registry = copy.deepcopy(registry)
        instance._tensor_hashes = {}
        with safe_open(instance._path, framework="pt", device="cpu") as archive:
            for row in rows.values():
                value = archive.get_tensor(row.tensor_key)
                require(
                    value.dtype == torch.float32
                    and tuple(value.shape) == row.shape
                    and bool(torch.isfinite(value).all()),
                    "Finite FP32 full-vocabulary distillation target",
                )
                instance._tensor_hashes[row.key] = tree_hash(value)
        # The body PreservationTargets admitted, unchanged across this second read.
        teacher.validate(full=True)
        order = [e["key"] for e in entries]
        instance._manifest = dict(
            schema=BANK_SCHEMA,
            registry_schema=REGISTRY_SCHEMA,
            registry_sha256=expected_registry_sha256,
            teacher_bank=bank,
            source_commit=bank["source_commit"],
            original_base_sha256=bank["original_base_sha256"],
            student_rows_sha256=plan_hash([students[k] for k in order]),
            student_keys=order,
            distillation_rows=len(order),
            distillation_targets=sum(c["tokens"] for c in contexts.values()),
            tensor_bytes=receipt["tensor_bytes"],
            target_file_bytes=bank["target_file_bytes"],
            max_bytes=max_bytes,
            vocabulary=vocabulary,
            target_dtype=TARGET_DTYPE,
            temperature=TEMPERATURE,
            direction=DIRECTION,
            causal_layout=CAUSAL_LAYOUT,
            position_map=POSITION_MAP,
        )
        instance._integrity = instance._identity()
        return instance

    def _identity(self):
        return plan_hash(
            (
                self._manifest,
                self._registry,
                self._contexts,
                self._tensor_hashes,
                {k: asdict(r) for k, r in self._rows.items()},
                sorted(self._teacher_keys),
                str(self._path),
            )
        )

    def validate(self, *, full=False):
        """Registry and body identity; ``full`` also rehashes the whole body."""
        self._teacher.validate(full=full)
        require(self._identity() == self._integrity, "Owned distillation registry changed")

    def manifest(self):
        """A detached descriptor for an owner's objective; no token arrays."""
        self.validate()
        return copy.deepcopy(self._manifest)

    def keys(self):
        """Student keys in teacher-bank order."""
        return tuple(self._manifest["student_keys"])

    def __contains__(self, key):
        return key in self._rows

    def row(self, key):
        """The bound row of a registered student; an unknown key is an error."""
        self.validate()
        require(key in self._rows, "Unknown distillation row; no missing-target fallback")
        return self._rows[key]

    def window(self, rows):
        """The D rows of an ordered window of ``(key, supervised tokens)``, in order.

        A D row declares exactly its answer positions. Rows outside the registry
        are not D rows; the caller's complete schedule registry rejects unknown keys.
        """
        self.validate()
        result = []
        for key, tokens in rows:
            require(key not in self._teacher_keys, "A teacher row is never a training row")
            if key in self._rows:
                require(
                    self._contexts[key]["tokens"] == tokens,
                    "Registered distillation denominator mismatch",
                )
                result.append((key, tokens))
        require(result, "Positive distillation window needs D rows")
        return result

    def require_batch(self, key, batch):
        """The actual forwarded student batch must be the registered student row."""
        self.validate()
        require(key in self._rows, "Unknown distillation row")
        context = self._contexts[key]
        require(
            type(batch) is dict and set(batch) <= _BATCH_FIELDS,
            "Only registered causal batch fields",
        )
        for field in ("input_ids", "labels", "memory_ids"):
            expected = context[field]
            value = batch.get(field)
            require(
                isinstance(value, torch.Tensor)
                and value.dtype == torch.long
                and value.shape == (1, len(expected))
                and value.detach().cpu().tolist() == [list(expected)],
                f"Actual batch differs from registered {field}",
            )
        for field, length in (
            ("attention_mask", len(context["input_ids"])),
            ("memory_mask", len(context["memory_ids"])),
        ):
            mask = batch.get(field)
            require(
                mask is None
                or (
                    isinstance(mask, torch.Tensor)
                    and mask.shape == (1, length)
                    and bool((mask == 1).all())
                ),
                f"Actual batch differs from registered {field}",
            )

    def _target(self, row):
        with safe_open(self._path, framework="pt", device="cpu") as archive:
            value = archive.get_tensor(row.tensor_key)
        require(tree_hash(value) == self._tensor_hashes[row.key], "Selected target bytes changed")
        return value

    def teacher_log_probs(self, key):
        """``(s, targets)``: ``targets[k]`` is the teacher's FP32 log probabilities for the
        student's logit ``s[k]``; a fresh CPU copy read from the verified body."""
        row = self.row(key)
        return row.student_positions, self._target(row)

    def _aligned(self, key, logits):
        row = self.row(key)
        require(
            isinstance(logits, torch.Tensor)
            and logits.shape == (1, row.query_tokens, self._vocabulary),
            "Student causal extent/vocabulary changed",
        )
        target = self._target(row).to(device=logits.device, copy=True)[None]
        return logits[:, row.student_positions, :], target

    def kl_sum(self, key, logits):
        """Summed KL(teacher || student) over the row's answer positions, differentiable.

        ``logits`` are the student's query-position logits ``[1, query, vocabulary]``.
        """
        pred, target = self._aligned(key, logits)
        return full_vocab_kl_sum(pred, target, torch.ones_like(pred[..., 0], dtype=torch.bool))

    def kl_terms(self, key, logits):
        """Per-answer-position KL, detached FP32 on CPU (diagnostics by position type)."""
        pred, target = self._aligned(key, logits)
        mask = torch.eye(pred.shape[1], dtype=torch.bool, device=pred.device)
        with torch.no_grad():
            terms = [full_vocab_kl_sum(pred, target, mask[k][None]) for k in range(len(mask))]
        return torch.stack(terms).cpu()
