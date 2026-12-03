"""Prompt-to-latent distillation targets over PreservationTargets, on tiny hosts.

Banks are built by ``teacher_targets.build`` from a tiny Mistral teacher, at a tiny
and at the real 32,768-token vocabulary; malformed bodies are written by hand. The
rows mimic Phase B's layout in miniature (passage memory plus a latent prompt for the
student, the passage inline for the teacher). Synthetic rows and random weights: no
quality claim.
"""

import copy
import json
import os
from types import SimpleNamespace

import pytest
import torch
from safetensors.torch import load_file, save_file

from latent_workspace import distillation_targets as dt
from latent_workspace import teacher_targets as tt
from latent_workspace.execution import digest, plan_hash
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.objective_audit import full_vocab_kl_sum
from latent_workspace.optimizer_state import tree_hash
from latent_workspace.preservation_objective import PreservationTargets

BOS, EOS = 1, 2
PEAKED_HEAD = 400  # LM-like peaked teacher at 32,768; see tests/test_teacher_targets.py::host
VOCABULARIES = [43, 32768]


def device():
    value = os.environ.get("LTWS_TEST_DEVICE", "cpu")
    # The qualification devices; the teacher's RNG bracket covers CPU and CUDA only.
    assert value in ("cpu", "cuda"), value
    return value


@pytest.fixture(autouse=True)
def threads():
    before = torch.get_num_threads()
    torch.set_num_threads(2)
    yield
    torch.set_num_threads(before)


