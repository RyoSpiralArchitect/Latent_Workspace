"""Tiny real native Mistral: v4 route, gradient, spill, checkpoint and refusal checks."""

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import test_distillation_owner as base
import torch
import v27_binding_bank as bank

from latent_workspace import binding_objective as bo
from latent_workspace import teacher_targets as tt
from latent_workspace.native_owner import BINDING_FORMAT, NativeFullUpdateOwner
from latent_workspace.offload import CompleteCPUWindow
from latent_workspace.optimizer_state import rng_state, tree_hash


def fixtures():
    return [
        [
            dict(
                key=f"x/{step}/{j}",
                role="binding",
                split="train",
                language="en",
                target_ids=[8 + (j + step) % 3, 2],
                views=dict(
                    inline=dict(query_ids=[1, 3, 18 + j, 15 + step, 11, 4], memory_ids=[]),
                    workspace=dict(query_ids=[1, 3, 11, 4], memory_ids=[18 + j, 15 + step]),
                ),
            )
            for j in range(8)
        ]
        for step in range(2)
    ]


def registry(route):
    return bo.BindingBank(
        route, [base.declared(base.WINDOW), base.declared(base.OTHER)], fixtures()
    )


def setup(root, route, dtype=torch.bfloat16):
    x = registry(route)
    s = base.setup(root, dtype=dtype, layers=6, cut=4)
    contract = s.contract | dict(objective=bo.objective(s.contract["objective"], x))
    return NativeFullUpdateOwner(
        s.owner.graph,
        config=s.owner.config,
        run_contract=contract,
        preservation=s.P,
        distillation=s.D,
        binding=x,
    )


def restore(owner, payload, **kw):
    options = dict(
        expected_state_sha256=tree_hash(payload),
        config=owner.config,
        expected_run_contract=owner.run_contract,
        preservation=owner.preservation,
        distillation=owner.distillation,
        binding=owner.binding,
    )
    return NativeFullUpdateOwner.restore(owner.graph, payload, **(options | kw))


def batch(owner, step, k):
    row = owner.binding.row(step, k) if k.startswith("x/") else base.ROWS[k]
    return tt.batch(row, base.device())


def run(owner):
    i = owner.completed_steps
    plan = owner.binding.window(i)
    owner.begin_window(plan)
    receipts = [owner.accumulate(k, batch(owner, i, k)) for k, _ in plan]
    return receipts, owner.step()


@pytest.mark.parametrize("route", bo.ROUTES)
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_all_gradients_and_one_clip(tmp_path, route, dtype):
    owner = setup(tmp_path, route, dtype)
    plan = owner.binding.window(0)
    owner.begin_window(plan)
    grads, merged = base._capture(owner)
    for k, _ in plan:
        rec = owner.accumulate(k, batch(owner, 0, k))
        assert (
            rec["ce_denominator"],
            rec["preservation_denominator"],
            rec["distillation_denominator"],
        ) == (6, 3, 9)
        if k.startswith("x/"):
            assert rec["role"] == "binding" and rec["binding_route"] == route
            assert rec["scaled_ce"] is rec["kl_sum"] is rec["distillation_kl_sum"] is None
            assert rec["word_nll"] + rec["eos_nll"] == pytest.approx(rec["loss_sum"])
            assert (
                rec["scaled_loss"] == rec["scaled_binding_ce"] == pytest.approx(rec["loss_sum"] / 6)
            )
        elif k.startswith("d/"):
            assert rec["scaled_loss"] == rec["scaled_distillation_kl"] and rec["scaled_ce"] is None
    step = owner.step()
    assert (
        step["tokens_seen"],
        step["preservation_tokens_seen"],
        step["distillation_tokens_seen"],
        step["binding_tokens_seen"],
    ) == (6, 3, 9, 16)
    # Independent old owner: equal native gradients for all old rows, bit for bit.
    v3 = base.setup(tmp_path, dtype=dtype, layers=6, cut=4).owner
    v3.begin_window(base.declared(base.WINDOW))
    legacy, _ = base._capture(v3)
    for k in base.WINDOW:
        v3.accumulate(k, batch(owner, 0, k))
    assert tree_hash(legacy) == tree_hash(grads[: len(legacy)])
    # Independent reference for X: use the assigned literal forward only.
    graph = copy.deepcopy(v3.graph)
    win = CompleteCPUWindow(graph.model.named_parameters(), merge_device="cpu")
    for j, (key, _) in enumerate(plan):
        if j < len(legacy):
            for n, param in graph.model.named_parameters():
                param.grad = legacy[j][n].to(param.device).clone()
        else:
            row = fixtures()[0][j - len(legacy)]
            v = row["views"][route]
            q = v["query_ids"]
            inputs = tt.batch(
                dict(
                    input_ids=q + row["target_ids"],
                    memory_ids=v["memory_ids"],
                    labels=[-100] * len(q) + row["target_ids"],
                ),
                base.device(),
            )
            (graph(**inputs).loss_sum / base.N).backward()
            for n, param in graph.model.named_parameters():
                assert torch.equal(param.grad.cpu(), grads[j][n])
        win.spill()
    total, _ = win.take(len(plan))
    assert tree_hash(total) == tree_hash(merged)
    assert step["completed_steps"] == 1 and 0 < step["clip_coefficient"] < 1


