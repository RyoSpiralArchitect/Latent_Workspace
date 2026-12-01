"""The native owner's v3 mode: CE + preservation KL + KL-only distillation (V26 Phase B).

Tiny Mistral hosts, a synthetic preservation (P) bank over three CE rows, and a
distillation (D) bank built by ``teacher_targets.build`` from the same host over
three prompt-to-latent pairs. Window: CE, P and D rows interleaved. Arithmetic,
classification, cursors, receipts, checkpoints and refusals; no quality claim.
"""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch
from safetensors.torch import load_file, save_file
from test_distillation_targets import pairs
from torch.nn import functional as F

from latent_workspace import distillation_objective as do
from latent_workspace import distillation_targets as dt
from latent_workspace import preservation_objective as po
from latent_workspace import teacher_targets as tt
from latent_workspace.execution import digest, plan_hash
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.native_owner import (
    DISTILLATION_FORMAT,
    NativeFullUpdateOwner,
    NativeOptimizerConfig,
    native_optimizer,
)
from latent_workspace.offload import CompleteCPUWindow
from latent_workspace.optimizer_state import restore_rng, rng_state, tree_hash

VOCAB = 43
SOURCE = "1" * 40
CUTS = (2, 4, 6, 8, 12, 16)
# CE rows: two P-eligible rows and one world row with memory (CE only).
CE_ROWS = [
    dict(
        key="a",
        input_ids=[1, 11, 12, 13, 2],
        labels=[-100, -100, 12, -100, 2],
        memory_ids=[],
        supervised_tokens=2,
    ),
    dict(
        key="b",
        input_ids=[1, 16, 2],
        labels=[-100, -100, 2],
        memory_ids=[],
        supervised_tokens=1,
    ),
    dict(
        key="w",
        input_ids=[1, 11, 12, 13, 2],
        labels=[-100, -100, 12, 13, 2],
        memory_ids=[2, 3, 4],
        supervised_tokens=3,
    ),
]
CE_ROWS = [dict(r, split="train", language="en") for r in CE_ROWS]
P_KEYS = ["a", "b"]
D_PAIRS = pairs(VOCAB)
D_ROWS = [p["student"] for p in D_PAIRS]  # d/0, d/1, d/2: 2, 3 and 4 answer tokens
TEACHERS = [p["teacher"] for p in D_PAIRS]
ROWS = {r["key"]: r for r in CE_ROWS + D_ROWS}
WINDOW = ["a", "d/0", "w", "d/1", "b", "d/2"]
N, NP, ND = 6, 3, 9
# A second window: another row order, P rows reversed, another D subset (Nd 7), the
# same CE and P token sums, so only a per-window reclassification tells them apart.
OTHER = ["b", "d/2", "w", "a", "d/1"]
REDO = ["d/0", "a"]


def device():
    value = os.environ.get("LTWS_TEST_DEVICE", "cpu")
    assert value in ("cpu", "cuda"), value
    if value == "cuda":
        assert torch.cuda.is_available(), "CUDA qualification cannot silently skip"
    return value


@pytest.fixture(autouse=True)
def threads():
    previous = torch.get_num_threads()
    torch.set_num_threads(2)
    yield
    torch.set_num_threads(previous)