def mistral(vocab):
    from transformers import MistralConfig, MistralForCausalLM

    policy = os.environ.get("LTWS_CPU_MKLDNN_ENABLED")
    if policy is not None:
        torch.backends.mkldnn.enabled = policy == "1"
    torch.manual_seed(29)
    config = MistralConfig(
        vocab_size=vocab,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=3,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=64,
        attention_dropout=0.0,
        pad_token_id=0,
        sliding_window=None,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    model = MistralForCausalLM(config).to(device())
    if vocab > 1024:
        with torch.no_grad():
            model.lm_head.weight.mul_(PEAKED_HEAD)
    return model.eval()


def pairs(vocab, count=3):
    """D rows: a BoolQ-like (label, EOS) answer and SQuAD-like spans, one using the top
    token. The student holds ``[4, *passage]`` as memory; the teacher reads it inline."""
    top = vocab - 1
    result = []
    for i in range(count):
        passage = [10 + i, 11, 12, 13 + i][: 2 + i % 3]
        question = [20 + i, 21]
        answer = [[30, EOS], [31 + i, top, EOS], [32, 33, 34, EOS]][i % 3]
        latent = [BOS, 5, *question, 6]
        inline = [BOS, 7, *passage, 8, *question, 6]
        common = dict(split="train", language="en", item=f"item-{i}")
        student = dict(
            common,
            key=f"d/{i}",
            memory_ids=[4, *passage],
            input_ids=latent + answer,
            labels=[-100] * len(latent) + answer,
            supervised_tokens=len(answer),
        )
        teacher = dict(
            common,
            key=f"t/{i}",
            memory_ids=[],
            input_ids=inline + answer,
            labels=[-100] * len(inline) + answer,
            supervised_tokens=len(answer),
        )
        result.append(
            dict(
                student=student,
                teacher=teacher,
                student_positions=list(dt.answer_positions(len(latent), len(answer))),
                teacher_positions=list(dt.answer_positions(len(inline), len(answer))),
            )
        )
    return result


def load(path, receipt, teachers, students, registry, **kwargs):
    kwargs.setdefault("expected_receipt_plan_sha256", plan_hash(receipt))
    kwargs.setdefault("expected_registry_sha256", plan_hash(registry))
    return dt.DistillationTargets.load(path, receipt, teachers, students, registry, **kwargs)


def make_bank(tmp_path, vocab=43):
    model = mistral(vocab)
    d = pairs(vocab)
    registry = dt.student_registry(d, vocabulary=vocab)
    teachers = [p["teacher"] for p in d]
    students = [p["student"] for p in d]
    path = tmp_path / "D.safetensors"
    receipt, sentinels = tt.build(
        NativeMemoryCausalLM(model, cut=1),
        teachers,
        [t["key"] for t in teachers],
        path=path,
        vocabulary=vocab,
        device=device(),
        native_sha256=tree_hash(model.state_dict()),
        source_commit="d" * 40,
        teacher_policy="tiny inline teacher fixture; not a real teacher",
        expected_tensor_bytes=dt.forecast(registry)["tensor_bytes"],
        max_file_bytes=dt.MAX_BYTES,
    )
    model.eval()
    targets = load(path, receipt, teachers, students, registry)
    return SimpleNamespace(
        targets=targets,
        model=model,
        pairs=d,
        registry=registry,
        receipt=receipt,
        sentinels=sentinels,
        teachers=teachers,
        students=students,
        path=path,
        vocab=vocab,
    )


def student_logits(b, pair, cut=1, dtype=torch.float32):
    graph = NativeMemoryCausalLM(b.model, cut=cut).eval()
    with torch.no_grad():
        logits = graph(**tt.batch(pair["student"], device())).logits
    return logits.to(dtype).detach().requires_grad_(True)


def arguments(b):
    return dict(
        path=b.path,
        receipt=copy.deepcopy(b.receipt),
        teachers=copy.deepcopy(b.teachers),
        students=copy.deepcopy(b.students),
        registry=copy.deepcopy(b.registry),
    )


# -- registry -------------------------------------------------------------------


def test_position_helpers_follow_the_causal_layout():
    assert dt.answer_positions(5, 3) == (4, 5, 6)
    assert dt.causal_positions([-100, -100, 7, -100, 8]) == (1, 3)
    for bad in ((0, 2), (3, 0), (2.0, 1)):
        with pytest.raises(ValueError):
            dt.answer_positions(*bad)


def test_registry_maps_answer_tokens_between_layouts():
    d = pairs(43)
    registry = dt.student_registry(d, vocabulary=43)
    assert registry["schema"] == dt.REGISTRY_SCHEMA and registry["vocabulary"] == 43
    for pair, entry in zip(d, registry["rows"], strict=True):
        student, teacher = pair["student"], pair["teacher"]
        n = student["supervised_tokens"]
        s, t = entry["student_positions"], entry["teacher_positions"]
        assert s == [len(student["input_ids"]) - n - 1 + k for k in range(n)]
        assert t == [len(teacher["input_ids"]) - n - 1 + k for k in range(n)]
        assert [student["input_ids"][j + 1] for j in s] == [teacher["input_ids"][j + 1] for j in t]
        assert entry["key"] == student["key"] and entry["teacher_key"] == teacher["key"]
        assert entry["student_row_sha256"] == plan_hash(student)
        assert entry["teacher_context_sha256"] == plan_hash(teacher)
        assert entry["shape"] == [n, 43]
    assert dt.forecast(registry) == dict(rows=3, positions=9, position_bytes=172, tensor_bytes=1548)
    bare = [dict(student=p["student"], teacher=p["teacher"]) for p in d]
    assert dt.student_registry(bare, vocabulary=43) == registry


def _set(pair, side, **values):
    pair[side].update(values)


def _label_question(d, *, maps=False):
    """Label the first question token in both layouts: same IDs, same lengths, and the
    label-derived maps then reach into the prompt. ``maps`` passes them explicitly."""
    for side in ("student", "teacher"):
        row = d[0][side]
        row["labels"][row["input_ids"].index(20)] = 20
        row["supervised_tokens"] += 1
        if maps:
            d[0][f"{side}_positions"] = list(dt.causal_positions(row["labels"]))
        else:
            d[0].pop(f"{side}_positions")


def _trail(d, side, i=1):
    """An unlabelled token after the answer: the labels still match, the layout does not."""
    row = d[i][side]
    row["input_ids"].append(0)
    row["labels"].append(-100)
    d[i].pop(f"{side}_positions")


def _gap(d, i=2):
    """The second answer token unlabelled in both layouts: a hole inside the answer."""
    for side in ("student", "teacher"):
        row = d[i][side]
        row["labels"][len(row["labels"]) - 3] = -100
        row["supervised_tokens"] -= 1
        d[i].pop(f"{side}_positions")


STUDENT_SUFFIX = "Student answer is the contiguous suffix after the latent prompt"
TEACHER_SUFFIX = "Teacher answer is the contiguous suffix after the inline prompt"


@pytest.mark.parametrize(
    "mutate,match",
    [
        (lambda d: _set(d[0], "teacher", memory_ids=[4]), "No-memory targets"),
        (lambda d: _set(d[0], "student", memory_ids=[]), "holds its passage as memory"),
        (lambda d: _set(d[0], "student", split="dev"), "English train-only students"),
        (lambda d: _set(d[0], "teacher", language="ja"), "English train-only targets"),
        (lambda d: _set(d[0], "student", attention_mask=[1] * 6 + [0]), "No padded or cropped"),
        (lambda d: _set(d[0], "student", memory_mask=[1, 1, 0]), "No padded or cropped"),
        (lambda d: _set(d[0], "student", supervised_tokens=3), "Student answer count"),
        (lambda d: _set(d[0], "student", key="t/0"), "never a student row"),
        (lambda d: _set(d[1], "student", key="d/0"), "Unique student rows"),
        (lambda d: _set(d[1], "teacher", key="t/0"), "Unique teacher rows"),
        (lambda d: _set(d[2], "teacher", key="d/0"), "never a student row"),
        (lambda d: d[0].update(student_positions=[5, 6]), "student position map disagrees"),
        (lambda d: d[1].update(teacher_positions=[7, 8, 9]), "teacher position map disagrees"),
        (lambda d: d[0].update(extra=True), "A D row is its student"),
        # The design's layout: prompt, then the answer, labelled on the answer only.
        pytest.param(_label_question, STUDENT_SUFFIX, id="labelled question token"),
        pytest.param(
            lambda d: _label_question(d, maps=True),
            STUDENT_SUFFIX,
            id="labelled question token with renderer maps",
        ),
        pytest.param(
            lambda d: _trail(d, "student"), STUDENT_SUFFIX, id="token after student answer"
        ),
        pytest.param(
            lambda d: _trail(d, "teacher"), TEACHER_SUFFIX, id="token after teacher answer"
        ),
        pytest.param(_gap, STUDENT_SUFFIX, id="gap inside the answer"),
    ],
)
def test_registry_rejects_rows_it_cannot_bind(mutate, match):
    d = pairs(43)
    mutate(d)
    with pytest.raises(ValueError, match=match):
        dt.student_registry(d, vocabulary=43)


def test_registry_requires_identical_answers_in_both_layouts():
    d = pairs(43)
    student = d[1]["student"]
    student["input_ids"][-2] = student["labels"][-2] = 41
    with pytest.raises(ValueError, match="Answer IDs differ"):
        dt.student_registry(d, vocabulary=43)
    d = pairs(43)
    student = d[2]["student"]
    student["labels"][-4] = -100
    student["supervised_tokens"] = 3
    with pytest.raises(ValueError, match="answer lengths differ"):
        dt.student_registry(d, vocabulary=43)


def test_bank_bytes_are_capped_at_the_real_vocabulary():
    assert dt.MAX_BYTES == 2_147_483_648
    assert tt.target_bytes(1, 32768) == 131072
    assert tt.target_bytes(6850, 32768) < dt.MAX_BYTES  # PHASE_B.md's estimate, ~0.84 GiB
    # 16,384 positions fill the payload cap exactly; the file's header is not capped.
    assert tt.target_bytes(16384, 32768) == dt.MAX_BYTES
    d = pairs(32768)
    registry = dt.student_registry(d, vocabulary=32768)
    assert dt.forecast(registry)["tensor_bytes"] == 9 * 131072
    dt.student_registry(d, vocabulary=32768, max_bytes=9 * 131072)
    with pytest.raises(ValueError, match="Distillation bank byte cap"):
        dt.student_registry(d, vocabulary=32768, max_bytes=9 * 131072 - 1)


# -- the loaded bank -------------------------------------------------------------


@pytest.mark.parametrize("vocab", VOCABULARIES)
def test_kl_sum_is_full_vocab_kl_at_the_mapped_positions(vocab, tmp_path):
    b = make_bank(tmp_path, vocab)
    assert all(s["bitwise_log_probabilities"] for s in b.sentinels)
    for pair, entry in zip(b.pairs, b.registry["rows"], strict=True):
        key, s = pair["student"]["key"], entry["student_positions"]
        data = tt.batch(pair["teacher"], device())
        with torch.no_grad():
            teacher = b.model(
                data["input_ids"], attention_mask=data["attention_mask"], use_cache=False
            ).logits
        active = data["labels"][:, 1:] != -100
        reference = teacher[:, :-1][active].float().log_softmax(-1).cpu()
        positions, stored = b.targets.teacher_log_probs(key)
        assert positions == tuple(s) and torch.equal(stored, reference)
        logits = student_logits(b, pair)
        kl = b.targets.kl_sum(key, logits)
        target = reference.to(logits.device)[None]
        mask = torch.ones(1, len(s), dtype=torch.bool, device=logits.device)
        assert torch.equal(kl, full_vocab_kl_sum(logits[:, s], target, mask))
        student = logits[0, s].detach().float().log_softmax(-1).cpu()
        manual = (reference.exp() * (reference - student)).sum()
        assert torch.allclose(kl.detach().cpu(), manual, rtol=1e-5, atol=1e-6)
        assert kl.item() > 0
        (grad,) = torch.autograd.grad(kl, logits)
        mapped = torch.zeros(logits.shape[1], dtype=torch.bool, device=grad.device)
        mapped[s] = True
        assert torch.count_nonzero(grad[0, ~mapped]) == 0
        assert all(bool(grad[0, j].abs().sum() > 0) for j in s)
        terms = b.targets.kl_terms(key, logits)
        assert terms.shape == (len(s),) and terms.dtype == torch.float32
        assert terms.device.type == "cpu" and not terms.requires_grad
        assert torch.allclose(terms.sum(), kl.detach().cpu(), rtol=1e-5, atol=1e-6)


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
@pytest.mark.parametrize("vocab", VOCABULARIES)
def test_kl_is_the_preservation_kl_of_the_teacher_row(vocab, dtype, tmp_path):
    """Composition: the D term is PreservationTargets.kl_sum of the teacher row, with the
    student's answer logits placed at the teacher's positions; bitwise, gradient too."""
    b = make_bank(tmp_path, vocab)
    plain = PreservationTargets.load(
        b.path,
        b.receipt,
        b.teachers,
        [t["key"] for t in b.teachers],
        expected_receipt_plan_sha256=plan_hash(b.receipt),
    )
    assert b.targets.manifest()["teacher_bank"] == plain.manifest()
    for pair, entry in zip(b.pairs, b.registry["rows"], strict=True):
        logits = student_logits(b, pair, dtype=dtype)
        positions = torch.tensor(entry["teacher_positions"], device=logits.device)
        placed = logits.new_zeros(1, len(pair["teacher"]["input_ids"]), vocab).index_copy(
            1, positions, logits[:, entry["student_positions"]]
        )
        expected = plain.kl_sum(pair["teacher"]["key"], placed)
        actual = b.targets.kl_sum(pair["student"]["key"], logits)
        assert torch.equal(actual, expected)
        (left,) = torch.autograd.grad(actual, logits)
        (right,) = torch.autograd.grad(expected, logits)
        assert torch.equal(left, right)


def test_one_bank_serves_every_cut(tmp_path):
    """The teacher bank is cut-independent; the student's KL is measured per cut."""
    b = make_bank(tmp_path)
    before = b.targets.manifest()
    totals = {}
    for cut in (0, 1, 2):
        totals[cut] = sum(
            b.targets.kl_sum(p["student"]["key"], student_logits(b, p, cut)).detach().item()
            for p in b.pairs
        )
    assert len(set(totals.values())) == 3 and all(v > 0 for v in totals.values())
    assert b.targets.manifest() == before


def test_teacher_log_probs_are_verified_copies(tmp_path):
    b = make_bank(tmp_path)
    stored = load_file(b.path)
    for i, pair in enumerate(b.pairs):
        key = pair["student"]["key"]
        positions, value = b.targets.teacher_log_probs(key)
        assert positions == tuple(b.registry["rows"][i]["student_positions"])
        assert torch.equal(value, stored[str(i)]) and value.dtype == torch.float32
        value.zero_()
        assert torch.equal(b.targets.teacher_log_probs(key)[1], stored[str(i)])
        assert b.targets.row(key).tensor_key == str(i)
        assert b.targets.row(key).teacher_key == pair["teacher"]["key"]


def test_window_selects_d_rows_with_their_answer_counts(tmp_path):
    b = make_bank(tmp_path)
    d = [(p["student"]["key"], p["student"]["supervised_tokens"]) for p in b.pairs]
    assert b.targets.window([("ce/0", 5), d[0], ("p/0", 3), d[2]]) == [d[0], d[2]]
    assert b.targets.window(d) == d
    with pytest.raises(ValueError, match="denominator mismatch"):
        b.targets.window([(d[0][0], d[0][1] + 1)])
    with pytest.raises(ValueError, match="teacher row is never a training row"):
        b.targets.window([d[0], ("t/0", 2)])
    with pytest.raises(ValueError, match="needs D rows"):
        b.targets.window([("ce/0", 5)])
    assert b.targets.keys() == ("d/0", "d/1", "d/2")
    assert "d/0" in b.targets and "t/0" not in b.targets and "ce/0" not in b.targets


def test_require_batch_binds_the_forwarded_student(tmp_path):
    b = make_bank(tmp_path)
    student = b.pairs[1]["student"]
    key = student["key"]
    data = tt.batch(student, device())
    b.targets.require_batch(key, data)
    b.targets.require_batch(key, {k: v for k, v in data.items() if not k.endswith("mask")})

    def changed(field, value):
        return dict(data, **{field: value})

    cases = [
        (changed("memory_ids", data["memory_ids"] + 1), "registered memory_ids"),
        ({k: v for k, v in data.items() if not k.startswith("memory")}, "registered memory_ids"),
        (changed("labels", data["labels"].roll(1, 1)), "registered labels"),
        (changed("input_ids", data["input_ids"].int()), "registered input_ids"),
        (changed("attention_mask", torch.zeros_like(data["attention_mask"])), "attention_mask"),
        (changed("memory_mask", data["memory_mask"][:, :-1]), "registered memory_mask"),
        (changed("position_ids", data["input_ids"]), "Only registered causal batch fields"),
        (tt.batch(b.pairs[1]["teacher"], device()), "registered input_ids"),
    ]
    for batch, match in cases:
        with pytest.raises(ValueError, match=match):
            b.targets.require_batch(key, batch)
    for unknown in ("t/1", "ce/0"):
        with pytest.raises(ValueError, match="Unknown distillation row"):
            b.targets.require_batch(unknown, data)


def test_kl_sum_rejects_unknown_rows_and_changed_extent(tmp_path):
    b = make_bank(tmp_path)
    logits = student_logits(b, b.pairs[0])
    for unknown in ("t/0", "ce/0"):
        with pytest.raises(ValueError, match="Unknown distillation row"):
            b.targets.kl_sum(unknown, logits)
    for bad in (
        torch.cat([logits, logits[:, :1]], 1),
        logits[..., :-1],
        logits.expand(2, -1, -1),
        logits[0],
    ):
        with pytest.raises(ValueError, match="Student causal extent/vocabulary changed"):
            b.targets.kl_sum("d/0", bad)
    with pytest.raises(ValueError, match="Student causal extent/vocabulary changed"):
        b.targets.kl_sum("d/1", logits)  # another row's extent


# -- admission --------------------------------------------------------------------


def _shift(positions):
    return [p + 1 for p in positions]


def _trail_rehashed(args, i=1):
    """A token after student ``i``'s answer, its registry entry rehashed by hand: the
    maps are unchanged, so only the layout rule can reject it."""
    student = args["students"][i]
    student["input_ids"].append(0)
    student["labels"].append(-100)
    args["registry"]["rows"][i]["student_row_sha256"] = plan_hash(student)


def _reregister(args, mutate):
    """A registry built from other teacher rendering, pinned in its own right."""
    d = [
        dict(student=s, teacher=copy.deepcopy(t))
        for s, t in zip(args["students"], args["teachers"])
    ]
    mutate(d)
    args["registry"] = dt.student_registry(d, vocabulary=args["registry"]["vocabulary"])


LOAD_CASES = {
    "student content": (
        lambda a: a["students"][1]["memory_ids"].__setitem__(0, 9),
        "Student row content changed",
    ),
    "student metadata": (
        lambda a: a["students"][0].update(item="other"),
        "Student row content changed",
    ),
    "student position map": (
        lambda a: a["registry"]["rows"][1].update(
            student_positions=_shift(a["registry"]["rows"][1]["student_positions"])
        ),
        "position map changed",
    ),
    "teacher position map": (
        lambda a: a["registry"]["rows"][2].update(
            teacher_positions=_shift(a["registry"]["rows"][2]["teacher_positions"])
        ),
        "position map changed",
    ),
    "non-contiguous registry map": (
        lambda a: a["registry"]["rows"][2].update(student_positions=[4, 5, 6, 8]),
        "Contiguous answer position maps",
    ),
    "student token after the answer": (_trail_rehashed, STUDENT_SUFFIX),
    "registry teacher context": (
        lambda a: a["registry"]["rows"][2].update(teacher_context_sha256="0" * 64),
        "Teacher context changed",
    ),
    "teacher rendering": (
        lambda a: _reregister(a, lambda d: d[1]["teacher"]["input_ids"].__setitem__(1, 9)),
        "Teacher context changed",
    ),
    "registry shape": (
        lambda a: a["registry"]["rows"][0].update(shape=[2, 44]),
        "Distillation target shape",
    ),
    "teacher row": (
        lambda a: a["teachers"][0]["input_ids"].__setitem__(1, 9),
        "Teacher context changed",
    ),
    "teacher row and registry": (
        lambda a: (
            a["teachers"][0]["input_ids"].__setitem__(1, 9),
            _reregister(a, lambda d: None),
        ),
        "Complete registry input identity",  # the bank's receipt still binds the old row
    ),
    "receipt row hash": (
        lambda a: a["receipt"]["rows"][0].update(row_sha256="0" * 64),
        "Complete row content mismatch",
    ),
    "registry vocabulary": (
        lambda a: a.update(
            registry=dt.student_registry(
                [dict(student=s, teacher=t) for s, t in zip(a["students"], a["teachers"])],
                vocabulary=44,
            )
        ),
        "Registry/bank vocabulary",
    ),
    "missing student": (lambda a: a["students"].pop(), "cover the registry exactly"),
    "extra student": (
        lambda a: a["students"].append(dict(a["students"][0], key="ce/0")),
        "cover the registry exactly",
    ),
    "duplicate student": (
        lambda a: a["students"].append(a["students"][0]),
        "Unique student rows",
    ),
    "teacher order": (lambda a: a["teachers"].reverse(), "every teacher row in bank order"),
    "missing teacher": (lambda a: a["teachers"].pop(), "every teacher row in bank order"),
    "registry schema": (lambda a: a["registry"].update(extra=1), "Student registry schema"),
    "registry policy": (
        lambda a: a["registry"].update(direction="student_to_teacher"),
        "Student registry policy",
    ),
    "registry dtype": (
        lambda a: a["registry"].update(target_dtype="bfloat16"),
        "Student registry policy",
    ),
}


@pytest.mark.parametrize("case", sorted(LOAD_CASES))
def test_load_rejects_changed_rows_and_registries(case, tmp_path):
    b = make_bank(tmp_path)
    mutate, match = LOAD_CASES[case]
    args = arguments(b)
    mutate(args)
    with pytest.raises(ValueError, match=match):
        load(args["path"], args["receipt"], args["teachers"], args["students"], args["registry"])


def test_load_requires_both_pins_from_outside(tmp_path):
    b = make_bank(tmp_path)
    args = arguments(b)
    positional = (args["path"], args["receipt"], args["teachers"], args["students"])
    with pytest.raises(ValueError, match="Pinned student registry mismatch"):
        load(*positional, args["registry"], expected_registry_sha256="0" * 64)
    with pytest.raises(ValueError, match="Pinned target receipt mismatch"):
        load(*positional, args["registry"], expected_receipt_plan_sha256="0" * 64)
    with pytest.raises(ValueError, match="lowercase content digest"):
        load(*positional, args["registry"], expected_registry_sha256="A" * 64)


def forge(tmp_path, b, tensors, *, pad=False, **receipt_changes):
    """A self-consistent receipt for a hand-written body; ``pad`` lifts the file above
    the FP32 census so that the tensor checks, not the byte census, are what reject."""
    path = tmp_path / "forged.safetensors"
    metadata = {"pad": "0" * b.receipt["tensor_bytes"]} if pad else None
    save_file(tensors, str(path), metadata=metadata)
    receipt = copy.deepcopy(b.receipt)
    receipt["rows"] = [
        dict(r, shape=list(tensors[r["index"]].shape)) if r["index"] in tensors else r
        for r in receipt["rows"]
    ]
    receipt.update(bytes=path.stat().st_size, sha256=digest(path), **receipt_changes)
    return path, receipt


def _top_k(value, k=8):
    kept = value >= value.topk(k, -1).values[:, -1:]
    return torch.where(kept, value, float("-inf")).log_softmax(-1)


BODY_CASES = {
    "top-k columns": (
        lambda v: {k: x[:, :8].log_softmax(-1) for k, x in v.items()},
        {},
        "Full-vocabulary causal target shape/count",
    ),
    "top-k masked to -inf": (
        lambda v: {k: _top_k(x) for k, x in v.items()},
        {},
        "Finite detached FP32 full-vocabulary targets",
    ),
    "float64": (
        lambda v: {k: x.double() for k, x in v.items()},
        {},
        "Finite detached FP32 full-vocabulary targets",
    ),
    "bfloat16": (
        lambda v: {k: x.bfloat16() for k, x in v.items()},
        dict(pad=True),
        "Finite detached FP32 full-vocabulary targets",
    ),
    "unnormalised": (
        lambda v: {k: x + 1e-3 for k, x in v.items()},
        {},
        "Normalized teacher log probabilities",
    ),
    "missing tensor": (
        lambda v: {k: x for k, x in v.items() if k != "2"},
        dict(pad=True),
        "Exact tensor keys",
    ),
    "extra tensor": (lambda v: dict(v, **{"3": v["0"].clone()}), {}, "Exact tensor keys"),
    "receipt says bfloat16": (lambda v: v, dict(target_dtype="bfloat16"), "Uncompressed FP32"),
}


@pytest.mark.parametrize("case", sorted(BODY_CASES))
def test_load_rejects_top_k_and_compressed_bodies(case, tmp_path):
    b = make_bank(tmp_path)
    change, options, match = BODY_CASES[case]
    path, receipt = forge(tmp_path, b, change(load_file(b.path)), **options)
    with pytest.raises(ValueError, match=match):
        load(path, receipt, b.teachers, b.students, b.registry)


def test_load_rejects_a_corrupted_body(tmp_path):
    b = make_bank(tmp_path)
    data = bytearray(b.path.read_bytes())
    data[-5] ^= 1
    corrupted = tmp_path / "corrupted.safetensors"
    corrupted.write_bytes(bytes(data))
    with pytest.raises(ValueError, match="Frozen target body identity"):
        load(corrupted, b.receipt, b.teachers, b.students, b.registry)


def test_byte_cap_is_checked_before_the_body_is_read(tmp_path):
    """An absent body: each rejection below happens before any read."""
    b = make_bank(tmp_path)
    absent = tmp_path / "absent"
    for cap in (100, b.receipt["tensor_bytes"] - 1):
        with pytest.raises(ValueError, match="Distillation bank byte cap"):
            load(absent, b.receipt, b.teachers, b.students, b.registry, max_bytes=cap)
    for value in (b.receipt["tensor_bytes"] + 4, None, float(b.receipt["tensor_bytes"])):
        receipt = dict(b.receipt, tensor_bytes=value)
        match = "payload forecast" if type(value) is int else "Distillation bank byte cap"
        with pytest.raises(ValueError, match=match):
            load(absent, receipt, b.teachers, b.students, b.registry)
    for cap in (0, 2.0**31):
        with pytest.raises(ValueError, match="Positive distillation byte cap"):
            load(b.path, b.receipt, b.teachers, b.students, b.registry, max_bytes=cap)


def test_one_byte_cap_admits_the_same_bank_at_both_ends(tmp_path):
    """The registry and the load cap the same quantity, the FP32 payload: a bank whose
    registry fits the cap exactly loads under it, although its file adds a header."""
    b = make_bank(tmp_path)
    payload = dt.forecast(b.registry)["tensor_bytes"]
    assert payload == b.receipt["tensor_bytes"] == 1548 < b.receipt["bytes"]
    assert dt.student_registry(b.pairs, vocabulary=43, max_bytes=payload) == b.registry
    targets = load(b.path, b.receipt, b.teachers, b.students, b.registry, max_bytes=payload)
    manifest = targets.manifest()
    assert manifest["max_bytes"] == manifest["tensor_bytes"] == payload
    assert manifest["target_file_bytes"] == b.receipt["bytes"]
    with pytest.raises(ValueError, match="Distillation bank byte cap"):
        dt.student_registry(b.pairs, vocabulary=43, max_bytes=payload - 1)
    with pytest.raises(ValueError, match="Distillation bank byte cap"):
        load(b.path, b.receipt, b.teachers, b.students, b.registry, max_bytes=payload - 1)


def test_body_changes_after_admission_are_rejected(tmp_path):
    b = make_bank(tmp_path)
    logits = student_logits(b, b.pairs[0])
    b.targets.kl_sum("d/0", logits)
    stat = b.path.stat()
    b.path.write_bytes(b.path.read_bytes())
    os.utime(b.path, ns=(stat.st_atime_ns, stat.st_mtime_ns + 10**9))
    with pytest.raises(ValueError, match="Target file changed"):
        b.targets.validate()
    with pytest.raises(ValueError, match="Target file changed"):
        b.targets.kl_sum("d/0", logits)


def test_manifest_binds_the_bank_for_an_owner(tmp_path):
    b = make_bank(tmp_path)
    m = b.targets.manifest()
    assert m["schema"] == dt.BANK_SCHEMA and m["registry_schema"] == dt.REGISTRY_SCHEMA
    assert m["registry_sha256"] == plan_hash(b.registry)
    assert m["teacher_bank"]["schema"] == "ltws-owned-preservation-targets-v1"
    assert m["teacher_bank"]["eligible_keys"] == ["t/0", "t/1", "t/2"]
    assert m["source_commit"] == "d" * 40
    assert m["original_base_sha256"] == m["teacher_bank"]["original_base_sha256"]
    assert m["original_base_sha256"] == tree_hash(b.model.state_dict())
    assert m["student_keys"] == ["d/0", "d/1", "d/2"] and m["student_rows_sha256"] == plan_hash(
        b.students
    )
    assert m["distillation_rows"] == 3 and m["distillation_targets"] == 9
    assert m["tensor_bytes"] == 9 * 43 * 4 == b.receipt["tensor_bytes"]
    assert m["target_file_bytes"] == b.receipt["bytes"] and m["max_bytes"] == dt.MAX_BYTES
    assert (m["vocabulary"], m["target_dtype"], m["temperature"]) == (43, "float32", 1.0)
    assert m["direction"] == "teacher_to_student"
    assert "input_ids" not in json.dumps(m)
    m["student_keys"].append("x")
    assert b.targets.manifest()["student_keys"] == ["d/0", "d/1", "d/2"]
    b.registry["rows"][0]["shape"] = [0, 0]  # the caller's copy; the bank holds its own
    b.students[0]["memory_ids"].append(5)
    b.targets.validate(full=True)
    b.targets._contexts["d/0"]["tokens"] = 99
    with pytest.raises(ValueError, match="Owned distillation registry changed"):
        b.targets.validate()