@pytest.mark.parametrize("route", bo.ROUTES)
def test_binding_checkpoint_roundtrip(tmp_path, route):
    owner = setup(tmp_path, route)
    run(owner)
    receipt = owner.save(tmp_path / "step1.pt")
    payload = torch.load(tmp_path / "step1.pt", map_location="cpu", weights_only=True)
    assert payload["format"] == BINDING_FORMAT and payload["binding_tokens_seen"] == 16
    expected = run(owner)
    after = tree_hash(owner.payload())
    other = setup(tmp_path, route)
    replay = restore(other, payload, expected_state_sha256=receipt["state_sha256"])
    assert run(replay) == expected and tree_hash(replay.payload()) == after
    assert (replay.tokens_seen, replay.distillation_tokens_seen, replay.binding_tokens_seen) == (
        12,
        16,
        32,
    )
    with pytest.raises(ValueError, match="cursor"):
        replay.begin_window(replay.binding.window(0))


@pytest.mark.parametrize(
    "attack", ["route", "cursor", "steal_ce", "history", "order", "key", "no_x", "v3"]
)
def test_no_publication_on_bad_restore(tmp_path, attack):
    owner = setup(tmp_path, "inline")
    run(owner)
    saved = owner.payload()
    other = setup(tmp_path, "workspace" if attack == "route" else "inline")
    if attack == "cursor":
        saved["binding_tokens_seen"] -= 1
    elif attack == "steal_ce":
        saved["tokens_seen"] += 16
    elif attack == "history":
        saved["binding_history"][0].reverse()
    elif attack == "order":
        saved["history"][0][:2] = saved["history"][0][:2][::-1]
    elif attack == "key":
        saved["history"][0][-1] = ("x/1/7", 2)
    elif attack == "no_x":
        saved["history"][0] = saved["history"][0][:-8]
    elif attack == "v3":
        saved["format"] = base.DISTILLATION_FORMAT
    before = tree_hash((other.model.state_dict(), rng_state()))
    with pytest.raises(ValueError):
        restore(other, saved)
    assert tree_hash((other.model.state_dict(), rng_state())) == before


@pytest.mark.parametrize(
    "damage", ["route", "label", "mask", "memory", "question", "input", "order"]
)
def test_unassigned_view_and_mutation_rejected(tmp_path, damage):
    owner = setup(tmp_path, "workspace")
    plan = owner.binding.window(0)
    if damage == "order":
        with pytest.raises(ValueError, match="schedule"):
            owner.begin_window(plan[1:] + plan[:1])
        return
    owner.begin_window(plan)
    for k in base.WINDOW:
        owner.accumulate(k, batch(owner, 0, k))
    key = plan[len(base.WINDOW)][0]
    b = batch(owner, 0, key)
    if damage == "route":
        b = tt.batch(registry("inline").row(0, key), base.device())
    elif damage == "label":
        b["labels"][0, -1] = -100
    elif damage == "mask":
        b["attention_mask"][0, 0] = 0
    elif damage == "memory":
        b["memory_ids"][0, 0] += 1
    elif damage == "input":
        b["input_ids"][0, -2] += 1
    else:
        b["input_ids"][0, 2] += 1
    with pytest.raises(ValueError, match="binding route|Binding batch"):
        owner.accumulate(key, b)
    assert owner.failed and owner.completed_steps == 0 and not owner.binding_history