def host(layers, dtype):
    from transformers import MistralConfig, MistralForCausalLM

    policy = os.environ.get("LTWS_CPU_MKLDNN_ENABLED")
    if policy is not None:
        torch.backends.mkldnn.enabled = policy == "1"
    torch.manual_seed(31)
    config = MistralConfig(
        vocab_size=VOCAB,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=layers,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=64,
        attention_dropout=0.0,
        pad_token_id=0,
        sliding_window=None,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    return MistralForCausalLM(config).to(device=device(), dtype=dtype).eval()


def p_bank(root, base, *, registry=CE_ROWS):
    """Synthetic, deliberately nonzero P targets (not an original-host teacher claim)."""
    path = root / "P.safetensors"
    receipt_path = root / "P.json"
    if not path.exists():
        tensors = {
            str(i): (
                torch.arange(ROWS[k]["supervised_tokens"] * VOCAB, dtype=torch.float32).reshape(
                    -1, VOCAB
                )
                / VOCAB
            ).log_softmax(-1)
            for i, k in enumerate(P_KEYS)
        }
        save_file(tensors, path)
        receipt = dict(
            bytes=path.stat().st_size,
            sha256=digest(path),
            input_sha256=plan_hash(registry),
            native_sha256=base,
            source_commit=SOURCE,
            target_dtype="float32",
            temperature=1.0,
            vocabulary=VOCAB,
            tensor_bytes=sum(v.numel() * 4 for v in tensors.values()),
            teacher_policy="synthetic full-vocabulary fixture, not a real teacher",
            rows=[
                dict(
                    index=str(i),
                    key=k,
                    row_sha256=plan_hash(ROWS[k]),
                    shape=list(tensors[str(i)].shape),
                    supervised_tokens=ROWS[k]["supervised_tokens"],
                )
                for i, k in enumerate(P_KEYS)
            ],
        )
        receipt_path.write_text(json.dumps(receipt))
    receipt = json.loads(receipt_path.read_text())
    return po.PreservationTargets.load(
        path, receipt, registry, P_KEYS, expected_receipt_plan_sha256=plan_hash(receipt)
    )


def d_bank(root, model, base):
    """The inline teacher is the original host itself (cut-independent native bypass)."""
    path = root / "D.safetensors"
    receipt_path = root / "D.json"
    registry = dt.student_registry(D_PAIRS, vocabulary=VOCAB)
    if not path.exists():
        receipt, sentinels = tt.build(
            NativeMemoryCausalLM(model, cut=1),
            TEACHERS,
            [t["key"] for t in TEACHERS],
            path=path,
            vocabulary=VOCAB,
            device=device(),
            native_sha256=base,
            source_commit=SOURCE,
            teacher_policy="tiny inline teacher fixture; not a real teacher",
            expected_tensor_bytes=dt.forecast(registry)["tensor_bytes"],
            max_file_bytes=dt.MAX_BYTES,
        )
        assert all(s["bitwise_log_probabilities"] for s in sentinels)
        receipt_path.write_text(json.dumps(receipt))
    receipt = json.loads(receipt_path.read_text())
    return dt.DistillationTargets.load(
        path,
        receipt,
        TEACHERS,
        D_ROWS,
        registry,
        expected_receipt_plan_sha256=plan_hash(receipt),
        expected_registry_sha256=plan_hash(registry),
    )


def setup(
    root,
    *,
    layers=3,
    cut=1,
    dtype=torch.float32,
    lambda_p=1.0,
    lambda_d=1.0,
    mode="distillation",
    p_registry=CE_ROWS,
):
    """A fresh host (same seed, same original), its banks (built once per ``root``)
    and an owner in ``mode``: "distillation" (v3), "preservation" (v2) or "ce" (v1)."""
    model = host(layers, dtype)
    base = tree_hash(model.state_dict())
    root = Path(root) / f"{layers}-{str(dtype).split('.')[-1]}"
    root.mkdir(parents=True, exist_ok=True)
    preservation = p_bank(root, base, registry=p_registry)
    distillation = d_bank(root, model, base)
    model.requires_grad_(True)
    graph = NativeMemoryCausalLM(model, cut=cut).train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    config = NativeOptimizerConfig(learning_rate=1e-3, weight_decay=0.01, max_grad_norm=0.1)
    objective = {
        "distillation": lambda: do.objective(lambda_p, preservation, lambda_d, distillation),
        "preservation": lambda: po.objective(lambda_p, preservation),
        "ce": lambda: po.objective(0),
    }[mode]()
    contract = dict(
        source_commit=SOURCE,
        original_base_sha256=base,
        data_sha256=plan_hash(list(ROWS.values())),
        objective=objective,
    )
    owner = NativeFullUpdateOwner(
        graph,
        config=config,
        run_contract=contract,
        preservation=None if mode == "ce" else preservation,
        distillation=distillation if mode == "distillation" else None,
    )
    return SimpleNamespace(
        owner=owner,
        P=preservation,
        D=distillation,
        root=root,
        contract=contract,
    )


def declared(keys):
    return [(k, ROWS[k]["supervised_tokens"]) for k in keys]


def update(owner, keys=WINDOW):
    owner.begin_window(declared(keys))
    receipts = [owner.accumulate(k, tt.batch(ROWS[k], device())) for k in keys]
    return receipts, owner.step()


def restore(fresh, payload, **overrides):
    kwargs = dict(
        config=fresh.owner.config,
        expected_run_contract=fresh.owner.run_contract,
        expected_state_sha256=tree_hash(payload),
        preservation=fresh.owner.preservation,
        distillation=fresh.owner.distillation,
    )
    kwargs.update(overrides)
    return NativeFullUpdateOwner.restore(fresh.owner.graph, payload, **kwargs)


def untouched(owner):
    return tree_hash(owner.model.state_dict()), tree_hash(rng_state())


# -- the objective -----------------------------------------------------------------


def test_objective_binds_both_banks_and_both_coefficients(tmp_path):
    s = setup(tmp_path)
    value = do.objective(1, s.P, 1, s.D)
    assert value == s.contract["objective"]
    assert value["schema"] == do.SCHEMA == "ltws-native-ce-preservation-distillation-kl-v1"
    assert value["ce"] == dict(normalization="whole_window_ce_tokens_excluding_distillation_rows")
    assert value["preservation"] == dict(
        coefficient=1.0,
        normalization="whole_window_preservation_tokens",
        direction="teacher_to_student",
        bank=s.P.manifest(),
    )
    assert value["distillation"] == dict(
        coefficient=1.0,
        normalization="whole_window_distillation_positions",
        direction="teacher_to_student",
        gold_nll="recorded_not_added",
        bank=s.D.manifest(),
    )
    assert type(value["preservation"]["coefficient"]) is float
    assert do.validate_objective(value) is True
    zero = do.objective(0.5, s.P, 0, s.D)
    assert zero["distillation"]["coefficient"] == 0.0 and do.validate_objective(zero)
    # The v2 validator never reads a v3 descriptor as its own.
    with pytest.raises(ValueError, match="Unknown objective"):
        po.validate_objective(value)


@pytest.mark.parametrize(
    "arguments,match",
    [
        ((0, "P", 1, "D"), "Positive finite preservation"),
        ((-1, "P", 1, "D"), "Positive finite preservation"),
        ((float("nan"), "P", 1, "D"), "Positive finite preservation"),
        ((float("inf"), "P", 1, "D"), "Positive finite preservation"),
        ((True, "P", 1, "D"), "Positive finite preservation"),
        ((1, "P", -1, "D"), "Nonnegative finite distillation"),
        ((1, "P", float("nan"), "D"), "Nonnegative finite distillation"),
        ((1, "P", float("inf"), "D"), "Nonnegative finite distillation"),
        ((1, "P", True, "D"), "Nonnegative finite distillation"),
        ((1, "P", "1", "D"), "Nonnegative finite distillation"),
        ((1, None, 1, "D"), "Owned preservation targets required"),
        ((1, "D", 1, "D"), "Owned preservation targets required"),
        ((1, "P", 1, None), "Owned distillation targets required"),
        ((1, "P", 1, "P"), "Owned distillation targets required"),
    ],
)
def test_objective_construction_refusals(arguments, match, tmp_path):
    s = setup(tmp_path)
    banks = {"P": s.P, "D": s.D, None: None}
    lambda_p, p, lambda_d, d = arguments
    with pytest.raises(ValueError, match=match):
        do.objective(lambda_p, banks[p], lambda_d, banks[d])


def _drop(value, *path):
    *head, last = path
    for key in head:
        value = value[key]
    value.pop(last)


def _put(value, *path_and_item):
    *path, item = path_and_item
    *head, last = path
    for key in head:
        value = value[key]
    value[last] = item


VALIDATE_CASES = {
    "extra key": (lambda v: _put(v, "extra", 1), "Unknown objective"),
    "missing term": (lambda v: _drop(v, "distillation"), "Unknown objective"),
    "schema": (lambda v: _put(v, "schema", po.SCHEMA), "Unknown objective"),
    "ce over all rows": (
        lambda v: _put(v, "ce", "normalization", "whole_window_supervised_tokens"),
        "CE normalization excludes distillation rows",
    ),
    "ce extra field": (lambda v: _put(v, "ce", "extra", 1), "CE normalization"),
    "preservation off": (
        lambda v: _put(v, "preservation", "coefficient", 0),
        "Positive finite preservation",
    ),
    "preservation nan": (
        lambda v: _put(v, "preservation", "coefficient", float("nan")),
        "Positive finite preservation",
    ),
    "preservation per row": (
        lambda v: _put(v, "preservation", "normalization", "per_row"),
        "Preservation normalization/target policy",
    ),
    "preservation direction": (
        lambda v: _put(v, "preservation", "direction", "student_to_teacher"),
        "Preservation normalization/target policy",
    ),
    "preservation bank schema": (
        lambda v: _put(v, "preservation", "bank", "schema", dt.BANK_SCHEMA),
        "Preservation normalization/target policy",
    ),
    "preservation missing field": (
        lambda v: _drop(v, "preservation", "direction"),
        "Preservation term schema",
    ),
    "distillation negative": (
        lambda v: _put(v, "distillation", "coefficient", -0.5),
        "Nonnegative finite distillation",
    ),
    "distillation inf": (
        lambda v: _put(v, "distillation", "coefficient", float("inf")),
        "Nonnegative finite distillation",
    ),
    "distillation per row": (
        lambda v: _put(v, "distillation", "normalization", "per_row"),
        "Distillation normalization/target policy",
    ),
    "distillation direction": (
        lambda v: _put(v, "distillation", "direction", "student_to_teacher"),
        "Distillation normalization/target policy",
    ),
    "gold NLL added": (
        lambda v: _put(v, "distillation", "gold_nll", "added"),
        "Distillation normalization/target policy",
    ),
    "distillation bank schema": (
        lambda v: _put(v, "distillation", "bank", "schema", po.BANK_SCHEMA),
        "Distillation normalization/target policy",
    ),
    "distillation missing gold policy": (
        lambda v: _drop(v, "distillation", "gold_nll"),
        "Distillation term schema",
    ),
    "bank sources differ": (
        lambda v: _put(v, "distillation", "bank", "source_commit", "2" * 40),
        "share one source and original host",
    ),
    "bank hosts differ": (
        lambda v: _put(v, "preservation", "bank", "original_base_sha256", "0" * 64),
        "share one source and original host",
    ),
}


@pytest.mark.parametrize("case", sorted(VALIDATE_CASES))
def test_validate_objective_refuses_every_departure(case, tmp_path):
    s = setup(tmp_path)
    value = copy.deepcopy(s.contract["objective"])
    mutate, match = VALIDATE_CASES[case]
    mutate(value)
    with pytest.raises(ValueError, match=match):
        do.validate_objective(value)


@pytest.mark.parametrize("value", [po.CE, "other", None, {"schema": do.SCHEMA}])
def test_validate_objective_refuses_other_objectives(value):
    with pytest.raises(ValueError, match="Unknown objective"):
        do.validate_objective(value)


# -- the owner's mode ----------------------------------------------------------------


def test_owner_mode_requires_exactly_its_banks(tmp_path):
    s = setup(tmp_path)
    graph = copy.deepcopy(s.owner.graph)
    kwargs = dict(config=s.owner.config, run_contract=s.contract)
    with pytest.raises(ValueError, match="Owned distillation targets required"):
        NativeFullUpdateOwner(graph, preservation=s.P, **kwargs)
    with pytest.raises(ValueError, match="Owned preservation targets required"):
        NativeFullUpdateOwner(graph, distillation=s.D, **kwargs)
    with pytest.raises(ValueError, match="Owned distillation targets required"):
        NativeFullUpdateOwner(graph, preservation=s.P, distillation=s.P, **kwargs)
    other = copy.deepcopy(s.contract)
    other["objective"]["distillation"]["bank"]["registry_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Distillation bank identity mismatch"):
        NativeFullUpdateOwner(
            graph, preservation=s.P, distillation=s.D, config=s.owner.config, run_contract=other
        )
    other = copy.deepcopy(s.contract)
    other["objective"]["preservation"]["bank"]["registered_rows"] += 1
    with pytest.raises(ValueError, match="Preservation bank identity mismatch"):
        NativeFullUpdateOwner(
            graph, preservation=s.P, distillation=s.D, config=s.owner.config, run_contract=other
        )
    other = dict(s.contract, source_commit="2" * 40)
    with pytest.raises(ValueError, match="Teacher source/original host mismatch"):
        NativeFullUpdateOwner(
            graph, preservation=s.P, distillation=s.D, config=s.owner.config, run_contract=other
        )
    # Legacy CE and V23's P-on objective refuse a distillation bank.
    for mode, preservation in (("ce", None), ("preservation", s.P)):
        legacy = setup(tmp_path, mode=mode)
        with pytest.raises(ValueError, match="distillation targets"):
            NativeFullUpdateOwner(
                copy.deepcopy(legacy.owner.graph),
                config=legacy.owner.config,
                run_contract=legacy.contract,
                preservation=preservation,
                distillation=s.D,
            )


# -- windows -------------------------------------------------------------------------


def test_window_classifies_rows_and_denominators(tmp_path):
    owner = setup(tmp_path).owner
    owner.begin_window(declared(WINDOW))
    assert owner._ce_plan == (("a", 2), ("w", 3), ("b", 1))
    assert owner._preservation_plan == (("a", 2), ("b", 1))
    assert owner._distillation_plan == (("d/0", 2), ("d/1", 3), ("d/2", 4))
    assert owner.plan == tuple(declared(WINDOW))
    receipts = [owner.accumulate(k, tt.batch(ROWS[k], device())) for k in WINDOW]
    for r in receipts:
        assert (r["ce_denominator"], r["preservation_denominator"]) == (N, NP)
        assert r["distillation_denominator"] == ND


@pytest.mark.parametrize(
    "rows,match",
    [
        (declared(["a", "d/0"]) + [("missing", 2)], "Unknown registered row"),
        ([("a", 2), ("d/0", 3)], "Registered distillation denominator mismatch"),
        ([("a", 3), ("d/0", 2)], "Registered denominator mismatch"),
        (declared(["a", "d/0"]) + [("t/0", 2)], "teacher row is never a training row"),
        (declared(["a", "w", "b"]), "Positive distillation window needs D rows"),
        (declared(["d/0", "d/1"]), "Positive preservation window needs eligible targets"),
        (declared(["w", "d/0"]), "Positive preservation window needs eligible targets"),
        (declared(["a", "d/0", "a"]), "Duplicate window key"),
    ],
)
def test_window_refuses_unclassifiable_rows(rows, match, tmp_path):
    owner = setup(tmp_path).owner
    before = untouched(owner)
    with pytest.raises(ValueError, match=match):
        owner.begin_window(rows)
    assert owner.window is None and not owner.failed and untouched(owner) == before
    update(owner)  # the owner is still usable


def test_a_d_key_registered_as_a_ce_row_is_refused(tmp_path):
    s = setup(tmp_path, p_registry=CE_ROWS + [ROWS["d/0"]])
    with pytest.raises(ValueError, match="A distillation row is never a registered CE row"):
        s.owner.begin_window(declared(WINDOW))
    assert s.owner.window is None
    # A window without the doubly registered key is classifiable.
    update(s.owner, ["a", "d/1", "w", "b", "d/2"])


# -- arithmetic ----------------------------------------------------------------------


def _capture(owner):
    """Record each row's native gradient before spill and the window's merged gradient."""
    rows, merged = [], {}
    window = owner.window
    spill, take = window.spill, window.take

    def spilled():
        rows.append({n: p.grad.detach().cpu().clone() for n, p in owner.named})
        return spill()

    def taken(count):
        values, receipt = take(count)
        merged.update({n: v.detach().clone() for n, v in values.items()})
        return values, receipt

    window.spill, window.take = spilled, taken
    return rows, merged


def _reference_terms(graph, key, coefficient_p=1.0, coefficient_d=1.0):
    """An independent v3 objective term for one row: positions from its labels, targets
    read from the bodies directly, KL from torch's kl_div."""
    row = ROWS[key]
    value = graph(**tt.batch(row, device()))
    positions = [j - 1 for j, y in enumerate(row["labels"]) if y != -100]
    pred = value.logits[:, positions].float().log_softmax(-1)
    terms = dict(loss_sum=value.loss_sum)
    if key.startswith("d/"):
        target = REFERENCE_TARGETS["D"][key].to(pred.device)[None]
        kl = F.kl_div(pred, target, reduction="none", log_target=True).sum(-1).sum()
        terms.update(dkl=kl, loss=coefficient_d * kl / ND)
    else:
        loss = value.loss_sum / N
        if key in P_KEYS:
            target = REFERENCE_TARGETS["P"][key].to(pred.device)[None]
            kl = F.kl_div(pred, target, reduction="none", log_target=True).sum(-1).sum()
            terms.update(kl=kl)
            loss = loss + coefficient_p * kl / NP
        terms.update(loss=loss)
    return terms


REFERENCE_TARGETS = {}


def _load_reference_targets(s):
    p = load_file(s.root / "P.safetensors")
    d = load_file(s.root / "D.safetensors")
    REFERENCE_TARGETS["P"] = {k: p[str(i)] for i, k in enumerate(P_KEYS)}
    REFERENCE_TARGETS["D"] = {r["key"]: d[str(i)] for i, r in enumerate(D_ROWS)}


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_window_gradient_is_the_reference_objective_gradient(dtype, tmp_path):
    s = setup(tmp_path, dtype=dtype)
    _load_reference_targets(s)
    owner = s.owner
    graph = copy.deepcopy(owner.graph)
    whole = copy.deepcopy(owner.graph)
    masters = {
        n: torch.nn.Parameter(p.detach().cpu().float().clone())
        for n, p in graph.model.named_parameters()
    }
    optimizer = native_optimizer(masters.values(), owner.config)
    for step_index in range(2):
        start = rng_state()
        owner.begin_window(declared(WINDOW))
        _, merged = _capture(owner)
        actual = [owner.accumulate(k, tt.batch(ROWS[k], device())) for k in WINDOW]
        step = owner.step()
        restore_rng(start)
        window = CompleteCPUWindow(graph.model.named_parameters(), merge_device="cpu")
        objective = 0
        for key, receipt in zip(WINDOW, actual, strict=True):
            terms = _reference_terms(graph, key)
            assert receipt["scaled_loss"] == float(terms["loss"].detach())
            assert receipt["loss_sum"] == float(terms["loss_sum"].detach())
            if "dkl" in terms:
                assert receipt["distillation_kl_sum"] == float(terms["dkl"].detach())
            if "kl" in terms:
                assert receipt["kl_sum"] == float(terms["kl"].detach())
            terms["loss"].backward()
            grads = [p.grad for p in graph.model.parameters()]
            expected_l2 = torch.linalg.vector_norm(
                torch.stack([torch.linalg.vector_norm(g, dtype=torch.float32) for g in grads])
            )
            assert receipt["native_grad_l2"] == float(expected_l2)
            float64 = sum(float(g.double().square().sum()) for g in grads) ** 0.5
            assert receipt["native_grad_l2"] == pytest.approx(float64, rel=1e-3)
            window.spill()
            if step_index == 0:
                objective = objective + _reference_terms(whole, key)["loss"]
        grads, _ = window.take(len(WINDOW))
        assert merged.keys() == grads.keys()
        assert all(torch.equal(merged[n], grads[n]) for n in grads)
        if step_index == 0 and dtype == torch.float32:
            # J_w as one objective, one backward: the same gradient up to summation order.
            objective.backward()
            for n, p in whole.model.named_parameters():
                torch.testing.assert_close(p.grad.cpu(), merged[n], rtol=1e-4, atol=1e-7)
        for n, p in masters.items():
            p.grad = grads[n].float()
        norm = torch.nn.utils.clip_grad_norm_(list(masters.values()), owner.config.max_grad_norm)
        clip = torch.clamp(owner.config.max_grad_norm / (norm + 1e-6), max=1.0)
        optimizer.step()
        optimizer.zero_grad(set_to_none=True)
        with torch.no_grad():
            for n, p in graph.model.named_parameters():
                p.copy_(masters[n].to(device=p.device, dtype=p.dtype))
        assert step["preclip_native_l2"] == float(norm)
        assert step["clip_coefficient"] == float(clip)
        assert step["clip_coefficient"] == pytest.approx(min(1.0, 0.1 / (float(norm) + 1e-6)))
        assert tree_hash(owner.masters) == tree_hash(masters)
        assert tree_hash(owner.optimizer.state_dict()) == tree_hash(optimizer.state_dict())
        assert tree_hash(owner.model.state_dict()) == tree_hash(graph.model.state_dict())


def test_a_d_row_adds_only_its_scaled_kl(tmp_path):
    s = setup(tmp_path, lambda_d=0.75)
    _load_reference_targets(s)
    owner = s.owner
    graph = copy.deepcopy(owner.graph)
    owner.begin_window(declared(WINDOW))
    per_row, _ = _capture(owner)
    receipts = [owner.accumulate(k, tt.batch(ROWS[k], device())) for k in WINDOW]
    for key, receipt, actual in zip(WINDOW, receipts, per_row, strict=True):
        if not key.startswith("d/"):
            continue
        assert receipt["role"] == "distillation" and receipt["scaled_ce"] is None
        assert receipt["kl_sum"] is None and receipt["scaled_kl"] is None
        assert receipt["scaled_loss"] == receipt["scaled_distillation_kl"]
        assert receipt["loss_sum"] > 0  # the gold NLL is computed and recorded
        terms = _reference_terms(graph, key, coefficient_d=0.75)
        alone = terms["loss"]
        alone.backward(retain_graph=True)
        expected = {n: p.grad.detach().cpu().clone() for n, p in graph.model.named_parameters()}
        graph.zero_grad(set_to_none=True)
        assert all(torch.equal(actual[n], expected[n]) for n in expected)
        # Adding the gold NLL would have changed it: D rows contribute no CE gradient.
        (alone + terms["loss_sum"] / N).backward()
        with_ce = {n: p.grad.detach().cpu() for n, p in graph.model.named_parameters()}
        graph.zero_grad(set_to_none=True)
        assert any(not torch.equal(actual[n], with_ce[n]) for n in expected)
    owner.step()


def test_zero_distillation_coefficient_equals_the_window_without_d_rows(tmp_path):
    v3 = setup(tmp_path, lambda_d=0)
    v2 = setup(tmp_path, mode="preservation")
    assert tree_hash(v3.owner.masters) == tree_hash(v2.owner.masters)
    for _ in range(2):
        start = rng_state()
        v3.owner.begin_window(declared(WINDOW))
        per_row, _ = _capture(v3.owner)
        rows3 = [v3.owner.accumulate(k, tt.batch(ROWS[k], device())) for k in WINDOW]
        step3 = v3.owner.step()
        restore_rng(start)
        rows2, step2 = update(v2.owner, ["a", "w", "b"])
        for key, gradient in zip(WINDOW, per_row, strict=True):
            if key.startswith("d/"):
                assert all(int(g.count_nonzero()) == 0 for g in gradient.values())
        assert [r["scaled_loss"] for r in rows3 if r["role"] == "ce"] == [
            r["scaled_loss"] for r in rows2
        ]
        assert step3["preclip_native_l2"] == step2["preclip_native_l2"]
        for name, master in v3.owner.masters.items():
            assert torch.equal(master, v2.owner.masters[name])
        for left, right in zip(v3.owner.model.parameters(), v2.owner.model.parameters()):
            assert torch.equal(left, right)
        left, right = v3.owner.optimizer.state_dict(), v2.owner.optimizer.state_dict()
        for index, state in left["state"].items():
            for field, value in state.items():
                other = right["state"][index][field]
                assert torch.equal(value, other) if torch.is_tensor(value) else value == other
    assert v3.owner.tokens_seen == v2.owner.tokens_seen == 2 * N
    assert v3.owner.preservation_tokens_seen == v2.owner.preservation_tokens_seen == 2 * NP
    assert v3.owner.distillation_tokens_seen == 2 * ND


# -- cursors, histories, receipts ---------------------------------------------------


def test_cursors_histories_and_receipts(tmp_path):
    owner = setup(tmp_path).owner
    for index in range(2):
        receipts, step = update(owner)
        assert step["completed_steps"] == index + 1
        assert step["tokens_seen"] == (index + 1) * N
        assert step["preservation_tokens_seen"] == (index + 1) * NP
        assert step["distillation_tokens_seen"] == (index + 1) * ND
        assert 0 < step["clip_coefficient"] <= 1
        assert set(step) == {
            "completed_steps",
            "tokens_seen",
            "preclip_native_l2",
            "changes",
            "transfer",
            "preservation_tokens_seen",
            "distillation_tokens_seen",
            "clip_coefficient",
        }
        assert [r["key"] for r in receipts] == WINDOW
        for r in receipts:
            assert set(r) == {
                "key",
                "role",
                "tokens",
                "loss_sum",
                "scaled_ce",
                "kl_sum",
                "scaled_kl",
                "distillation_kl_sum",
                "scaled_distillation_kl",
                "ce_denominator",
                "preservation_denominator",
                "distillation_denominator",
                "scaled_loss",
                "native_grad_l2",
                "transfer",
            }
            assert r["tokens"] == ROWS[r["key"]]["supervised_tokens"]
            assert type(r["native_grad_l2"]) is float and r["native_grad_l2"] > 0
            assert r["transfer"]["current_gradient_count"] == len(owner.masters)
            if r["key"].startswith("d/"):
                assert r["role"] == "distillation" and r["scaled_ce"] is None
                assert r["distillation_kl_sum"] > 0
                assert r["scaled_distillation_kl"] == pytest.approx(r["distillation_kl_sum"] / ND)
            else:
                assert r["role"] == "ce" and r["distillation_kl_sum"] is None
                assert r["scaled_distillation_kl"] is None
                assert r["scaled_ce"] == pytest.approx(r["loss_sum"] / N)
                if r["key"] in P_KEYS:
                    assert r["scaled_kl"] == pytest.approx(r["kl_sum"] / NP)
                    assert r["scaled_loss"] == pytest.approx(r["scaled_ce"] + r["scaled_kl"])
                else:
                    assert r["kl_sum"] is None and r["scaled_kl"] is None
                    assert r["scaled_loss"] == r["scaled_ce"]
    assert owner.history == [declared(WINDOW)] * 2
    assert owner.preservation_history == [[("a", 2), ("b", 1)]] * 2
    assert owner.distillation_history == [[("d/0", 2), ("d/1", 3), ("d/2", 4)]] * 2
    payload = owner.payload()
    assert payload["format"] == DISTILLATION_FORMAT == "ltws-native-owner-distillation-v3"
    assert payload["tokens_seen"] == 2 * N and payload["distillation_tokens_seen"] == 2 * ND
    assert payload["preservation_tokens_seen"] == 2 * NP
    assert payload["distillation_history"] == owner.distillation_history
    assert payload["history"] == owner.history


@pytest.mark.parametrize(
    "change",
    ["distillation_tokens", "distillation_history", "ownership", "contract", "plan", "registry"],
)
def test_live_drift_is_refused(change, tmp_path):
    s = setup(tmp_path)
    owner = s.owner
    update(owner)
    if change == "distillation_tokens":
        owner.distillation_tokens_seen += 1
    elif change == "distillation_history":
        owner.distillation_history[0].reverse()
    elif change == "ownership":
        owner.distillation = setup(tmp_path).D  # equal content, another object
    elif change == "contract":
        owner.run_contract["objective"]["distillation"]["coefficient"] = 0.5
    elif change == "registry":
        owner.distillation._contexts["d/0"]["tokens"] += 1
    if change == "plan":
        owner.begin_window(declared(WINDOW))
        owner.accumulate("a", tt.batch(ROWS["a"], device()))
        owner._distillation_plan = owner._distillation_plan[:-1]
        with pytest.raises(ValueError, match="Distillation window plan/denominators changed"):
            owner.accumulate("d/0", tt.batch(ROWS["d/0"], device()))
        return
    with pytest.raises(ValueError):
        update(owner)


@pytest.mark.parametrize("damage", ["ids", "memory", "teacher", "ce_as_d"])
def test_forwarded_batch_is_checked_against_its_bank(damage, tmp_path):
    owner = setup(tmp_path).owner
    owner.begin_window(declared(["d/0", "a"]))
    data = tt.batch(ROWS["d/0"], device())
    if damage == "ids":
        data["input_ids"][0, 1] += 1
    elif damage == "memory":
        data.pop("memory_ids")
        data.pop("memory_mask")
    elif damage == "teacher":
        data = tt.batch(TEACHERS[0], device())
    else:
        data = tt.batch(ROWS["a"], device())
    before = untouched(owner)
    with pytest.raises(ValueError, match="registered"):
        owner.accumulate("d/0", data)
    assert owner.failed and untouched(owner) == before


def _inject_memory(batch):
    memory = ROWS["d/0"]["memory_ids"]
    batch["memory_ids"] = torch.tensor([memory], device=device())
    batch["memory_mask"] = torch.ones(1, len(memory), dtype=torch.long, device=device())


def _drop_memory(batch):
    batch.pop("memory_ids")
    batch.pop("memory_mask")


NON_D_DAMAGE = {
    "P row with a D passage as memory": ("a", _inject_memory),
    "P row query id": ("a", lambda b: b["input_ids"][0].__setitem__(1, 15)),
    "P row unsupervised id": ("a", lambda b: b["input_ids"][0].__setitem__(3, 15)),
    "second P row with memory": ("b", _inject_memory),
    "world row without memory": ("w", _drop_memory),
    "world row other memory": ("w", lambda b: b["memory_ids"].add_(1)),
    "D batch under a CE key": ("a", lambda b: b.update(tt.batch(ROWS["d/0"], device()))),
}


@pytest.mark.parametrize("damage", sorted(NON_D_DAMAGE))
def test_ce_and_p_batches_are_checked_against_the_p_registry(damage, tmp_path):
    """v3 CE and P rows are admitted by the P registry, as in V23, before any forward."""
    owner = setup(tmp_path).owner
    keys = ["d/0", "a", "b", "w"]
    key, mutate = NON_D_DAMAGE[damage]
    owner.begin_window(declared(keys))
    for earlier in keys[: keys.index(key)]:
        owner.accumulate(earlier, tt.batch(ROWS[earlier], device()))
    data = tt.batch(ROWS[key], device())
    mutate(data)
    before = untouched(owner)
    with pytest.raises(ValueError, match="registered"):
        owner.accumulate(key, data)
    assert owner.failed and untouched(owner) == before


# -- checkpoints ---------------------------------------------------------------------


@pytest.mark.parametrize("cut", CUTS)
def test_save_and_restore_redo_the_next_step_at_every_cut(cut, tmp_path):
    s = setup(tmp_path, layers=17, cut=cut)
    update(s.owner)
    receipt = s.owner.save(tmp_path / "step1.pt")
    expected = update(s.owner)
    state = tree_hash(s.owner.payload())
    saved = torch.load(tmp_path / "step1.pt", weights_only=True)
    assert receipt["state_sha256"] == tree_hash(saved)
    fresh = setup(tmp_path, layers=17, cut=cut)
    restored = restore(fresh, saved, expected_state_sha256=receipt["state_sha256"])
    assert restored.distillation_history == [[("d/0", 2), ("d/1", 3), ("d/2", 4)]]
    assert update(restored) == expected
    assert tree_hash(restored.payload()) == state


@pytest.mark.parametrize("cut", CUTS)
def test_restore_reclassifies_every_distinct_history_window(cut, tmp_path):
    """Phase B restores 32 distinct windows: each one is reclassified on its own."""
    s = setup(tmp_path, layers=17, cut=cut)
    update(s.owner, WINDOW)
    update(s.owner, OTHER)
    receipt = s.owner.save(tmp_path / "step2.pt")
    expected = update(s.owner, REDO)
    state = tree_hash(s.owner.payload())
    saved = torch.load(tmp_path / "step2.pt", weights_only=True)
    fresh = setup(tmp_path, layers=17, cut=cut)
    restored = restore(fresh, saved, expected_state_sha256=receipt["state_sha256"])
    assert restored.history == [declared(WINDOW), declared(OTHER)]
    assert restored.preservation_history == [[("a", 2), ("b", 1)], [("b", 1), ("a", 2)]]
    assert restored.distillation_history == [
        [("d/0", 2), ("d/1", 3), ("d/2", 4)],
        [("d/2", 4), ("d/1", 3)],
    ]
    assert (
        restored.tokens_seen,
        restored.preservation_tokens_seen,
        restored.distillation_tokens_seen,
    ) == (2 * N, 2 * NP, ND + 7)
    assert update(restored, REDO) == expected
    assert tree_hash(restored.payload()) == state


def test_fresh_process_replay_at_every_cut(tmp_path):
    command = """
import json, sys
from pathlib import Path
root, path, mode = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
sys.path[:0] = [str(root / 'src'), str(root / 'tests')]
import torch
from test_distillation_owner import CUTS, OTHER, REDO, WINDOW, restore, setup, update
from latent_workspace.optimizer_state import tree_hash
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)
results = {}
for cut in CUTS:
    s = setup(path, layers=17, cut=cut)
    owner = s.owner
    checkpoint = path / f'step2-cut{cut}.pt'
    if mode == 'primary':
        update(owner, WINDOW)
        update(owner, OTHER)
        receipt = owner.save(checkpoint)
        (path / f'receipt-cut{cut}.json').write_text(json.dumps(receipt))
    else:
        saved = torch.load(checkpoint, weights_only=True)
        receipt = json.loads((path / f'receipt-cut{cut}.json').read_text())
        owner = restore(s, saved, expected_state_sha256=receipt['state_sha256'])
    result = update(owner, REDO)
    results[cut] = dict(result=result, state_sha256=tree_hash(owner.payload()))
(path / (mode + '.json')).write_text(json.dumps(results))
"""
    root = Path(__file__).resolve().parents[1]
    for mode in ("primary", "replay"):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-X",
                f"pycache_prefix={tmp_path / (mode + '-cache')}",
                "-c",
                command,
                str(root),
                str(tmp_path),
                mode,
            ],
            env=dict(os.environ),
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert result.returncode == 0, result.stderr
    primary = (tmp_path / "primary.json").read_bytes()
    assert primary == (tmp_path / "replay.json").read_bytes()
    assert sorted(json.loads(primary), key=int) == [str(c) for c in CUTS]


