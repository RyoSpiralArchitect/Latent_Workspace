"""Exercise X2-FT01 with the actual tokenizer, small random Mistral, and no real weights."""

import copy
import os
from pathlib import Path
from types import SimpleNamespace

import pytest
import run_v27_x2_ft as entry
import test_distillation_owner as base
import torch
import v27_x2_gate as audit
import v27_x2_training as ft

from latent_workspace import execution as ex
from latent_workspace.native_owner import NativeFullUpdateOwner, NativeOptimizerConfig
from latent_workspace.optimizer_state import restore_rng, rng_state, tree_hash


@pytest.fixture
def plan():
    return ex.read(ft.old.ROOT / audit.PLAN)


def test_frozen_execution(plan):
    audit.validate(plan)
    assert ft.UPDATES == dict(
        teacher=0, canary_I=2, replay_I=1, canary_W=2, replay_W=1, arm_I=32, arm_W=32
    )
    assert sum(ft.UPDATES.values()) == 70
    assert audit.expected_counts(ft.meter.schedule()["ledger"], 2) == dict(
        C=1204, P=1040, D=378, X=32
    )
    legacy = ft.recipe(plan)
    assert [ft.reserve(plan, r, legacy) / ex.GIB for r in ft.ROLES] == [
        73.75,
        69,
        41,
        41,
        9,
        69,
        41,
    ]
    assert legacy["admission_forecast_bytes"] == {r: ft.reserve(plan, r, legacy) for r in ft.ROLES}
    assert ft.old.numerical_plan(legacy, ft.old.TEACHER_OBJECTIVE, 4)["backbone"]["cut"] == 4


@pytest.mark.parametrize(
    "field", ["meter_width", "arms", "cut", "checks_order", "resources", "per_arm"]
)
def test_plan_drift(plan, field):
    with pytest.raises(ValueError, match="committed plan"):
        audit.validate(plan | {field: None})


def test_generic_dispatch_refused():
    with pytest.raises(ValueError, match="gated"):
        entry.main(["dispatch"])


def timing():
    old = ft.meter.schedule()["ledger"][:2]
    return [
        dict(
            step=w["step"],
            step_seconds=100 if w["step"] == 1 else 80,
            rows=[
                dict(
                    key=str(i),
                    role="ce" if i < w["old_rows"] else "binding",
                    row_seconds=9 if w["step"] == 1 else 2 if i < w["old_rows"] else 3,
                    hash_seconds=30,
                )
                for i in range(w["rows"])
            ],
        )
        for w in old
    ], old


def test_projection_excludes_only_hash(plan):
    t, w = timing()
    result = audit.projection(t, w, plan["timing"])
    assert result["forecast_seconds"] == 2 * 2259 + 3 * 256 + 32 * 100 + 600


@pytest.mark.parametrize("failure", ["nan", "infinite", "cold", "duplicate", "relabel", "slow"])
def test_missing_or_unaffordable(plan, failure):
    t, w = timing()
    row = t[1]["rows"][-1]
    if failure == "nan":
        row["row_seconds"] = float("nan")
    elif failure == "infinite":
        t[0]["step_seconds"] = float("inf")
    elif failure == "cold":
        del t[1]
    elif failure == "duplicate":
        row["key"] = "0"
    elif failure == "relabel":
        row["role"] = "ce"
    else:
        row["row_seconds"] = 300
    with pytest.raises(ValueError):
        audit.projection(t, w, plan["timing"])


def test_no_archive_drift_or_partial_terminal(tmp_path):
    ex.write_new(tmp_path / "STARTED.json", dict(version=1))
    ex.write_new(
        tmp_path / "FINISHED.json", dict(status=audit.CHECKED, files=ex.manifest(tmp_path))
    )
    audit.closed(tmp_path, audit.CHECKED)
    with pytest.raises(ValueError):
        audit.closed(tmp_path, audit.TRAINED)
    ex.write_new(tmp_path / "extra", {})
    with pytest.raises(ValueError):
        audit.closed(tmp_path, audit.CHECKED)


@pytest.mark.parametrize("where", ["hash", "update"])
def test_nonidentical_replay(where):
    a = dict(rows=[dict(accumulated_gradient_sha256="a" * 64)], update=dict(completed_steps=2))
    b = copy.deepcopy(a)
    audit.matched(a, b, checking=True)
    if where == "hash":
        b["rows"][0]["accumulated_gradient_sha256"] = "b" * 64
    else:
        b["update"]["completed_steps"] = 1
    with pytest.raises(ValueError):
        audit.matched(a, b, checking=True)