@pytest.mark.parametrize(
    "damage", ["no_eos", "both", "same", "route", "suffix", "collision", "slots"]
)
def test_bank_holds_exact_rows(damage):
    f = fixtures()
    old = [base.declared(base.WINDOW), base.declared(base.OTHER)]
    if damage == "no_eos":
        f[0][0]["target_ids"].pop()
    elif damage == "both":
        del f[1][3]["views"]["inline"]
    elif damage == "same":
        f[0][1]["key"] = f[0][0]["key"]
    elif damage == "route":
        f[0][4]["views"]["inline"]["memory_ids"] = [5]
    elif damage == "suffix":
        f[1][4]["views"]["workspace"]["query_ids"][-1] = 5
    elif damage == "collision":
        old[0].append(("x/0/3", 2))
    elif damage == "slots":
        f[1].pop()
    with pytest.raises(ValueError):
        bo.BindingBank("workspace", old, f)


def test_live_objective_ownership(tmp_path):
    owner = setup(tmp_path, "workspace")
    owner.binding = registry("workspace")
    with pytest.raises(ValueError, match="ownership"):
        owner.begin_window(owner.binding.window(0))
    owner = setup(tmp_path, "workspace")
    owner.run_contract["objective"]["binding"]["route"] = "inline"
    with pytest.raises(ValueError, match="identity"):
        owner.payload()


def test_training_word_ledger():
    manifest = json.loads((bank.HERE / "X_MANIFEST.json").read_bytes())
    body = (bank.HERE / "X.jsonl").read_bytes()
    assert bank.form.sha(body) == manifest["body"]
    rows = list(map(json.loads, body.splitlines()))
    assert bank.validate(rows) == manifest["summary"]
    assert manifest["summary"]["positions"] == 512
    if "V27_TOKENIZER" in os.environ:
        assert len(bank.verify(Path(os.environ["V27_TOKENIZER"]))) == 32
    # No contrast pair may differ on a second record token.
    broken = copy.deepcopy(rows)
    broken[2]["views"]["workspace"]["memory_ids"][0] += 1
    with pytest.raises(ValueError, match="record edit"):
        bank.validate(broken)
    broken = copy.deepcopy(rows)
    broken[0]["target"] = broken[0]["neighbor"]
    with pytest.raises(ValueError):
        bank.validate(broken)


def test_fourth_mode_fresh_process(tmp_path):
    command = """
import sys,json
from pathlib import Path
root,path,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(root/t) for t in ("src","scripts","tests")]
import torch
from test_v27_binding_owner import setup,run,restore
from latent_workspace.optimizer_state import tree_hash
torch.set_num_threads(2)
torch.use_deterministic_algorithms(True)
results={}
for route in ("inline","workspace"):
    branch=path/route
    branch.mkdir(exist_ok=True)
    s=setup(branch,route)
    checkpoint=branch/"pilot.pt"
    rec=branch/"receipt.json"
    if mode=="primary":
        run(s)
        receipt=s.save(checkpoint)
        with rec.open("x") as f:
            json.dump(receipt,f)
    else:
        receipt=json.loads(rec.read_bytes())
        saved=torch.load(checkpoint,weights_only=True,map_location="cpu")
        s=restore(s,saved,expected_state_sha256=receipt["state_sha256"])
    rows,step=run(s)
    results[route]=(tree_hash(s.payload()),tree_hash(rows),tree_hash(step))
print(json.dumps(results))
"""
    outputs = []
    for mode in ("primary", "replay"):
        result = subprocess.run(
            [
                sys.executable,
                "-I",
                "-B",
                "-c",
                command,
                str(Path(__file__).resolve().parents[1]),
                str(tmp_path),
                mode,
            ],
            capture_output=True,
            text=True,
            timeout=150,
        )
        assert result.returncode == 0, result.stderr
        outputs.append(json.loads(result.stdout.splitlines()[-1]))
    assert outputs[0] == outputs[1]
    assert outputs[0]["inline"] != outputs[0]["workspace"]