def test_older_payloads_restore_and_cross_mode_restore_is_refused(tmp_path):
    payloads = {}
    for mode in ("ce", "preservation", "distillation"):
        s = setup(tmp_path, mode=mode)
        update(s.owner, WINDOW if mode == "distillation" else ["a", "w", "b"])
        payloads[mode] = s.owner.payload()
    assert [payloads[m]["format"] for m in payloads] == [
        "ltws-native-owner-v1",
        "ltws-native-owner-preservation-v2",
        "ltws-native-owner-distillation-v3",
    ]
    assert "distillation_history" not in payloads["preservation"]
    for mode, payload in payloads.items():
        fresh = setup(tmp_path, mode=mode)
        restore(fresh, payload)  # each mode restores its own payload
        for other, foreign in payloads.items():
            if other == mode:
                continue
            fresh = setup(tmp_path, mode=mode)
            before = untouched(fresh.owner)
            with pytest.raises(ValueError):
                restore(fresh, foreign)
            # The foreign payload's own contract does not help either.
            with pytest.raises(ValueError):
                restore(fresh, foreign, expected_run_contract=foreign["run_contract"])
            assert untouched(fresh.owner) == before
    # A v2-shaped v3 payload and a v3 payload in v2 clothing are both refused.
    relabelled = copy.deepcopy(payloads["distillation"])
    relabelled["format"] = "ltws-native-owner-preservation-v2"
    fresh = setup(tmp_path)
    with pytest.raises(ValueError, match="Checkpoint schema"):
        restore(fresh, relabelled)
    for field in ("distillation_tokens_seen", "distillation_history"):
        relabelled.pop(field)
    with pytest.raises(ValueError, match="Checkpoint schema"):
        restore(fresh, relabelled)
    # A legacy or v2 restore never takes a distillation bank.
    for mode in ("ce", "preservation"):
        fresh = setup(tmp_path, mode=mode)
        with pytest.raises(ValueError, match="distillation targets"):
            restore(fresh, payloads[mode], distillation=setup(tmp_path).D)
    fresh = setup(tmp_path)
    with pytest.raises(ValueError, match="Owned distillation targets required"):
        restore(fresh, payloads["distillation"], distillation=None)