@pytest.mark.parametrize("arm", ["I", "W"])
def test_exact_meter_file_resume_and_fresh_start(plan, monkeypatch, tmp_path, arm):
    """Literal 32k vocabulary. Only legacy prefixes and model size are small."""
    tok = Path(os.environ["V27_TOKENIZER"])
    from test_distillation_targets import PEAKED_HEAD
    from transformers import MistralConfig, MistralForCausalLM
    from v27_literal_x_scratch import seed_host

    # Same 47 seed and 128 positions as the literal-vocabulary integration proof.
    def host(layers, dtype):
        seed_host()
        cfg = MistralConfig(
            vocab_size=32768,
            hidden_size=16,
            intermediate_size=32,
            num_hidden_layers=layers,
            max_position_embeddings=128,
            num_attention_heads=4,
            num_key_value_heads=2,
            attention_dropout=0.0,
            pad_token_id=0,
            sliding_window=None,
            use_cache=False,
        )
        cfg._attn_implementation = "eager"
        model = MistralForCausalLM(cfg).to(device=base.device(), dtype=dtype).eval()
        # Same synthetic 32k head as test_teacher_targets; real 7B is never scaled.
        with torch.no_grad():
            model.lm_head.weight.mul_(PEAKED_HEAD)
        return model

    monkeypatch.setattr(base, "host", host)
    groups = ft.meter.bank.verify(tok)
    monkeypatch.setattr(base, "VOCAB", 32768)
    pair = ft.bridge.bind(
        [base.declared((base.WINDOW, base.OTHER)[i % 2]) for i in range(32)], groups
    )
    bank = pair[plan["arms"][arm]]
    windows = []
    for i in range(2):
        w = bank.window(i)
        windows.append(
            dict(
                order=ex.plan_hash(w),
                old_order=ex.plan_hash(w[:-8]),
                step=i + 1,
                rows=len(w),
                old_rows=len(w) - 8,
                C=6,
                P=3,
                D=(9, 7)[i],
                X=16,
            )
        )
    ctx = SimpleNamespace(
        pair=pair,
        groups=groups,
        lookup=base.ROWS,
        book=ft.bridge.PaletteBook(tok, "x2"),
        ids=ft.bridge.alternatives(groups),
        ledger=dict(ledger=windows),
        p_keys=set(base.P_KEYS),
        d_keys={r["key"] for r in base.D_ROWS},
    )

    def fresh():
        stub = base.setup(tmp_path, layers=6, cut=4, dtype=torch.bfloat16)
        kw = dict(preservation=stub.P, distillation=stub.D, binding=bank)
        contract = stub.contract | dict(objective=ft.bo.objective(stub.contract["objective"], bank))
        return stub.owner.graph, NativeOptimizerConfig(), contract, kw

    def guard(label, **kw):
        assert label

    args = SimpleNamespace(
        output=tmp_path / ("canary_" + arm), role="canary_" + arm, checkpoints=tmp_path / "files"
    )
    args.output.mkdir()
    args.checkpoints.mkdir()
    core = SimpleNamespace(
        legacy=SimpleNamespace(backward=SimpleNamespace(host_available=lambda: 200 * ex.GIB))
    )
    cfg = ft.old.numerical_plan(ft.recipe(plan), ft.old.TEACHER_OBJECTIVE, 4)
    graph, config, contract, kw = fresh()
    owner = NativeFullUpdateOwner(graph, config=config, run_contract=contract, **kw)
    initial = rng_state()
    ft.update(owner, ctx, guard, args.output, 1, checking=True)
    ft.save(owner, ctx, core, args, cfg, guard)
    audit.checkpoint(tmp_path, args.role)
    second = ft.update(owner, ctx, guard, args.output, 2, checking=True)
    full_hash = tree_hash(owner.payload())
    repeat = SimpleNamespace(output=tmp_path / ("replay_" + arm), checkpoints=args.checkpoints)
    repeat.output.mkdir()
    graph, config, contract, kw = fresh()
    restored = ft.restore(graph, config, contract, ctx, core, repeat, cfg, guard, kw, args.role)
    replay = ft.update(restored, ctx, guard, repeat.output, 2, checking=True)
    audit.matched(second, replay, checking=True)
    assert tree_hash(restored.payload()) == full_hash
    graph, config, contract, kw = fresh()
    unmetered = NativeFullUpdateOwner(graph, config=config, run_contract=contract, **kw)
    restore_rng(initial)
    for _ in range(2):
        ft.bridge.step(unmetered, ctx.lookup, guard)
    assert tree_hash(unmetered.payload()) == full_hash
    graph, config, contract, kw = fresh()
    science = NativeFullUpdateOwner(graph, config=config, run_contract=contract, **kw)
    restore_rng(initial)
    off = tmp_path / "science"
    off.mkdir()
    for step in (1, 2):
        obs = ft.update(science, ctx, guard, off, step, checking=False)
        audit.matched(ex.read(args.output / f"step{step}.json"), obs, checking=False)
    assert tree_hash(science.payload()) == full_hash
