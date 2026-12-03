"""V23's teacher role promoted into the engine: parity with the script, tiny hosts only.

The parity tests call the script's own ``teacher`` (scripts/run_v23_preservation_ft.py)
and patch only what binds it to the real 7B role: ``previous.prepare``, which loads the
pinned original Mistral on CUDA, returns a tiny host instead, and ``common.batch``'s
hard-coded ``"cuda"`` becomes the test device. The loops, RNG bracket, save, forecast,
receipt and sentinels are the script's code, compared bit for bit with the engine's.
No quality claim: synthetic rows and random weights.
"""

import copy
import inspect
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch
from safetensors.torch import load_file

from latent_workspace import teacher_targets as tt
from latent_workspace.execution import digest, plan_hash, read
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.optimizer_state import rng_state, tree_hash
from latent_workspace.preservation_objective import PreservationTargets

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_native_7b_canary as common  # noqa: E402
import run_v23_preservation_ft as run  # noqa: E402

REAL_BATCH = common.batch
V23_SEAL = "provenance/engineering/v23_preservation_ft01_20261022/furnace/SOURCE_SEAL.json"
BANK = ["code/0", "instruction/0", "prose/0"]
PEAKED_HEAD = 400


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


def host(vocab=43, *, dtype=torch.float32, dropout=0.0):
    """A tiny Mistral as the V22/V23 runner prepares the original for the teacher role:
    every parameter trainable, training mode, non-reentrant checkpointing, no cache.

    At the real 32,768-token vocabulary a random tiny host is nearly uniform, and CPU
    FP32 ``log_softmax`` of a spread distribution misses the bank's 2e-6 normalisation
    tolerance (CUDA does not). The head is scaled so the teacher is peaked like a real
    LM: over 560 random positions the worst deviation is then 2.4e-7.
    """
    from transformers import MistralConfig, MistralForCausalLM

    policy = os.environ.get("LTWS_CPU_MKLDNN_ENABLED")
    if policy is not None:
        torch.backends.mkldnn.enabled = policy == "1"
    torch.manual_seed(23)
    config = MistralConfig(
        vocab_size=vocab,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=3,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=64,
        attention_dropout=dropout,
        pad_token_id=0,
        sliding_window=None,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    model = MistralForCausalLM(config).to(device=device(), dtype=dtype)
    if vocab > 1024:
        with torch.no_grad():
            model.lm_head.weight.mul_(PEAKED_HEAD)
    model.requires_grad_(True).train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    return NativeMemoryCausalLM(model, cut=1)


def v23_rows(vocab=43):
    """V23's registry in miniature: the three ordinary roles, plus a world control whose
    memory keeps it out of the bank but inside ``input_sha256``. Uses the top token."""
    top = vocab - 1
    rows = [
        dict(
            key="code/0",
            role="code",
            memory_ids=[],
            input_ids=[1, 5, 6, 7, top, 2],
            labels=[-100, -100, -100, 7, top, 2],
        ),
        dict(
            key="instruction/0",
            role="instruction",
            memory_ids=[],
            input_ids=[1, 9, 10, 11, 2],
            labels=[-100, -100, 10, 11, 2],
        ),
        dict(
            key="prose/0",
            role="prose",
            memory_ids=[],
            input_ids=[1, 12, 13, 14, 15, 16, 17],
            labels=[-100, 12, 13, 14, 15, 16, 17],
        ),
        dict(
            key="world/0",
            role="world",
            memory_ids=[3, 4, top],
            input_ids=[1, 18, 19, 2],
            labels=[-100, -100, 19, 2],
        ),
    ]
    for row in rows:
        row.update(
            split="train",
            language="en",
            supervised_tokens=sum(y != -100 for y in row["labels"]),
        )
    schedule = dict(
        canary=[["prose/0", "world/0"]],
        training=[["code/0", "world/0"], ["instruction/0", "prose/0"]],
    )
    return rows, schedule


def v23_plan(vocab, rows):
    """The frozen V23 plan with its census replaced by the miniature's."""
    plan = read(ROOT / run.PLAN)
    positions = sum(r["supervised_tokens"] for r in rows if r["key"] in BANK)
    plan.update(
        registered_rows=len(rows),
        teacher_rows=len(BANK),
        teacher_positions=positions,
        canary_preservation_tokens=6,
        training_preservation_tokens=positions,
        vocabulary=vocab,
        teacher_tensor_bytes=tt.target_bytes(positions, vocab),
        target_file_max_bytes=tt.target_bytes(positions, vocab) + 4096,
    )
    return plan


def run_script(monkeypatch, out, graph, rows, schedule, plan, seal):
    """The script's own ``teacher`` over ``graph``; returns its outcome, guard calls and the
    devices it asked for."""
    contract = dict(original_base_sha256=tree_hash(graph.model.state_dict()))
    calls, devices = [], []

    def prepare(core, args, setup, seal_, *, stream, forecast):
        assert setup["objective"] == "query_only_token_weighted_causal_nll"
        assert stream == "training" and seal_ is seal
        return graph, rows, schedule, None, contract, calls.append

    def batch(row, requested):
        devices.append(requested)
        return REAL_BATCH(row, device())

    monkeypatch.setattr(run.previous, "prepare", prepare)
    monkeypatch.setattr(run.common, "batch", batch)
    out.mkdir()
    outcome = run.teacher(None, SimpleNamespace(output=out), plan, seal)
    return outcome, calls, set(devices)


def build(graph, rows, keys, path, vocab=43, **overrides):
    positions = sum(r["supervised_tokens"] for r in rows if type(r) is dict and r["key"] in keys)
    kwargs = dict(
        path=path,
        vocabulary=vocab,
        device=device(),
        native_sha256=tree_hash(graph.model.state_dict()),
        source_commit="c" * 40,
        teacher_policy="tiny original-host teacher fixture",
        expected_tensor_bytes=tt.target_bytes(positions, vocab),
        max_file_bytes=tt.target_bytes(positions, vocab) + 4096,
    )
    kwargs.update(overrides)
    return tt.build(graph, rows, keys, **kwargs)


# -- origin ---------------------------------------------------------------------


def test_origin_files_are_v23s_sealed_sources():
    seal = read(ROOT / V23_SEAL)
    assert seal["source_commit"] == tt.ORIGIN_COMMIT
    for name, sha in tt.ORIGIN.items():
        assert digest(ROOT / name) == sha == seal["source_hashes"][name]


def test_batch_is_the_canary_batch_verbatim():
    assert inspect.getsource(tt.batch) == inspect.getsource(common.batch)
    for memory in ([], [3, 4, 5]):
        row = dict(input_ids=[1, 7, 8], labels=[-100, 7, 8], memory_ids=memory)
        new, old = tt.batch(row, device()), REAL_BATCH(row, device())
        assert new.keys() == old.keys()
        assert ("memory_ids" in new) == bool(memory)
        assert all(torch.equal(new[k], old[k]) and new[k].dtype == old[k].dtype for k in new)


def test_target_bytes_match_v23_and_the_real_vocabulary():
    plan = read(ROOT / run.PLAN)
    assert tt.target_bytes(1, 32768) == 131072
    assert tt.target_bytes(plan["teacher_positions"], plan["vocabulary"]) == 2454585344
    assert tt.target_bytes(plan["teacher_positions"], 32768) == plan["teacher_tensor_bytes"]
    for bad in ((-1, 43), (1, 1), (1.0, 43)):
        with pytest.raises(ValueError):
            tt.target_bytes(*bad)


# -- parity with the script -----------------------------------------------------


@pytest.mark.parametrize("dropout", [0.0, 0.5])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
@pytest.mark.parametrize("vocab", [43, 32768])
def test_engine_teacher_role_is_the_v23_teacher_role(vocab, dtype, dropout, tmp_path, monkeypatch):
    rows, schedule = v23_rows(vocab)
    plan = v23_plan(vocab, rows)
    seal = dict(source_commit="c" * 40)
    script_graph = host(vocab, dtype=dtype, dropout=dropout)
    engine_graph = host(vocab, dtype=dtype, dropout=dropout)
    native = tree_hash(engine_graph.model.state_dict())
    assert tree_hash(script_graph.model.state_dict()) == native
    torch.manual_seed(91)
    start = tree_hash(rng_state())
    outcome, script_calls, devices = run_script(
        monkeypatch, tmp_path / "script", script_graph, rows, schedule, plan, seal
    )
    assert devices == {"cuda"} and tree_hash(rng_state()) == start
    registered, eligible = run.registry(rows, schedule, plan)
    assert eligible == BANK and len(registered) == 4
    engine_calls = []
    (tmp_path / "engine").mkdir()
    engine_body = tmp_path / "engine" / "PRIVATE_TEACHER_TARGETS.safetensors"
    receipt, sentinels = tt.build(
        engine_graph,
        registered,
        eligible,
        path=engine_body,
        vocabulary=vocab,
        device=device(),
        native_sha256=native,
        source_commit=seal["source_commit"],
        teacher_policy=plan["teacher_policy"],
        expected_tensor_bytes=plan["teacher_tensor_bytes"],
        max_file_bytes=plan["target_file_max_bytes"],
        guard=engine_calls.append,
    )
    assert tree_hash(rng_state()) == start
    script_body = tmp_path / "script" / "PRIVATE_TEACHER_TARGETS.safetensors"
    assert digest(script_body) == digest(engine_body) == receipt["sha256"]
    old, new = load_file(script_body), load_file(engine_body)
    assert old.keys() == new.keys() == {"0", "1", "2"}
    assert all(torch.equal(old[k], new[k]) and new[k].dtype == torch.float32 for k in new)
    assert read(tmp_path / "script" / "TEACHER_TARGETS.json") == json.loads(json.dumps(receipt))
    assert read(tmp_path / "script" / "SAME_WEIGHT_SENTINELS.json") == json.loads(
        json.dumps(sentinels)
    )
    assert engine_calls == [f"teacher:{i}" for i in range(3)] + [
        f"same_weight:{i}" for i in range(3)
    ]
    assert script_calls == [*engine_calls, "teacher_complete"]
    assert outcome["teacher_rows"] == 3
    assert outcome["target_tensor_bytes"] == receipt["tensor_bytes"]
    for graph in (script_graph, engine_graph):
        assert all(m.training for m in graph.modules())
        assert tree_hash(graph.model.state_dict()) == native
    assert [r["key"] for r in receipt["rows"]] == BANK
    assert receipt["input_sha256"] == plan_hash(registered)
    bitwise = [s["bitwise_log_probabilities"] for s in sentinels]
    # Without dropout eval and training forwards agree bit for bit (V23: 89/89); with
    # dropout they need not, and the restored RNG made both runs draw the same masks.
    assert all(bitwise) if dropout == 0 else not all(bitwise)
    bank = PreservationTargets.load(
        engine_body, receipt, registered, eligible, expected_receipt_plan_sha256=plan_hash(receipt)
    )
    assert bank.manifest()["eligible_targets"] == 12


# -- semantics ------------------------------------------------------------------


@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_targets_are_the_native_host_log_probabilities(dtype):
    rows, _ = v23_rows()
    graph = host(dtype=dtype)
    reference = copy.deepcopy(graph.model).eval()
    keys = ["prose/0", "code/0"]
    tensors, index = tt.extract(graph, rows, keys, vocabulary=43, device=device())
    assert not any(m.training for m in graph.modules())
    assert list(tensors) == ["0", "1"]
    for i, key in enumerate(keys):
        row = next(r for r in rows if r["key"] == key)
        data = REAL_BATCH(row, device())
        with torch.no_grad():
            logits = reference(
                data["input_ids"], attention_mask=data["attention_mask"], use_cache=False
            ).logits
        active = data["labels"][:, 1:] != -100
        expected = logits[:, :-1][active].float().log_softmax(-1).cpu()
        assert torch.equal(tensors[str(i)], expected)
        assert tensors[str(i)].dtype == torch.float32 and tensors[str(i)].is_contiguous()
        assert index[i] == dict(
            index=str(i),
            key=key,
            row_sha256=plan_hash(row),
            supervised_tokens=row["supervised_tokens"],
            shape=[row["supervised_tokens"], 43],
        )


def test_sentinels_measure_dropout_and_the_rng_is_restored(tmp_path):
    rows, _ = v23_rows()
    graph = host(dropout=0.5)
    torch.manual_seed(5)
    start = tree_hash(rng_state())
    _, sentinels = build(graph, rows, BANK, tmp_path / "t.safetensors")
    assert tree_hash(rng_state()) == start
    assert [s["key"] for s in sentinels] == BANK
    assert [s["targets"] for s in sentinels] == [3, 3, 6]
    assert any(s["max_abs_log_probability_difference"] > 0 for s in sentinels)
    assert all(s["mean_kl"] >= -1e-6 for s in sentinels)


# A registered row outside the bank (world/0) that the bank's registry rule rejects at
# load (``preservation_objective._context``), as V23's runner did before any forward.
UNSELECTED = {
    "dev split": (lambda rows: rows[3].update(split="dev"), "English train-only registry"),
    "language": (lambda rows: rows[3].update(language="ja"), "English train-only registry"),
    "query padding": (lambda rows: rows[3].update(attention_mask=[1, 1, 1, 0]), "No query padding"),
    "memory padding": (lambda rows: rows[3].update(memory_mask=[1, 1, 0]), "No memory padding"),
    "count": (lambda rows: rows[3].update(supervised_tokens=1), "Registered target count"),
    "memory token": (lambda rows: rows[3]["memory_ids"].append(43), "Native token IDs"),
    "labels": (lambda rows: rows[3].update(labels=[-100, -100, 5, 2]), "Complete causal labels"),
}


def _unselected(case):
    mutate, match = UNSELECTED[case]
    return pytest.param(lambda rows, keys: mutate(rows), match, id=f"unselected {case}")


@pytest.mark.parametrize(
    "mutate,match",
    [
        (lambda rows, keys: keys.append("world/0"), "No-memory targets"),
        (lambda rows, keys: keys.append("code/0"), "Teacher row coverage"),
        (lambda rows, keys: keys.append("missing"), "Teacher row coverage"),
        (lambda rows, keys: rows[0].update(split="dev"), "English train-only"),
        (lambda rows, keys: rows[0].update(supervised_tokens=1), "Supervised target count"),
        (lambda rows, keys: rows[0].update(labels=[-100] * 6), "Supervised target count"),
        (lambda rows, keys: rows[1].update(input_ids=[1, 9, 10, 11, 43]), "outside vocabulary"),
        (lambda rows, keys: rows.append(dict(rows[1])), "Unique registered rows"),
        *(_unselected(case) for case in sorted(UNSELECTED)),
        pytest.param(
            lambda rows, keys: rows[3].pop("split"),
            "Complete registered rows",
            id="unselected missing field",
        ),
        pytest.param(
            lambda rows, keys: rows.append(["world/1"]), "Complete registered rows", id="not a row"
        ),
        pytest.param(
            lambda rows, keys: rows[3].update(score=float("nan")),
            "Canonical JSON row registry",
            id="unselected NaN metadata",
        ),
        pytest.param(
            lambda rows, keys: rows[3].update(tags={"world"}),
            "Canonical JSON row registry",
            id="unselected set metadata",
        ),
    ],
)
def test_build_admits_rows_before_any_forward(mutate, match, tmp_path):
    rows, _ = v23_rows()
    keys = list(BANK)
    mutate(rows, keys)
    graph = host()
    calls = []
    with pytest.raises(ValueError, match=match):
        build(graph, rows, keys, tmp_path / "t.safetensors", guard=calls.append)
    assert calls == [] and not (tmp_path / "t.safetensors").exists()


@pytest.mark.parametrize("case", sorted(UNSELECTED))
def test_row_admission_is_the_banks_registry_rule(case, tmp_path, monkeypatch):
    """Without admission the role runs every forward and writes a body, and the bank
    rejects it at load for the reason ``build`` now gives before any forward."""
    rows, _ = v23_rows()
    mutate, match = UNSELECTED[case]
    mutate(rows)
    monkeypatch.setattr(tt, "admit", lambda rows, keys, vocabulary: None)
    calls = []
    path = tmp_path / "t.safetensors"
    receipt, _ = build(host(), rows, BANK, path, guard=calls.append)
    assert len(calls) == 6 and path.exists()
    with pytest.raises(ValueError, match=match):
        PreservationTargets.load(
            path, receipt, rows, BANK, expected_receipt_plan_sha256=plan_hash(receipt)
        )


def test_admission_applies_the_banks_tensor_rule():
    torch.manual_seed(3)
    good = torch.randn(3, 43).log_softmax(-1)
    index = [dict(index="0", key="a", row_sha256="0" * 64, supervised_tokens=3, shape=[3, 43])]
    tt.admit_targets({"0": good}, index)
    top_k = torch.where(good >= good.topk(4, -1).values[:, -1:], good, float("-inf"))
    for bad, match in (
        (good + 1e-5, "Normalized teacher log probabilities"),
        (top_k.log_softmax(-1), "Finite detached FP32"),
        (good[:, :8].log_softmax(-1), "Finite detached FP32"),
        (good.double(), "Finite detached FP32"),
        (good.bfloat16(), "Finite detached FP32"),
        (good.clone().requires_grad_(True), "Finite detached FP32"),
    ):
        with pytest.raises(ValueError, match=match):
            tt.admit_targets({"0": bad}, index)
    with pytest.raises(ValueError, match="Contiguous canonical tensor index"):
        tt.admit_targets({"1": good}, [dict(index[0], index="1")])


def test_build_refuses_a_body_the_bank_would_reject(tmp_path, monkeypatch):
    rows, _ = v23_rows()
    extract = tt.extract

    def shifted(*args, **kwargs):
        tensors, index = extract(*args, **kwargs)
        return {k: v + 1e-5 for k, v in tensors.items()}, index

    monkeypatch.setattr(tt, "extract", shifted)
    path = tmp_path / "t.safetensors"
    with pytest.raises(ValueError, match="Normalized teacher log probabilities"):
        build(host(), rows, BANK, path)
    assert not path.exists()


def test_existing_body_is_never_overwritten(tmp_path):
    rows, _ = v23_rows()
    path = tmp_path / "t.safetensors"
    path.write_bytes(b"keep")
    with pytest.raises(ValueError, match="Exclusive teacher targets"):
        build(host(), rows, BANK, path)
    assert path.read_bytes() == b"keep"


DIGEST, POLICY = "Expected lowercase content digest", "Pinned teacher execution policy required"


@pytest.mark.parametrize(
    "change,match,in_receipt",
    [
        pytest.param(dict(source_commit="HEAD"), DIGEST, True, id="symbolic commit"),
        pytest.param(dict(source_commit="C" * 40), DIGEST, True, id="uppercase commit"),
        pytest.param(dict(native_sha256="x" * 64), DIGEST, True, id="malformed host digest"),
        pytest.param(dict(teacher_policy="  "), POLICY, True, id="blank policy"),
        pytest.param(dict(teacher_policy=None), POLICY, True, id="no policy"),
        pytest.param(
            dict(native_sha256="0" * 64),
            "Teacher is the pinned original host",
            False,
            id="another host's digest",
        ),
    ],
)
def test_build_admits_the_plan_before_any_forward(change, match, in_receipt, tmp_path):
    rows, _ = v23_rows()
    calls = []
    path = tmp_path / "t.safetensors"
    with pytest.raises(ValueError, match=match):
        build(host(), rows, BANK, path, guard=calls.append, **change)
    assert calls == [] and not path.exists()
    if in_receipt:
        # In an otherwise valid receipt the same value is one the bank's binding rejects.
        receipt, _ = build(host(), rows, BANK, path)
        receipt.update(change)
        with pytest.raises(ValueError, match=match):
            PreservationTargets.load(
                path, receipt, rows, BANK, expected_receipt_plan_sha256=plan_hash(receipt)
            )


@pytest.mark.parametrize(
    "field,delta,after_save",
    [
        ("expected_tensor_bytes", 4, False),
        ("expected_tensor_bytes", -4, False),
        ("max_file_bytes", 0, False),
        ("max_file_bytes", 1, True),
    ],
)
def test_storage_forecast_is_exact(field, delta, after_save, tmp_path):
    """The payload is exact before any forward and a file always exceeds it; only the
    header's size waits for the save."""
    rows, _ = v23_rows()
    positions = sum(r["supervised_tokens"] for r in rows if r["key"] in BANK)
    payload = tt.target_bytes(positions, 43)
    calls = []
    path = tmp_path / "t.safetensors"
    with pytest.raises(ValueError, match="Target storage forecast"):
        build(host(), rows, BANK, path, guard=calls.append, **{field: payload + delta})
    assert len(calls) == (6 if after_save else 0) and path.exists() == after_save


def test_a_teacher_that_moves_native_weights_fails(tmp_path):
    rows, _ = v23_rows()
    graph = host()

    def guard(label):
        if label == "same_weight:0":
            with torch.no_grad():
                graph.model.lm_head.weight.add_(1.0)

    with pytest.raises(ValueError, match="Teacher never updates native weights"):
        build(graph, rows, BANK, tmp_path / "t.safetensors", guard=guard)


def test_a_different_host_is_not_the_pinned_original(tmp_path):
    rows, _ = v23_rows()
    pinned = tree_hash(host().model.state_dict())
    other = host(dtype=torch.bfloat16)  # another host: the original's identity is the pin
    calls = []
    with pytest.raises(ValueError, match="Teacher is the pinned original host"):
        build(
            other, rows, BANK, tmp_path / "t.safetensors", native_sha256=pinned, guard=calls.append
        )
    assert calls == [] and not (tmp_path / "t.safetensors").exists()