@pytest.mark.parametrize("route", bo.ROUTES)
def test_integrated_step_and_order(tmp_path, route):
    import v27_ft_bridge as bridge

    owner = setup(tmp_path, route)
    lookup = dict(base.ROWS)
    start = rng_state()
    expected = run(owner)
    digest = tree_hash(owner.payload())
    other = setup(tmp_path, route)
    base.restore_rng(start)
    phases = []
    result = bridge.step(other, lookup, phases.append)
    assert phases == [
        "begin",
        *[k for i in range(14) for k in (f"before:{i}", f"after:{i}")],
        "before_step",
        "after_step",
    ]
    assert result == expected and tree_hash(other.payload()) == digest
    pair = bridge.bind([base.declared(base.WINDOW), base.declared(base.OTHER)], fixtures())
    assert pair[route].manifest() == other.binding.manifest()


@pytest.mark.parametrize("route", bo.ROUTES)
def test_no_update_difference_with_passive_word_cost(tmp_path, route):
    import v27_ft_bridge as bridge

    owner = setup(tmp_path, route)
    opts = {
        k: (owner.binding.row(0, k)["labels"][-2], 30, 31, 32) for k, _ in owner.binding.trailer(0)
    }
    start = rng_state()
    rows, s = bridge.step(owner, base.ROWS, lambda p: None)
    digest = tree_hash(owner.payload())
    meter = setup(tmp_path, route)
    base.restore_rng(start)

    def mutate_after_validation(phase):
        if phase == "begin":
            opts.clear()

    observed, t = bridge.step(meter, base.ROWS, mutate_after_validation, observe_ids=opts)
    assert not meter.graph._forward_hooks and s == t and tree_hash(meter.payload()) == digest
    for a, b in zip(rows, observed, strict=True):
        if b["role"] == "binding":
            factors = b.pop("word_cost")
            assert all(factors[k] >= -1e-5 for k in ("case", "choice", "outside"))
            assert sum(factors[k] for k in ("case", "choice", "outside")) == pytest.approx(
                a["word_nll"]
            )
        assert a == b
    bad = {k: (33, 30, 31, 32) for k, _ in meter.binding.trailer(1)}
    with pytest.raises(ValueError, match="Bound word"):
        bridge.step(meter, base.ROWS, lambda p: None, observe_ids=bad)
    assert tree_hash(meter.payload()) == digest


def test_literal_vocabulary_requires_a_verified_book(tmp_path, monkeypatch):
    import v27_ft_bridge as bridge

    owner = setup(tmp_path, "inline")
    monkeypatch.setattr(owner.graph.host.head, "out_features", 32768)
    phases = []
    with pytest.raises(ValueError, match="Verified palette"):
        bridge.step(owner, base.ROWS, phases.append, observe_ids={}, meter_width=4)
    assert not phases and owner.completed_steps == 0


def test_cost_is_conditional_softmax_not_best_case():
    from latent_workspace.readout_cost import factor, observe

    z = torch.tensor([0.1, 2.0, 2.25, 1.9, 0.0, 0.8], dtype=torch.float64)
    got = factor(*observe(z.repeat(1, 3, 1), (0, 1, 2, 3)), full_nll=float(-z.log_softmax(0)[0]))
    g, G, n, N, *other = z.softmax(0)
    for k, v in [
        ("case", g / (g + G)),
        ("choice", (g + G) / (g + G + n + N)),
        ("outside", 1 - sum(other)),
    ]:
        assert got[k] == pytest.approx(float(-v.log()))
    assert factor(-2.0, 1.0, -0.5)["outside"] is None
    with pytest.raises(ValueError):
        factor(-2.0, 1.0, -0.5, full_nll=0.0)
    with pytest.raises(ValueError):
        observe(z.repeat(1, 3, 1), (0, 1, 1, 2))