def _corrupt_file(path):
    with path.open("r+b") as stream:
        stream.seek(-4, 2)
        stream.write(b"xxxx")


def _swap(rows, i, j):
    rows[i], rows[j] = rows[j], rows[i]


# Every case restores WINDOW then OTHER; index 1 damages only the later window.
RESTORE_DAMAGE = {
    "distillation tokens": (
        lambda p, f: p.update(distillation_tokens_seen=p["distillation_tokens_seen"] + 1),
        "Distillation token cursor mismatch",
    ),
    "distillation history order": (
        lambda p, f: p["distillation_history"][0].reverse(),
        "Distillation history/denominator mismatch",
    ),
    "distillation history row": (
        lambda p, f: p["distillation_history"][0].pop(),
        "Distillation history/denominator mismatch",
    ),
    "distillation history window": (
        lambda p, f: p["distillation_history"].pop(),
        "Distillation history/denominator mismatch",
    ),
    "D tokens counted as CE": (
        lambda p, f: p.update(tokens_seen=sum(n for rows in p["history"] for _, n in rows)),
        "Token cursor mismatch",
    ),
    "D row count in history": (
        lambda p, f: p["history"][0].__setitem__(1, ("d/0", 3)),
        "Registered distillation denominator mismatch",
    ),
    "unknown row in history": (
        lambda p, f: p["history"][0].__setitem__(2, ("x", 3)),
        "Unknown registered row",
    ),
    "preservation history": (
        lambda p, f: p["preservation_history"][0].reverse(),
        "Preservation history/denominator mismatch",
    ),
    "distillation coefficient": (
        lambda p, f: p["run_contract"]["objective"]["distillation"].update(coefficient=0.5),
        "Resume provenance/config mismatch",
    ),
    "D bank file": (lambda p, f: _corrupt_file(f.root / "D.safetensors"), "Target file changed"),
    "P bank file": (lambda p, f: _corrupt_file(f.root / "P.safetensors"), "Target file changed"),
    "D bank registry": (
        lambda p, f: f.D._rows.pop("d/1"),
        "Owned distillation registry changed",
    ),
    "D bank tensor index": (
        lambda p, f: f.D._tensor_hashes.update({"d/0": "0" * 64}),
        "Owned distillation registry changed",
    ),
    "P bank registry": (
        lambda p, f: f.P._contexts["a"].update(tokens=3),
        "Owned target registry changed",
    ),
    "later distillation history order": (
        lambda p, f: p["distillation_history"][1].reverse(),
        "Distillation history/denominator mismatch",
    ),
    "later preservation history order": (
        lambda p, f: p["preservation_history"][1].reverse(),
        "Preservation history/denominator mismatch",
    ),
    "later window P rows reordered": (
        lambda p, f: _swap(p["history"][1], 0, 3),  # same token sums
        "Preservation history/denominator mismatch",
    ),
    "later window D rows reordered": (
        lambda p, f: _swap(p["history"][1], 1, 4),  # same token sums
        "Distillation history/denominator mismatch",
    ),
    "later D row count in history": (
        lambda p, f: p["history"][1].__setitem__(1, ("d/2", 3)),
        "Registered distillation denominator mismatch",
    ),
    "history windows swapped": (
        lambda p, f: p["history"].reverse(),
        "Preservation history/denominator mismatch",
    ),
    "preservation history windows swapped": (
        lambda p, f: p["preservation_history"].reverse(),
        "Preservation history/denominator mismatch",
    ),
    "distillation history windows swapped": (
        lambda p, f: p["distillation_history"].reverse(),
        "Distillation history/denominator mismatch",
    ),
}


@pytest.mark.parametrize("damage", sorted(RESTORE_DAMAGE))
def test_corrupt_banks_or_histories_are_refused_before_publication(damage, tmp_path):
    s = setup(tmp_path)
    update(s.owner, WINDOW)
    update(s.owner, OTHER)
    payload = s.owner.payload()
    restore(setup(tmp_path), copy.deepcopy(payload))  # undamaged, it restores
    fresh = setup(tmp_path)
    mutate, match = RESTORE_DAMAGE[damage]
    mutate(payload, fresh)
    before = untouched(fresh.owner)
    # Rehash deliberately: exercise the guards, not only the receipt.
    with pytest.raises(ValueError, match=match):
        restore(fresh, payload)
    assert untouched(fresh.owner) == before
