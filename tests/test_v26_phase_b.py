"""V26 Phase B runner: plan, windows, admission, gate, retirement, summaries and tiny roles.

No real model, Furnace path or network. Tiny 17-layer Mistral hosts at cuts 4 and 8, with
the banks and rows of ``test_distillation_owner`` and ``test_distillation_targets``, run
the runner's v3 helpers and, end to end, all six role bodies (model loading and the rows
bundle replaced by tiny fixtures). CPU by default; ``LTWS_TEST_DEVICE`` selects CUDA.
"""

import copy
import hashlib
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import run_v23_preservation_ft as v23  # noqa: E402
import run_v26_phase_b as run  # noqa: E402
import test_distillation_owner as tdo  # noqa: E402

from latent_workspace import distillation_targets as dt  # noqa: E402
from latent_workspace.execution import plan_hash  # noqa: E402
from latent_workspace.native_memory import NativeMemoryCausalLM  # noqa: E402
from latent_workspace.native_owner import NativeOptimizerConfig  # noqa: E402
from latent_workspace.optimizer_state import rng_state, tree_hash  # noqa: E402

ex = run.ex
GIB = ex.GIB
EOS = 2
VOCAB = tdo.VOCAB
LAYERS = 17
SEAL = {"source_commit": "1" * 40, "source_hashes": {}}
TABLE = {
    "teacher": 46_976_204_800,
    "canary_A": 41_875_931_136,
    "canary_B": 41_875_931_136,
    "replay_B": 7_516_192_768,
    "arm_A": 71_940_702_208,
    "arm_B": 41_875_931_136,
}


def committed():
    return ex.read(run.ROOT / run.PLAN)


def no_guard(*_args, **_kwargs):
    return None


def core(available=200 * GIB):
    return SimpleNamespace(
        legacy=SimpleNamespace(backward=SimpleNamespace(host_available=lambda: available))
    )


# -- the plan ------------------------------------------------------------------------


def audit_fixture():
    positions = dict(
        d_train=dict(boolq=1536, squad=4304),
        d_dev=dict(boolq=256, squad=712),
        canary=dict(boolq=4, squad=38),
    )
    bank = sum(positions[s][d] for s in run.SELECTIONS for d in run.DATASETS)
    positions["bank"] = bank
    return dict(
        positions=positions,
        distillation_positions=bank,
        distillation_tensor_bytes=bank * 131072,
        distillation_rows=1796,
        pairs_sha256="a" * 64,
        registry_sha256="b" * 64,
        guard_sha256=dict(boolq="c" * 64, squad="d" * 64),
        panel=dict(boolq=dict(items=731, groups=640, yes=455), squad=dict(items=1000, groups=40)),
    )


@pytest.fixture
def filled(tmp_path, monkeypatch):
    """The committed plan as commit S would fill it, against a fixture rows manifest."""
    plan = committed()
    path = tmp_path / "MANIFEST.json"
    manifest = dict(
        schema=run.ROWS_MANIFEST_SCHEMA,
        recipe_sha256=plan_hash(plan["rows"]),
        files={},
        source={},
        audit=audit_fixture(),
    )
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(run, "manifest_path", lambda plan: path)
    plan["prepared"] = run.prepared_from(path)
    if plan["qualification_cases"] is None:
        plan["qualification_cases"] = run.EXISTING_CASES + 100
    return plan


def test_committed_plan_state():
    plan = committed()
    manifest = run.ROOT / run.ROWS_MANIFEST
    cases = plan["qualification_cases"]
    assert cases is None or (type(cases) is int and cases > run.EXISTING_CASES)
    if manifest.exists():
        run.validate(plan)
        assert plan["prepared"] == run.prepared_from(manifest)
        assert plan["prepared"]["rows_manifest_sha256"] == ex.digest(manifest)
        return
    assert plan["prepared"] is None
    with pytest.raises(ValueError, match=run.CASES_PENDING if cases is None else run.PENDING):
        run.validate(plan)
    plan["qualification_cases"] = cases or run.EXISTING_CASES + 1
    with pytest.raises(ValueError, match="Phase B rows preparation pending"):
        run.validate(plan)
    # prepare-seal validates the plan, so no seal exists before commit S.
    with pytest.raises(ValueError):
        run.main(["prepare-seal", "--output", "/nonexistent/SOURCE_SEAL.json"])


def test_filled_plan_validates_against_the_manifest_audit(filled):
    run.validate(filled)
    prepared = filled["prepared"]
    assert prepared["distillation_rows"] == 1796
    assert prepared["distillation_tensor_bytes"] == prepared["distillation_positions"] * 131072
    assert prepared["training_distillation_positions"] == 1536 + 4304
    assert prepared["canary_distillation_positions"] == 4 + 38
    assert prepared["panel_items"] == {"boolq": 731, "squad": 1000}


@pytest.mark.parametrize(
    "field,value",
    [
        ("rows_manifest_sha256", "e" * 64),
        ("pairs_sha256", "e" * 64),
        ("distillation_registry_sha256", "e" * 64),
        ("distillation_rows", 1795),
        ("distillation_positions", 1),
        ("distillation_tensor_bytes", 1),
        ("training_distillation_positions", 5839),
        ("canary_distillation_positions", 41),
        ("guard_sha256", {"boolq": "e" * 64, "squad": "d" * 64}),
        ("panel_items", {"boolq": 731, "squad": 999}),
        ("extra", 1),
    ],
)
def test_prepared_fields_must_restate_the_manifest(filled, field, value):
    filled["prepared"][field] = value
    with pytest.raises(ValueError):
        run.validate(filled)


def test_prepared_payload_must_fit_the_distillation_cap(filled, tmp_path, monkeypatch):
    manifest = ex.read(run.manifest_path(filled))
    audit = manifest["audit"]
    audit["positions"]["d_dev"]["squad"] += 20000  # about 3.3 GiB of D targets
    audit["positions"]["bank"] += 20000
    audit["distillation_positions"] = audit["positions"]["bank"]
    audit["distillation_tensor_bytes"] = audit["positions"]["bank"] * 131072
    path = tmp_path / "BIG.json"
    path.write_text(json.dumps(manifest))
    monkeypatch.setattr(run, "manifest_path", lambda plan: path)
    filled["prepared"] = run.prepared_from(path)
    with pytest.raises(ValueError, match="Distillation storage forecast"):
        run.validate(filled)


def _set(plan, path, value):
    *head, last = path
    target = plan
    for key in head:
        target = target[key]
    target[last] = value


MUTATIONS = [
    (("arms", "B", "cut"), 6),
    (("arms", "B", "cut"), 4),
    (("arms", "A", "cut"), 2),
    (("arms", "A", "cut"), 8),
    (("arms", "B", "lr"), 1e-7),
    (("arms", "A", "checkpoint"), "arm_A_final.pt"),
    (("arms", "C"), {"cut": 6, "checkpoint": "arm_C_step32.pt"}),
    (("arm_order",), ["B", "A"]),
    (("coefficients", "preservation"), 0.5),
    (("coefficients", "distillation"), 0.0),
    (("coefficients", "distillation"), 1),
    (("d_rows_per_window", "boolq"), 23),
    (("d_rows_per_window", "squad"), 25),
    (("canary_d_rows_per_window", "boolq"), 2),
    (("canary_d_rows_per_window", "squad"), 0),
    (("resources", "disk_free_gib"), 49),
    (("resources", "allocator_cap_gib"), 31),
    (("checkpoint_names",), ["arm_A_step32.pt", "canary_B_step1.pt", "arm_B_step32.pt"]),
    (("checkpoint_max_bytes",), 32 * GIB),
    (("contention_reserve_bytes",), 6 * GIB),
    (("write_reserve_bytes",), 30 * GIB),
    (("admission_forecast_bytes", "teacher"), TABLE["teacher"] - 1),
    (("admission_forecast_bytes", "canary_A"), TABLE["canary_A"] + 1),
    (("admission_forecast_bytes", "canary_B"), TABLE["replay_B"]),
    (("admission_forecast_bytes", "replay_B"), 0),
    (("admission_forecast_bytes", "arm_A"), TABLE["arm_B"]),
    (("admission_forecast_bytes", "arm_B"), TABLE["arm_A"]),
    (("admission", "peak_cuda_reserved_max_bytes"), 31 * GIB),
    (("admission", "time_limit_seconds"), 14400),
    (("admission", "time_overhead_seconds"), 0),
    (("phase_a", "terminal_sha256"), "0" * 64),
    (("phase_a", "branch_b"), 6),
    (("phase_a", "plan_sha256"), "0" * 64),
    (("criterion", "sha256"), "0" * 64),
    (("teacher_policy",), "a different teacher"),
    (("distillation_teacher_policy",), "a different teacher"),
    (("teacher_device",), "cpu"),
    (("sentinels",), "recorded"),
    (("no_retry",), False),
    (("new_sequences",), 1),
    (("judge_calls",), 1),
    (("weight_deletions",), 1),
    (("old_expression_gate",), "PASS"),
    (("winner",), "B"),
    (("non_regression",), "ESTABLISHED"),
    (("training_updates_per_arm",), 64),
    (("training_rows_per_arm",), 723),
    (("training_ce_tokens_per_arm",), 20861),
    (("training_preservation_tokens",), 16762),
    (("teacher_rows",), 90),
    (("vocabulary",), 32000),
    (("target_dtype",), "bfloat16"),
    (("temperature",), 2.0),
    (("distillation_max_bytes",), 3 * GIB),
    (("distillation_target_file_max_bytes",), 2 * GIB),
    (("gap_cuts",), [0, 4, 8]),
    (("v23_canary_reference", "sha256"), "0" * 64),
    (("qualification_test_files",), run.QUALIFICATION_TEST_FILES[:-1]),
    (("qualification_cases",), run.EXISTING_CASES),
    (("qualification_cases",), "1100"),
    (("qualification_gpu_limit_gib",), 8),
    (("rows_bundle",), "/tmp/rows"),
    (("output_root",), "/tmp/out"),
    (("canary_retirement", "files"), 2),
    (("reference_plan_sha256",), "0" * 64),
    (("preservation_plan_sha256",), "0" * 64),
    (("pass_status",), "PASS"),
    (("unexpected",), 1),
    (("rows", "counts", "d_train", "boolq"), 767),
    (("rows", "bounds", "max_memory_tokens"), 256),
    (("rows", "rank_prefixes", "select"), "v26-phaseb-other:"),
    (("rows", "squad_golds"), 2),
    (("rows", "train", "boolq", "sha256"), "0" * 64),
    (("world_gradient_share",), "the sum of row gradient norms over the CE rows"),
]


@pytest.mark.parametrize("path,value", MUTATIONS, ids=lambda v: str(v))
def test_every_departure_is_refused(filled, path, value):
    run.validate(filled)
    _set(filled, path, value)
    with pytest.raises(ValueError) as error:
        run.validate(filled)
    assert "preparation pending" not in str(error.value)


def test_branch_b_is_bound_to_the_phase_a_terminal(filled, monkeypatch):
    """A plan naming cut 6 for B is refused even when every constant is moved with it."""
    monkeypatch.setattr(run, "PHASE_A", dict(run.PHASE_A, branch_b=6))
    monkeypatch.setattr(run, "ARMS", dict(run.ARMS, B={"cut": 6, "checkpoint": "arm_B_step32.pt"}))
    filled["phase_a"]["branch_b"] = 6
    filled["arms"]["B"]["cut"] = 6
    with pytest.raises(ValueError, match="Phase A's named branches"):
        run.validate(filled)
    terminal = ex.read(run.ROOT / run.PHASE_A["terminal"])
    assert terminal["summary"]["branch"]["branch_b"] == 8
    assert ex.digest(run.ROOT / run.PHASE_A["terminal"]) == run.PHASE_A["terminal_sha256"]


def test_arms_differ_only_in_cut_and_checkpoint():
    arms = committed()["arms"]
    assert set(arms) == {"A", "B"}
    assert {k: v for k, v in arms["A"].items() if k not in ("cut", "checkpoint")} == {
        k: v for k, v in arms["B"].items() if k not in ("cut", "checkpoint")
    }
    assert (arms["A"]["cut"], arms["B"]["cut"]) == (4, 8)
    assert committed()["checkpoint_names"] == [
        "canary_B_step1.pt",
        arms["A"]["checkpoint"],
        arms["B"]["checkpoint"],
    ]


def test_rows_recipe_is_delegated_to_the_preparation(filled, monkeypatch):
    seen = []
    monkeypatch.setattr(run.prep, "validate_recipe", lambda recipe: seen.append(recipe))
    run.validate(filled)
    assert seen == [filled["rows"]]
    assert run.prep.PLAN == run.PLAN


PRE_FIX_EXPORTER = "ef2918a72a65d7d1b8560fee90f308940c7b79c8474b8a81fe7f6ab74aceea04"


def test_train_exporter_pin_is_the_committed_exporter():
    """The recipe pins the exporter that is in the repo (and in git), not a scratch copy."""
    export = committed()["rows"]["train"]["export"]
    assert export == {"path": run.EXPORTER, "sha256": ex.digest(run.ROOT / run.EXPORTER)}
    assert export["sha256"] != PRE_FIX_EXPORTER
    blob = subprocess.run(
        ["git", "-C", str(run.ROOT), "show", f"HEAD:{run.EXPORTER}"],
        capture_output=True,
        check=False,
    )
    if blob.returncode != 0:
        pytest.skip("no git history for the exporter")
    assert hashlib.sha256(blob.stdout).hexdigest() == export["sha256"]


@pytest.mark.parametrize(
    "field,value",
    [("sha256", PRE_FIX_EXPORTER), ("sha256", "0" * 64), ("path", "scripts/export_v26_squad.py")],
)
def test_a_stale_train_exporter_pin_is_refused(filled, monkeypatch, field, value):
    """The runner checks the exporter pin itself, whatever the preparation's recipe says."""
    monkeypatch.setattr(run.prep, "validate_recipe", lambda recipe: recipe)
    run.validate(filled)
    filled["rows"]["train"]["export"][field] = value
    with pytest.raises(ValueError, match="Pinned train exporter"):
        run.validate(filled)


def test_numerical_plan_changes_only_objective_cut_and_saves():
    plan = committed()
    old = ex.read(run.ROOT / plan["reference_plan"])
    for cut in (4, 8):
        new = run.numerical_plan(plan, {"schema": "objective"}, cut)
        assert new["objective"] == {"schema": "objective"}
        assert new["backbone"]["cut"] == cut
        assert new["checkpoint_names"] == plan["checkpoint_names"]
        rest = {k: v for k, v in new.items() if k not in ("objective", "checkpoint_names")}
        rest["backbone"] = {k: v for k, v in new["backbone"].items() if k != "cut"}
        before = {k: v for k, v in old.items() if k not in ("objective", "checkpoint_names")}
        before["backbone"] = {k: v for k, v in old["backbone"].items() if k != "cut"}
        assert rest == before
        assert new["seed"] == 47 and new["optimizer"]["learning_rate"] == 2e-7
    assert ex.read(run.ROOT / plan["reference_plan"]) == old  # never mutated
    assert run.original_sha256(plan) == old["backbone"]["identity"]["state_tree_v1_sha256"]


def test_v23_constants_and_schema_are_the_engines():
    from latent_workspace import distillation_objective

    plan, v23_plan = committed(), ex.read(run.ROOT / run.PRESERVATION_PLAN)
    for field in run.V23_FIELDS:
        assert plan[field] == v23_plan[field]
    assert plan["objective_schema"] == distillation_objective.SCHEMA
    assert plan["distillation_max_bytes"] == dt.MAX_BYTES
    assert plan["write_reserve_bytes"] == run.snapshots.WRITE_RESERVE
    assert plan["gap_cuts"] == ex.read(run.ROOT / run.PHASE_A["plan"])["cuts"]
    assert plan["qualification_test_files"][:19] == v23_plan["qualification_test_files"]


# -- tiny worlds: V22 rows and a Phase B bundle ------------------------------------------

V22_ROWS = [
    dict(key="p0", role="prose", ids=[1, 11, 12, 13, 2], n=3, memory=[]),
    dict(key="p1", role="code", ids=[1, 16, 17, 2], n=2, memory=[]),
    dict(key="w0", role="world", mode="affected", ids=[1, 11, 14, 2], n=2, memory=[3, 4, 5]),
    dict(key="w1", role="world", mode="unaffected", ids=[1, 15, 13, 12, 2], n=3, memory=[6, 7]),
    dict(key="dv0", role="prose", ids=[1, 18, 19, 2], n=2, memory=[], split="dev"),
    dict(
        key="dv1",
        role="world",
        mode="affected",
        ids=[1, 11, 14, 2],
        n=2,
        memory=[3, 5],
        split="dev",
    ),
]
SCHEDULE = dict(
    canary=[["p1", "w0"], ["w1", "p0"]],
    training=[["p0", "w0"], ["w1", "p1"]],
    development=["dv0", "dv1"],
)
TINY_COUNTS = {
    "d_train": {"boolq": 2, "squad": 2},
    "d_dev": {"boolq": 1, "squad": 1},
    "canary": {"boolq": 2, "squad": 2},
}


def v22_rows():
    rows = []
    for spec in V22_ROWS:
        ids, n = spec["ids"], spec["n"]
        row = dict(
            key=spec["key"],
            role=spec["role"],
            split=spec.get("split", "train"),
            language="en",
            input_ids=list(ids),
            labels=[-100] * (len(ids) - n) + ids[-n:],
            memory_ids=list(spec["memory"]),
            supervised_tokens=n,
        )
        if "mode" in spec:
            row["mode"] = spec["mode"]
        rows.append(row)
    return rows


def tiny_pair(pid, kind, selection, i):
    """A pair in natural_rows' shape: latent student with memory, inline teacher without."""
    passage, question = [10 + i % 7, 11, 12 + i % 3], [20 + i % 5, 21]
    if kind == "boolq":
        answer = [30 + i % 2, EOS]
    else:
        answer = [32 + i % 4] + ([33] if i % 2 else []) + [EOS]
    latent, inline = [1, 5, *question, 6], [1, 7, *passage, 8, *question, 6]
    base = dict(group_id=f"g{i}", split="train", selection=selection, kind=kind, language="en")
    rows = {}
    for layout, prompt, memory in (("student", latent, [4, *passage]), ("teacher", inline, [])):
        rows[layout] = dict(
            base,
            key=f"{pid}:{layout}",
            role=f"distillation_{layout}",
            memory_ids=memory,
            input_ids=prompt + answer,
            labels=[-100] * len(prompt) + answer,
            supervised_tokens=len(answer),
        )
    pair = dict(key=pid, kind=kind, selection=selection, **rows)
    pair["sha256"] = plan_hash(pair)
    return pair


def tiny_bundle(counts=TINY_COUNTS):
    pairs, keys, i = [], {s: {d: [] for d in run.DATASETS} for s in run.SELECTIONS}, 0
    for selection in run.SELECTIONS:
        for dataset in run.DATASETS:
            for _ in range(counts[selection][dataset]):
                pid = f"boolq-train:{i}" if dataset == "boolq" else f"squad-train:q{i:04d}"
                pairs.append(tiny_pair(pid, dataset, selection, i))
                keys[selection][dataset].append(pid)
                i += 1
    registry = dt.student_registry(
        [dict(student=p["student"], teacher=p["teacher"]) for p in pairs], vocabulary=VOCAB
    )
    positions = {
        s: {
            d: sum(p["student"]["supervised_tokens"] for p in pairs if p["key"] in keys[s][d])
            for d in run.DATASETS
        }
        for s in run.SELECTIONS
    }
    return dict(
        schema=run.prep.INPUTS_SCHEMA, pairs=pairs, keys=keys, registry=registry, audit=positions
    )


def tiny_plan(bundle):
    """The committed plan scaled to the tiny world (bodies read every count from the plan)."""
    plan = committed()
    positions = bundle["audit"]
    bank = sum(positions[s][d] for s in run.SELECTIONS for d in run.DATASETS)
    plan.update(
        vocabulary=VOCAB,
        registered_rows=4,
        teacher_rows=2,
        teacher_positions=5,
        teacher_tensor_bytes=5 * VOCAB * 4,
        target_file_max_bytes=10**8,
        distillation_max_bytes=10**8,
        distillation_target_file_max_bytes=10**8,
        training_updates_per_arm=2,
        training_rows_per_arm=8,
        training_ce_tokens_per_arm=10,
        training_preservation_tokens=5,
        canary_preservation_tokens=5,
        d_rows_per_window={"boolq": 1, "squad": 1},
        canary_d_rows_per_window={"boolq": 1, "squad": 1},
        teacher_device=tdo.device(),
        qualification_cases=run.EXISTING_CASES + 1,
    )
    plan["prepared"] = dict(
        rows_manifest_sha256="0" * 64,
        pairs_sha256=plan_hash([p["sha256"] for p in bundle["pairs"]]),
        distillation_registry_sha256=plan_hash(bundle["registry"]),
        distillation_rows=len(bundle["pairs"]),
        distillation_positions=bank,
        distillation_tensor_bytes=bank * VOCAB * 4,
        training_distillation_positions=sum(positions["d_train"].values()),
        canary_distillation_positions=sum(positions["canary"].values()),
        guard_sha256={"boolq": "c" * 64, "squad": "d" * 64},
        panel_items={"boolq": 3, "squad": 3},
    )
    return plan


def test_registry_is_v23s():
    rows, plan = v22_rows(), tiny_plan(tiny_bundle())
    assert run.registry(rows, SCHEDULE, plan) == v23.registry(rows, SCHEDULE, plan)
    registered, eligible = run.registry(rows, SCHEDULE, plan)
    assert [r["key"] for r in registered] == ["p0", "p1", "w0", "w1"] and eligible == ["p0", "p1"]
    plan["teacher_positions"] = 6
    with pytest.raises(ValueError, match="Frozen target census"):
        run.registry(rows, SCHEDULE, plan)


# -- windows ---------------------------------------------------------------------------


def test_windows_extend_the_frozen_windows():
    bundle = tiny_bundle()
    plan, rows = tiny_plan(bundle), v22_rows()
    result = run.windows(SCHEDULE, bundle, plan, rows)
    train_b = [k + ":student" for k in bundle["keys"]["d_train"]["boolq"]]
    train_s = [k + ":student" for k in bundle["keys"]["d_train"]["squad"]]
    assert result["training"] == [
        ["p0", "w0", train_b[0], train_s[0]],
        ["w1", "p1", train_b[1], train_s[1]],
    ]
    canary_b = [k + ":student" for k in bundle["keys"]["canary"]["boolq"]]
    canary_s = [k + ":student" for k in bundle["keys"]["canary"]["squad"]]
    assert result["canary"] == [
        ["p1", "w0", canary_b[0], canary_s[0]],
        ["w1", "p0", canary_b[1], canary_s[1]],
    ]
    used = {k for stream in result.values() for w in stream for k in w}
    assert not used & {k + ":student" for d in run.DATASETS for k in bundle["keys"]["d_dev"][d]}
    assert not used & {p["teacher"]["key"] for p in bundle["pairs"]}
    assert not set(sum(result["training"], [])) & set(canary_b + canary_s)
    lookup = run.rows_lookup(rows, bundle)
    tokens = {k: r["supervised_tokens"] for k, r in lookup.items()}
    d_keys = {p["student"]["key"] for p in bundle["pairs"]}
    exposure = run.phase_b_schedule.exposure(result["training"], tokens, d_keys)
    assert exposure == dict(
        ce_tokens=10,
        d_positions=plan["prepared"]["training_distillation_positions"],
        ce_rows=4,
        d_rows=4,
        windows=2,
    )


def test_real_window_arithmetic():
    plan = committed()
    assert plan["training_rows_per_arm"] == 723 + 32 * (24 + 24) == 2259
    assert plan["training_ce_tokens_per_arm"] == 20860
    assert plan["training_preservation_tokens"] == 16763
    assert plan["canary_updates"] * 1 == 2  # one BoolQ and one SQuAD canary row per window


@pytest.mark.parametrize(
    "damage",
    [
        "collision",
        "dev_in_train",
        "ce_tokens",
        "d_positions",
        "rows",
        "canary_positions",
        "unbalanced",
    ],
)
def test_window_refusals(damage):
    bundle = tiny_bundle()
    plan, rows = tiny_plan(bundle), v22_rows()
    if damage == "collision":
        rows[0] = dict(rows[0], key=bundle["keys"]["d_train"]["boolq"][0] + ":student")
        schedule = copy.deepcopy(SCHEDULE)
        schedule["training"][0][0] = rows[0]["key"]
        schedule["canary"][1][1] = rows[0]["key"]
    else:
        schedule = SCHEDULE
    if damage == "dev_in_train":
        bundle["keys"]["d_train"]["boolq"][1] = bundle["keys"]["d_dev"]["boolq"][0]
    elif damage == "ce_tokens":
        plan["training_ce_tokens_per_arm"] += 1
    elif damage == "d_positions":
        plan["prepared"]["training_distillation_positions"] += 1
    elif damage == "rows":
        plan["training_rows_per_arm"] += 1
    elif damage == "canary_positions":
        plan["prepared"]["canary_distillation_positions"] -= 1
    elif damage == "unbalanced":
        plan["d_rows_per_window"] = {"boolq": 1, "squad": 2}
    with pytest.raises(ValueError):
        run.windows(schedule, bundle, plan, rows)


# -- admission ----------------------------------------------------------------------------


def test_admission_forecasts():
    plan = committed()
    assert (
        {r: run.forecast(plan, r) for r in run.ROLES} == TABLE == plan["admission_forecast_bytes"]
    )
    s = run.snapshots.future_write_bytes
    c = plan["contention_reserve_bytes"]
    assert c == 7 * GIB
    assert TABLE["teacher"] == 2684354560 + 2415919104 + s(28 * GIB, 1) + c
    assert TABLE["canary_A"] == TABLE["canary_B"] == TABLE["arm_B"] == s(28 * GIB, 1) + c
    assert TABLE["replay_B"] == s(28 * GIB, 0) + c == c
    assert TABLE["arm_A"] == s(28 * GIB, 2) + c == (32 + 28 + 7) * GIB
    floor = plan["resources"]["disk_free_gib"] * GIB
    assert TABLE["arm_A"] + floor == 117 * GIB
    assert TABLE["teacher"] + floor == int(93.75 * GIB)
    assert TABLE["replay_B"] + floor == 57 * GIB
    assert plan["admission"]["peak_cuda_reserved_max_bytes"] == 32_749_125_632
    assert plan["admission"]["time_limit_seconds"] == 11520


def test_prepare_refuses_an_unplanned_forecast():
    args = SimpleNamespace(role="arm_A")
    with pytest.raises(ValueError, match="Planned role admission"):
        run.prepare(
            None, args, committed(), SEAL, cut=4, stream="training", forecast=0, objective=None
        )


# -- checks summary -----------------------------------------------------------------------


def timing(cut, step1=9.0, step2=2.1, steps=(100.0, 104.0), rows=6):
    data = []
    for step, seconds, step_seconds in ((1, step1, steps[0]), (2, step2, steps[1])):
        data.append(
            dict(
                step=step,
                rows=[
                    dict(key=f"k{i}", role="ce", row_seconds=seconds, hash_seconds=7.5)
                    for i in range(rows + step - 1)
                ],
                step_seconds=step_seconds,
            )
        )
    return run.timing_summary(cut, data)


def write_role(raw, role, outcome, status=None, updates=None):
    folder = raw / role
    folder.mkdir(parents=True, exist_ok=True)
    ex.write_new(
        folder / "FINISHED.json",
        dict(
            status=status or run.STATUSES[role],
            native_weight_updates=run.UPDATES[role] if updates is None else updates,
            outcome=outcome,
        ),
    )
    return folder


def checks_receipts(raw, plan, *, row_s=2.1, peaks=None, bitwise=True, exact=True, skip=()):
    prepared = plan["prepared"]
    peaks = peaks or {}
    write_role(
        raw,
        "teacher",
        dict(
            native_weight_updates=0,
            teacher_rows=plan["teacher_rows"],
            target_positions=plan["teacher_positions"],
            distillation_rows=prepared["distillation_rows"],
            distillation_positions=prepared["distillation_positions"],
            sentinels_bitwise=bitwise,
        ),
    )
    for role in ("canary_A", "canary_B"):
        cut = plan["arms"][run.ARM[role]]["cut"]
        folder = write_role(
            raw,
            role,
            dict(
                cut=cut,
                preservation_tokens_seen=plan["canary_preservation_tokens"],
                distillation_tokens_seen=prepared["canary_distillation_positions"],
                checkpoints=int(role == "canary_B"),
                peak_cuda_reserved_bytes=peaks.get(role, 32_375_832_576),
            ),
        )
        if role not in skip:
            ex.write_new(folder / "TIMING.json", timing(cut, step2=row_s))
    folder = write_role(
        raw,
        "replay_B",
        dict(exact_replay=exact, peak_cuda_reserved_bytes=peaks.get("replay_B", 30 * GIB)),
    )
    ex.write_new(folder / "REPLAY.json", dict(exact=exact, state_sha256="f" * 64))


def test_checks_summary_passes_at_v23_rates(filled, tmp_path):
    checks_receipts(tmp_path, filled)
    result = run.checks_summary(tmp_path, filled)
    for cut in ("4", "8"):
        assert result["time"][cut]["row_s"] == pytest.approx(2.1)  # step 2 only, no hash
        assert result["time"][cut]["step_s"] == 104.0
        assert result["time"][cut]["forecast_seconds"] == pytest.approx(2259 * 2.1 + 32 * 104 + 600)
        assert result["time"][cut]["forecast_seconds"] < 8700
    assert result["memory"] == {"4": 32_375_832_576, "8": 32_375_832_576}
    assert result["replay_exact"] is True and result["native_weight_updates"] == 5


@pytest.mark.parametrize(
    "damage",
    [
        dict(row_s=3.9),
        dict(peaks={"canary_A": 32_749_125_633}),
        dict(peaks={"canary_B": 32_749_125_633}),
        dict(peaks={"replay_B": 32_749_125_633}),
        dict(bitwise=False),
        dict(exact=False),
    ],
    ids=str,
)
def test_checks_summary_fails_closed(filled, tmp_path, damage):
    checks_receipts(tmp_path, filled, **damage)
    with pytest.raises(ValueError):
        run.checks_summary(tmp_path, filled)


@pytest.mark.parametrize("role", ["canary_A", "canary_B"])
def test_checks_summary_needs_every_timing(filled, tmp_path, role):
    checks_receipts(tmp_path, filled, skip=(role,))
    with pytest.raises(FileNotFoundError):
        run.checks_summary(tmp_path, filled)


@pytest.mark.parametrize("damage", ["row_s", "cut", "hash", "status", "updates"])
def test_checks_summary_recomputes_timing_and_statuses(filled, tmp_path, damage):
    checks_receipts(tmp_path, filled)
    path = tmp_path / "canary_B" / "TIMING.json"
    value = ex.read(path)
    if damage == "row_s":
        value["row_s"] = 1.0
    elif damage == "cut":
        value["cut"] = 4
    elif damage == "hash":
        value["row_s"] = value["row_s"] + 7.5  # including the canary-only gradient hash
    if damage in ("row_s", "cut", "hash"):
        path.unlink()
        ex.write_new(path, value)
    else:
        end = ex.read(tmp_path / "canary_A" / "FINISHED.json")
        if damage == "status":
            end["status"] = "INCOMPLETE_NO_RETRY"
        else:
            end["native_weight_updates"] = 3
        (tmp_path / "canary_A" / "FINISHED.json").write_text(json.dumps(end))
    with pytest.raises(ValueError):
        run.checks_summary(tmp_path, filled)


def test_timing_uses_warm_step_two_without_the_hash():
    value = timing(8, step1=11.5, step2=2.0, steps=(120.0, 101.0))
    assert value["row_s"] == value["step2_row_mean"] == 2.0
    assert value["step1_row_mean"] == 11.5 and value["step_s"] == 120.0
    replay_only = run.timing_summary(8, value["steps"][1:])
    assert replay_only["row_s"] == 2.0 and replay_only["step1_row_mean"] is None
    with pytest.raises(ValueError, match="Warm step-2"):
        run.timing_summary(8, value["steps"][:1])


# -- canary retirement ----------------------------------------------------------------------


def retirement_fixture(tmp_path):
    raw, ckpt = tmp_path / "out" / "raw", tmp_path / "out" / "checkpoints"
    (raw / "canary_B").mkdir(parents=True)
    (raw / "replay_B").mkdir()
    (tmp_path / "out" / "checks").mkdir()
    ckpt.mkdir()
    receipt = dict(path="canary_B_step1.pt", bytes=29_000_000_000, sha256="9" * 64)
    ex.write_new(raw / "canary_B" / "CHECKPOINT_canary_B_step1.pt.json", receipt)
    ex.write_new(raw / "replay_B" / "REPLAY.json", dict(exact=True, state_sha256="8" * 64))
    ex.write_new(tmp_path / "out" / "checks" / "FINISHED.json", dict(status=run.CHECKS_PASS))
    value = dict(
        status="SPENT_CANARY_RETIRED_AFTER_EXACT_REPLAY",
        source_commit=SEAL["source_commit"],
        checkpoint=receipt,
        path=str(ckpt / "canary_B_step1.pt"),
        files_deleted=1,
        replay_receipt_sha256=ex.digest(raw / "replay_B" / "REPLAY.json"),
        checks_finished_sha256=ex.digest(tmp_path / "out" / "checks" / "FINISHED.json"),
        ledger_sha256="7" * 64,
        published_ledger_commit="6" * 40,
    )
    return raw, ckpt, value


def write_retirement(raw, value):
    path = raw.parent / "CANARY_RETIREMENT.json"
    path.write_text(json.dumps(value))
    return path


def test_exact_retirement_passes(tmp_path):
    raw, ckpt, value = retirement_fixture(tmp_path)
    path = write_retirement(raw, value)
    assert run.validate_retirement(raw, ckpt, SEAL, committed()) == dict(
        path=str(path), sha256=ex.digest(path)
    )


@pytest.mark.parametrize("key", sorted(run.RETIREMENT_KEYS))
@pytest.mark.parametrize("change", ["remove", "alter"])
def test_retirement_refuses_any_changed_key(tmp_path, key, change):
    raw, ckpt, value = retirement_fixture(tmp_path)
    if change == "remove":
        del value[key]
    elif isinstance(value[key], dict):
        value[key] = dict(value[key], bytes=1)
    elif isinstance(value[key], int):
        value[key] = 2
    else:
        value[key] = value[key][:-1]  # also no longer a 64- or 40-hex ledger identity
    write_retirement(raw, value)
    with pytest.raises(ValueError):
        run.validate_retirement(raw, ckpt, SEAL, committed())


def test_retirement_refuses_extra_key_live_canary_and_inexact_replay(tmp_path):
    raw, ckpt, value = retirement_fixture(tmp_path)
    write_retirement(raw, dict(value, note="extra"))
    with pytest.raises(ValueError, match="Retirement fields"):
        run.validate_retirement(raw, ckpt, SEAL, committed())
    write_retirement(raw, value)
    (ckpt / "canary_B_step1.pt").write_bytes(b"spent")
    with pytest.raises(ValueError, match="No concurrent spent canary"):
        run.validate_retirement(raw, ckpt, SEAL, committed())
    (ckpt / "canary_B_step1.pt").unlink()
    (tmp_path / "out" / "checks" / "FINISHED.json").write_text("{}")
    with pytest.raises(ValueError, match="Exact spent-canary retirement"):
        run.validate_retirement(raw, ckpt, SEAL, committed())


# -- the two gated phases, with a fake role process ------------------------------------------

FAKE_ROLE = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[4])
from latent_workspace import execution as ex
role, out, seal = sys.argv[1], Path(sys.argv[2]), ex.read(sys.argv[3])
out.mkdir()
ex.write_new(out / "STARTED.json", dict(role=role, seal=seal))
ex.write_new(out / "BODY.json", dict(role=role))
if role == "replay_B":
    ex.write_new(out / "REPLAY.json", dict(exact=True))
if role == "canary_B":
    ex.write_new(out / "CHECKPOINT_canary_B_step1.pt.json", dict(bytes=1, sha256="9" * 64))
fail = Path(sys.argv[5]).exists() and Path(sys.argv[5]).read_text() == role
status = "INCOMPLETE_NO_RETRY" if fail else "V26_PHASE_B_" + role.upper() + "_COMPLETE"
ex.write_new(out / "FINISHED.json", dict(status=status, files=ex.manifest(out)))
raise SystemExit(int(fail))
"""


@pytest.fixture
def dispatcher(tmp_path, monkeypatch):
    plan = committed()
    seal_path = tmp_path / "SOURCE_SEAL.json"
    seal_path.write_text(json.dumps(SEAL))
    script = tmp_path / "fake_role.py"
    script.write_text(FAKE_ROLE)
    failing = tmp_path / "FAIL_ROLE"
    source = SimpleNamespace(verify=lambda *a: None)
    host = SimpleNamespace(identity=lambda: SEAL)
    monkeypatch.setattr(run.RUN, "preflight", lambda args: (source, host, SEAL, {}, plan))
    monkeypatch.setattr(run.RUN, "qualification", lambda *a: {"cpu": {}, "cuda": {}})
    monkeypatch.setattr(
        run.RUN,
        "role_command",
        lambda args, role: [
            sys.executable,
            str(script),
            role,
            str(args.output / role),
            str(seal_path),
            str(run.ROOT / "src"),
            str(failing),
        ],
    )
    summaries = []
    monkeypatch.setattr(run, "checks_summary", lambda raw, plan: summaries.append("checks") or {})
    monkeypatch.setattr(run, "summary", lambda raw, plan: summaries.append("training") or {})
    out = tmp_path / "out"

    def args(command):
        return SimpleNamespace(
            seal=seal_path,
            output=out / "raw",
            checkpoints=out / "checkpoints",
            qualification=out / "qualification",
            command=command,
        )

    def retire():
        raw = out / "raw"
        value = dict(
            status="SPENT_CANARY_RETIRED_AFTER_EXACT_REPLAY",
            source_commit=SEAL["source_commit"],
            checkpoint=ex.read(raw / "canary_B" / "CHECKPOINT_canary_B_step1.pt.json"),
            path=str((out / "checkpoints" / "canary_B_step1.pt").resolve()),
            files_deleted=1,
            replay_receipt_sha256=ex.digest(raw / "replay_B" / "REPLAY.json"),
            checks_finished_sha256=ex.digest(out / "checks" / "FINISHED.json"),
            ledger_sha256="7" * 64,
            published_ledger_commit="6" * 40,
        )
        write_retirement(raw, value)

    return SimpleNamespace(
        args=args, out=out, retire=retire, failing=failing, summaries=summaries, plan=plan
    )


def test_checks_then_gate_then_training(dispatcher):
    d = dispatcher
    assert run.phase(d.args("dispatch-checks"), training=False) == 0
    checks = ex.read(d.out / "checks" / "FINISHED.json")
    assert checks["status"] == run.CHECKS_PASS
    assert checks["completed_roles"] == list(run.CHECKS_ROLES)
    assert checks["native_weight_updates"] == 5
    assert not (d.out / "raw" / "FINISHED.json").exists()
    with pytest.raises(FileNotFoundError):  # no retirement yet
        run.phase(d.args("dispatch-training"), training=True)
    assert not (d.out / "training").exists()
    d.retire()
    assert run.phase(d.args("dispatch-training"), training=True) == 0
    terminal = ex.read(d.out / "raw" / "FINISHED.json")
    assert terminal["status"] == run.PASS and terminal["native_weight_updates"] == 69
    assert terminal["completed_roles"] == list(run.ROLES)
    assert d.summaries == ["checks", "training"]
    for training in (False, True):
        with pytest.raises(ValueError, match="Exclusive phase"):
            run.phase(d.args("dispatch"), training=training)


@pytest.mark.parametrize("damage", ["status", "role_manifest", "files", "seal", "roles"])
def test_training_gate_refusals(dispatcher, damage):
    d = dispatcher
    assert run.phase(d.args("dispatch-checks"), training=False) == 0
    d.retire()
    finished = d.out / "checks" / "FINISHED.json"
    end = ex.read(finished)
    if damage == "status":
        end["status"] = run.PASS
    elif damage == "files":
        end["files"] = {}
    elif damage == "roles":
        end["completed_roles"] = list(run.CHECKS_ROLES[:3])
    elif damage == "seal":
        start = ex.read(d.out / "checks" / "STARTED.json")
        start["seal"] = dict(SEAL, source_commit="2" * 40)
        (d.out / "checks" / "STARTED.json").write_text(json.dumps(start))
    if damage == "role_manifest":
        (d.out / "raw" / "teacher" / "ADDED.json").write_text("{}")
    elif damage != "seal":
        finished.write_text(json.dumps(end))
    with pytest.raises(ValueError):
        run.phase(d.args("dispatch-training"), training=True)
    assert not (d.out / "training").exists() and not (d.out / "raw" / "FINISHED.json").exists()


def test_training_needs_checks_and_checks_need_fresh_destinations(dispatcher):
    d = dispatcher
    with pytest.raises(FileNotFoundError):
        run.phase(d.args("dispatch-training"), training=True)
    (d.out / "raw").mkdir(parents=True)
    with pytest.raises(ValueError, match="Fresh trial only"):
        run.phase(d.args("dispatch-checks"), training=False)
    (d.out / "raw").rmdir()
    (d.out / "checkpoints").mkdir(parents=True)
    with pytest.raises(ValueError, match="Fresh trial only"):
        run.phase(d.args("dispatch-checks"), training=False)


def test_a_failed_check_role_stops_and_writes_the_terminal(dispatcher):
    d = dispatcher
    d.failing.write_text("canary_B")
    assert run.phase(d.args("dispatch-checks"), training=False) == 1
    checks = ex.read(d.out / "checks" / "FINISHED.json")
    assert checks["status"] == ex.INCOMPLETE and checks["completed_roles"] == [
        "teacher",
        "canary_A",
    ]
    assert "stop without retry" in checks["error"]
    terminal = ex.read(d.out / "raw" / "FINISHED.json")
    assert terminal["status"] == ex.INCOMPLETE and terminal["native_weight_updates"] is None
    assert not (d.out / "raw" / "replay_B").exists()
    assert d.summaries == []


def test_a_layout_outside_raw_is_refused(dispatcher):
    d = dispatcher
    args = d.args("dispatch-checks")
    args.output = d.out / "results"
    with pytest.raises(ValueError, match="Fixed layout"):
        run.phase(args, training=False)


def test_plain_dispatch_is_refused():
    for argv in (["dispatch", "--seal", "s"], ["run-role", "--role", "teacher", "dispatch"]):
        with pytest.raises(ValueError, match="gated dispatch"):
            run.main(argv)


# -- the v3 helpers on tiny hosts ----------------------------------------------------------


def snapshot_plan():
    return dict(
        checkpoint_names=committed()["checkpoint_names"],
        checkpoint_max_bytes=28 * GIB,
        snapshot_host_extra_bytes=32 * GIB,
        resources=dict(host_abort_available_gib=24, disk_free_gib=50),
    )


def rows():
    return list(tdo.ROWS.values())


def receipts(folder):
    return {
        p.name: p.read_bytes()
        for p in sorted(folder.iterdir())
        if p.name.startswith("step") and p.suffix == ".json"
    }


@pytest.mark.parametrize("cut", [4, 8])
def test_update_receipts_equal_common_update(tmp_path, cut):
    left = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=cut)
    right = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=cut)
    a, b = tmp_path / "runner", tmp_path / "common"
    a.mkdir()
    b.mkdir()
    timed = []
    for step, keys in enumerate((tdo.WINDOW, tdo.OTHER), 1):
        mine = run.update(
            left.owner, rows(), keys, no_guard, a, step, after_spill=run.boundary, timing=timed
        )
        theirs = run.common.update(
            right.owner, rows(), keys, no_guard, b, step, after_spill=run.boundary
        )
        assert ex.canonical(mine) == ex.canonical(theirs)
    assert receipts(a) == receipts(b) and len(receipts(a)) == 2 + len(tdo.WINDOW) + len(tdo.OTHER)
    assert all(b"seconds" not in value for value in receipts(a).values())
    assert [t["step"] for t in timed] == [1, 2]
    assert [r["key"] for r in timed[0]["rows"]] == tdo.WINDOW
    assert {r["role"] for r in timed[0]["rows"]} == {"ce", "distillation"}
    assert all(r["row_seconds"] >= 0 and r["hash_seconds"] >= 0 for t in timed for r in t["rows"])
    assert run.timing_summary(cut, timed)["row_s"] == pytest.approx(
        sum(r["row_seconds"] for r in timed[1]["rows"]) / len(tdo.OTHER)
    )


@pytest.mark.parametrize("cut", [4, 8])
def test_checkpoint_restore_with_both_banks_redoes_step_two(tmp_path, cut):
    s = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=cut)
    canary, ckpt, replayed = tmp_path / "canary", tmp_path / "ckpt", tmp_path / "replay"
    for folder in (canary, ckpt, replayed):
        folder.mkdir()
    args = SimpleNamespace(output=canary, checkpoints=ckpt)
    timed = []
    run.update(
        s.owner, rows(), tdo.WINDOW, no_guard, canary, 1, after_spill=run.boundary, timing=timed
    )
    saved = run.checkpoint(s.owner, core(), args, snapshot_plan(), no_guard, "canary_B_step1.pt")
    assert saved["bytes"] == (ckpt / "canary_B_step1.pt").stat().st_size
    assert ex.read(canary / "DISTILLATION_canary_B_step1.pt.json") == dict(
        tokens_seen=tdo.ND, history=[[list(r) for r in tdo.declared(["d/0", "d/1", "d/2"])]]
    )
    assert ex.read(canary / "PRESERVATION_canary_B_step1.pt.json")["tokens_seen"] == tdo.NP
    expected = run.update(
        s.owner, rows(), tdo.OTHER, no_guard, canary, 2, after_spill=run.boundary, timing=timed
    )
    payload = run.snapshots.payload_sha(s.owner, core(), snapshot_plan(), no_guard)
    fresh = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=cut)
    owner = run.restore(
        fresh.owner.graph,
        fresh.owner.config,
        fresh.contract,
        core(),
        SimpleNamespace(output=replayed, checkpoints=ckpt),
        snapshot_plan(),
        no_guard,
        canary,
        "canary_B_step1.pt",
        P=fresh.P,
        D=fresh.D,
    )
    assert ex.read(replayed / "RESTORE.json")["exact"] is True
    assert (replayed / "CACHE_restore.json").is_file()
    actual = run.update(
        owner, rows(), tdo.OTHER, no_guard, replayed, 2, after_spill=run.boundary, timing=[]
    )
    run.common.exact(actual, expected, "tiny v3 replay")
    assert run.snapshots.payload_sha(owner, core(), snapshot_plan(), no_guard) == payload


def test_restore_refuses_a_changed_d_cursor_receipt(tmp_path):
    s = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=8)
    canary, ckpt, replayed = tmp_path / "canary", tmp_path / "ckpt", tmp_path / "replay"
    for folder in (canary, ckpt, replayed):
        folder.mkdir()
    run.update(s.owner, rows(), tdo.WINDOW, no_guard, canary, 1, timing=[])
    args = SimpleNamespace(output=canary, checkpoints=ckpt)
    run.checkpoint(s.owner, core(), args, snapshot_plan(), no_guard, "canary_B_step1.pt")
    path = canary / "DISTILLATION_canary_B_step1.pt.json"
    path.write_text(json.dumps(dict(tokens_seen=tdo.ND + 1, history=[])))
    fresh = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=8)
    with pytest.raises(ValueError, match="D cursor"):
        run.restore(
            fresh.owner.graph,
            fresh.owner.config,
            fresh.contract,
            core(),
            SimpleNamespace(output=replayed, checkpoints=ckpt),
            snapshot_plan(),
            no_guard,
            canary,
            "canary_B_step1.pt",
            P=fresh.P,
            D=fresh.D,
        )


def test_assert_cursor_excludes_d_rows_where_v22s_did_not(tmp_path):
    s = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=4)
    windows = [tdo.WINDOW, tdo.OTHER]
    for step, keys in enumerate(windows, 1):
        run.update(s.owner, rows(), keys, no_guard, tmp_path, step, timing=[])
    d_keys, p_keys = {"d/0", "d/1", "d/2"}, set(tdo.P_KEYS)
    run.assert_cursor(s.owner, tdo.ROWS, windows, 2, d_keys, p_keys)
    assert s.owner.tokens_seen == 2 * tdo.N
    assert s.owner.preservation_tokens_seen == 2 * tdo.NP
    assert s.owner.distillation_tokens_seen == tdo.ND + 7
    with pytest.raises(ValueError, match="Resume token cursor"):
        run.previous.assert_cursor(s.owner, rows(), windows, 2)  # V22's v1/v2 cursor
    with pytest.raises(ValueError):
        run.assert_cursor(s.owner, tdo.ROWS, windows, 1, d_keys, p_keys)
    s.owner.tokens_seen += tdo.ND  # what V22's cursor would expect: D rows counted as CE
    with pytest.raises(ValueError, match="CE token cursor excludes D rows"):
        run.assert_cursor(s.owner, tdo.ROWS, windows, 2, d_keys, p_keys)


def kinded():
    kinds = {"d/0": "boolq", "d/1": "squad", "d/2": "squad"}
    return {k: dict(r, kind=kinds.get(k, "ce")) for k, r in tdo.ROWS.items()}


def test_evaluate_distillation_restores_rng_and_refuses_unregistered_keys(tmp_path):
    s = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=8)
    graph, keys = s.owner.graph, ["d/0", "d/1", "d/2"]
    before = tree_hash(rng_state())
    native = tree_hash(graph.model.state_dict())
    result = run.evaluate_distillation(graph, kinded(), keys, s.D, no_guard, tmp_path / "D.json")
    assert tree_hash(rng_state()) == before and tree_hash(graph.model.state_dict()) == native
    assert ex.read(tmp_path / "D.json") == json.loads(json.dumps(result))
    assert [r["position_types"] for r in result["rows"]] == [
        ["verdict", "eos"],
        ["span", "span", "eos"],
        ["span", "span", "span", "eos"],
    ]
    assert result["cut"] == 8 and result["interpretation"] == "D_DEV_KL_ONLY_NOT_QUALITY"
    with torch.no_grad():
        for row in result["rows"]:
            data = tdo.tt.batch(tdo.ROWS[row["key"]], tdo.device())
            total = float(s.D.kl_sum(row["key"], graph(**data).logits))
            assert row["kl_sum"] == pytest.approx(total, rel=1e-5, abs=1e-7)
    assert result["positions_by_kind_position"] == {
        "boolq/eos": 1,
        "boolq/verdict": 1,
        "squad/eos": 2,
        "squad/span": 5,
    }
    for key in ("a", "w", "unknown"):
        with pytest.raises(ValueError, match="Unregistered D-dev key"):
            run.evaluate_distillation(graph, kinded(), [key], s.D, no_guard, None)
    assert tree_hash(rng_state()) == before


def test_execution_records_differ_only_in_the_boundary(tmp_path):
    records = [
        run.execution_record(tdo.setup(tmp_path / "banks", layers=LAYERS, cut=c).owner, c)
        for c in (4, 8)
    ]
    a, b = records
    assert a["sha256_without_boundary"] == b["sha256_without_boundary"]
    assert a["sha256"] != b["sha256"]
    assert (a["boundary"]["boundary_layer"], b["boundary"]["boundary_layer"]) == (4, 8)
    assert {k: v for k, v in a["boundary"].items() if k != "boundary_layer"} == {
        k: v for k, v in b["boundary"].items() if k != "boundary_layer"
    }


def test_topk_mass_is_a_probability_mass(tmp_path):
    s = tdo.setup(tmp_path / "banks", layers=LAYERS, cut=4)
    result = run.topk_mass(s.D, kinded(), ks=(1, 16, 64))
    assert [r["key"] for r in result["rows"]] == list(s.D.keys())
    for row in result["rows"]:
        low, mid, high = (row["mass"][k] for k in ("1", "16", "64"))
        assert all(0 < x <= y <= z <= 1 + 1e-5 for x, y, z in zip(low, mid, high, strict=True))
        assert high == pytest.approx([1.0] * len(high), abs=1e-5)  # 64 > the 43-token vocabulary


def test_teacher_requires_every_sentinel_bitwise():
    good = [dict(key=f"k{i}", bitwise_log_probabilities=True) for i in range(3)]
    run.require_bitwise(good, 3, "P")
    for bad in (good[:2], [*good[:2], dict(key="k2", bitwise_log_probabilities=False)]):
        with pytest.raises(ValueError, match="must be bitwise"):
            run.require_bitwise(bad, 3, "P")


def test_v23_diagnostics_read_only_their_pinned_receipts(tmp_path):
    plan = committed()
    receipt = ex.read(run.ROOT / run.V23_TEACHER["path"])
    same = run.p_bank_comparison(receipt, plan)
    assert same["body_sha256_equal"] and same["rows_equal"] and same["tensor_bytes_equal"]
    ex.write_new(tmp_path / "step1.json", ex.read(run.ROOT / run.V23_CANARY["path"]))
    diagnostic = run.canary_diagnostic(tmp_path, plan)
    assert diagnostic["compared"] == 0  # V23's rows carry no v3 role; nothing is compared
    for field, call in (
        ("v23_teacher_reference", lambda p: run.p_bank_comparison(receipt, p)),
        ("v23_canary_reference", lambda p: run.canary_diagnostic(tmp_path, p)),
    ):
        changed = copy.deepcopy(plan)
        changed[field]["sha256"] = "0" * 64
        with pytest.raises(ValueError, match="V23"):
            call(changed)


# -- the world gradient share (the frozen criterion's WORLD_DOMINANCE input) -----------------------


def test_world_gradient_share_is_frozen_with_the_plan(filled):
    """One formula, sealed before training: the readout never chooses it with receipts in view."""
    assert committed()["world_gradient_share"] == run.WORLD_GRADIENT_SHARE
    run.validate(filled)
    for text in ("squared", "all 2,259 training rows", "kl_sum null", "math.fsum"):
        assert text in run.WORLD_GRADIENT_SHARE
    assert run.GRADIENT_ROLES == ("world", "preservation", "distillation")


def receipt(key, role, norm, tokens, kl_sum=None):
    """The fields of a v3 row receipt that the share reads (test_distillation_owner pins all)."""
    return dict(key=key, role=role, kl_sum=kl_sum, native_grad_l2=norm, tokens=tokens)


def test_gradient_shares_formula():
    rows = [
        receipt("w0", "ce", 3.0, 2),
        receipt("w1", "ce", 4.0, 3),
        receipt("p0", "ce", 1.0, 5, kl_sum=0.5),
        receipt("d0", "distillation", 2.0, 2),
        receipt("d1", "distillation", 1.0, 3),
    ]
    result = run.gradient_shares(rows)
    assert result["world_gradient_share"] == 25 / 31  # (9 + 16) / (9 + 16 + 1 + 4 + 1)
    assert result["shares"] == {"world": 25 / 31, "preservation": 1 / 31, "distillation": 5 / 31}
    assert result["squared_norm_sums"] == {"world": 25.0, "preservation": 1.0, "distillation": 5.0}
    assert result["rows"] == {"world": 2, "preservation": 1, "distillation": 2}
    assert result["tokens"] == {"world": 5, "preservation": 5, "distillation": 5}
    assert run.gradient_shares(rows[::-1]) == result  # math.fsum: order-free
    assert type(result["world_gradient_share"]) is float
    # Not the norm sum (7 / 11) nor the CE-only share (25 / 26), which can sit on either side
    # of the criterion's 2x ratio for the same receipts.
    assert result["world_gradient_share"] not in (7 / 11, 25 / 26)


@pytest.mark.parametrize("damage", ["role", "nan", "inf", "negative", "int", "zero", "empty"])
def test_gradient_shares_refusals(damage):
    rows = [receipt("w0", "ce", 3.0, 2), receipt("d0", "distillation", 2.0, 2)]
    if damage == "role":
        rows[1]["role"] = "kl"
    elif damage in ("nan", "inf", "negative", "int"):
        rows[0]["native_grad_l2"] = dict(nan=math.nan, inf=math.inf, negative=-1.0, int=3)[damage]
    elif damage == "zero":
        rows = [receipt("w0", "ce", 0.0, 2)]
    else:
        rows = []
    with pytest.raises(ValueError):
        run.gradient_shares(rows)


# -- training summary --------------------------------------------------------------------------

WORLD_NORMS = {"arm_A": 2.0, "arm_B": 3.0}


def spread(total, count):
    """``count`` positive integers summing to ``total``."""
    return [total // count + (i < total % count) for i in range(count)]


def census_windows(plan, world_norm):
    """An arm's 32 windows of v3 row receipts with the plan's census: V22's 636 world rows
    (no P term, norm ``world_norm``), its 87 P-eligible rows and the 1,536 D rows (norm 1)."""
    steps, per = plan["training_updates_per_arm"], plan["d_rows_per_window"]
    d_count = steps * (per["boolq"] + per["squad"])
    world_tokens = plan["training_ce_tokens_per_arm"] - plan["training_preservation_tokens"]
    ce = [receipt(f"w{i}", "ce", world_norm, n) for i, n in enumerate(spread(world_tokens, 636))]
    ce += [
        receipt(f"p{i}", "ce", 1.0, n, kl_sum=0.5)
        for i, n in enumerate(spread(plan["training_preservation_tokens"], 87))
    ]
    d = [
        receipt(f"d{i}", "distillation", 1.0, n)
        for i, n in enumerate(spread(plan["prepared"]["training_distillation_positions"], d_count))
    ]
    assert len(ce) + len(d) == plan["training_rows_per_arm"] == 2259
    windows, start, per_window = [], 0, len(d) // steps
    for i, count in enumerate(spread(len(ce), steps)):
        windows.append(ce[start : start + count] + d[i * per_window : (i + 1) * per_window])
        start += count
    return windows


def training_receipts(raw, plan, **damage):
    checks_receipts(raw, plan)
    prepared = plan["prepared"]
    for role in run.TRAINING_ROLES:
        arm = plan["arms"][run.ARM[role]]
        outcome = dict(
            training_tokens_seen=plan["training_ce_tokens_per_arm"],
            preservation_tokens_seen=plan["training_preservation_tokens"],
            distillation_tokens_seen=prepared["training_distillation_positions"],
            backward_rows=plan["training_rows_per_arm"],
            checkpoints=1,
            cut=arm["cut"],
            dev_without_memory=["dv0"],
        )
        if role == "arm_B" and damage.get("exposure"):
            outcome["distillation_tokens_seen"] -= 1
        folder = write_role(raw, role, outcome)
        state = dict(history=[[["p0", 3]]], native="n")
        ex.write_new(folder / f"STATE_{arm['checkpoint']}.json", state)
        initial = dict(native="n", masters="m", rng="r", execution=f"e{arm['cut']}")
        if role == "arm_B" and damage.get("initial"):
            initial["masters"] = "other"
        ex.write_new(folder / "INITIAL.json", initial)
        layer = 4 if role == "arm_B" and damage.get("boundary") else arm["cut"]
        ex.write_new(
            folder / "EXECUTION.json",
            dict(
                cut=arm["cut"],
                boundary=dict(boundary_layer=layer, layer_count=32),
                sha256=f"{layer:064d}",
                sha256_without_boundary="5" * 64,
            ),
        )
        loss = 2.5 if role == "arm_B" and damage.get("dev") else 1.5
        ex.write_new(
            folder / "DEV_BASE.json",
            dict(
                rows=[
                    dict(key="dv0", bucket="prose", loss_sum=loss, supervised_tokens=2),
                    dict(key="dv1", bucket="world/affected", loss_sum=float(arm["cut"])),
                ]
            ),
        )
        windows = census_windows(plan, WORLD_NORMS[role])
        if role == "arm_B" and damage.get("census"):
            windows[0][0]["kl_sum"] = 0.5  # a world row carrying a P term
        for step, rows_ in enumerate(windows, 1):
            ex.write_new(folder / f"step{step}.json", dict(rows=rows_, update={}, state={}))


def test_training_summary(filled, tmp_path):
    training_receipts(tmp_path, filled)
    result = run.summary(tmp_path, filled)
    assert result["native_weight_updates"] == 69 == sum(run.UPDATES.values())
    assert result["training_updates"] == 64 and result["retained_checkpoints"] == 2
    assert result["engineering_updates"] == 4 and result["replay_updates"] == 1
    assert result["arms"] == {"A": {"cut": 4}, "B": {"cut": 8}}
    assert (result["winner"], result["non_regression"], result["old_expression_gate"]) == (
        "none",
        "NOT_ESTABLISHED",
        "FAIL",
    )
    # 636 world rows at norm 2 (A) or 3 (B) against 87 + 1,536 other rows at norm 1.
    assert result["world_gradient_share"] == {"A": 2544 / 4167, "B": 5724 / 7347}
    shares = result["gradient_shares"]
    for arm in ("A", "B"):
        assert shares[arm]["rows"] == {"world": 636, "preservation": 87, "distillation": 1536}
        assert shares[arm]["tokens"] == {
            "world": 20860 - 16763,
            "preservation": 16763,
            "distillation": filled["prepared"]["training_distillation_positions"],
        }
        assert shares[arm]["world_gradient_share"] == result["world_gradient_share"][arm]
    assert shares["B"]["shares"]["distillation"] == 1536 / 7347


@pytest.mark.parametrize("damage", ["initial", "boundary", "exposure", "dev", "census"])
def test_training_summary_refusals(filled, tmp_path, damage):
    training_receipts(tmp_path, filled, **{damage: True})
    with pytest.raises(ValueError):
        run.summary(tmp_path, filled)


def test_training_summary_reads_every_step_receipt(filled, tmp_path):
    training_receipts(tmp_path, filled)
    (tmp_path / "arm_B" / "step32.json").unlink()
    with pytest.raises(FileNotFoundError):
        run.summary(tmp_path, filled)


# -- all six role bodies end to end on a tiny host ------------------------------------------------


def tiny_prepare(tiny_root):
    def prepare(core_, args, plan, seal, *, cut, stream, forecast, objective, data=None):
        assert forecast == run.forecast(plan, args.role)
        host = tdo.host(LAYERS, torch.float32)
        base = tree_hash(host.state_dict())
        host.requires_grad_(True).train()
        host.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
        graph = NativeMemoryCausalLM(host, cut=cut)
        torch.manual_seed(47)
        contract = dict(
            source_commit=seal["source_commit"],
            original_base_sha256=base,
            data_sha256=plan_hash(
                {"rows_manifest_sha256": plan["prepared"]["rows_manifest_sha256"], "stream": stream}
            ),
            objective=objective,
        )
        config = NativeOptimizerConfig(learning_rate=1e-3, weight_decay=0.01, max_grad_norm=0.1)
        ex.write_new(args.output / "CONTEXT.json", dict(cut=cut, stream=stream))
        return graph, config, contract, no_guard, snapshot_plan()

    return prepare


def run_role(raw, role, plan):
    """``SealedRun.run_role`` in miniature: STARTED, the body, FINISHED with its manifest."""
    out = raw / role
    out.mkdir(parents=True)
    ex.write_new(out / "STARTED.json", dict(role=role, seal=SEAL))
    args = SimpleNamespace(role=role, output=out, checkpoints=raw.parent / "checkpoints")
    outcome = run.BODIES[role](core(), args, plan, SEAL)
    result = dict(
        status=run.STATUSES[role],
        role=role,
        outcome=outcome,
        native_weight_updates=outcome["native_weight_updates"],
    )
    result["files"] = ex.manifest(out)
    ex.write_new(out / "FINISHED.json", result)
    return outcome


def test_tiny_end_to_end_role_bodies(tmp_path, monkeypatch):
    bundle = tiny_bundle()
    plan = tiny_plan(bundle)
    v22 = v22_rows()
    base = tree_hash(tdo.host(LAYERS, torch.float32).state_dict())
    monkeypatch.setattr(run, "load_rows", lambda plan: bundle)
    monkeypatch.setattr(run, "load_v22", lambda plan: (v22, SCHEDULE, {"tiny": True}, {}))
    monkeypatch.setattr(run, "original_sha256", lambda plan: base)
    monkeypatch.setattr(run, "prepare", tiny_prepare(tmp_path))
    monkeypatch.setattr(
        run.common,
        "peak",
        lambda: dict(
            peak_cuda_allocated_bytes=0, peak_cuda_reserved_bytes=0, peak_host_rss_bytes=0
        ),
    )
    raw = tmp_path / "out" / "raw"
    (tmp_path / "out" / "checkpoints").mkdir(parents=True)
    prepared = plan["prepared"]

    teacher = run_role(raw, "teacher", plan)
    assert teacher["sentinels_bitwise"] is True and teacher["teacher_rows"] == 2
    assert teacher["distillation_rows"] == len(bundle["pairs"])
    assert teacher["distillation_positions"] == prepared["distillation_positions"]
    assert all(
        s["bitwise_log_probabilities"] for s in ex.read(raw / "teacher/SAME_WEIGHT_SENTINELS.json")
    )
    gap = ex.read(raw / "teacher" / "DISTILLATION_GAP.json")
    assert sorted(map(int, gap["cuts"])) == plan["gap_cuts"]
    assert all(len(v["rows"]) == 2 and v["cut"] == int(c) for c, v in gap["cuts"].items())
    assert ex.read(raw / "teacher" / "DISTILLATION_REGISTRY.json") == bundle["registry"]
    comparison = ex.read(raw / "teacher" / "P_BANK_V23_COMPARISON.json")
    assert comparison["body_sha256_equal"] is False and comparison["rows_equal"] is False
    assert len(ex.read(raw / "teacher" / "TEACHER_TOPK_MASS.json")["rows"]) == len(bundle["pairs"])

    for role in ("canary_A", "canary_B"):
        outcome = run_role(raw, role, plan)
        assert outcome["cut"] == plan["arms"][run.ARM[role]]["cut"]
        assert outcome["preservation_tokens_seen"] == plan["canary_preservation_tokens"]
        assert outcome["distillation_tokens_seen"] == prepared["canary_distillation_positions"]
        assert outcome["backward_rows"] == 8 and outcome["checkpoints"] == int(role == "canary_B")
    assert (tmp_path / "out" / "checkpoints" / "canary_B_step1.pt").is_file()
    assert not (raw / "canary_A" / "STEP2_PAYLOAD.json").exists()
    assert ex.read(raw / "canary_A" / "V23_CANARY_DIAGNOSTIC.json")["compared"] == 0
    a, b = (ex.read(raw / r / "EXECUTION.json") for r in ("canary_A", "canary_B"))
    assert (
        a["sha256_without_boundary"] == b["sha256_without_boundary"] and a["sha256"] != b["sha256"]
    )

    replay = run_role(raw, "replay_B", plan)
    assert replay["exact_replay"] is True and ex.read(raw / "replay_B" / "REPLAY.json")["exact"]
    assert receipts(raw / "replay_B") == {
        k: v for k, v in receipts(raw / "canary_B").items() if k.startswith("step2")
    }

    checks = run.checks_summary(raw, plan)
    assert checks["replay_exact"] and set(checks["time"]) == {"4", "8"}
    assert checks["memory"] == {"4": 0, "8": 0}
    (tmp_path / "out" / "checks").mkdir()
    ex.write_new(tmp_path / "out" / "checks" / "FINISHED.json", dict(status=run.CHECKS_PASS))
    with pytest.raises(FileNotFoundError):  # no retirement yet: no arm may start
        run_role(raw, "arm_A", plan)
    (tmp_path / "out" / "checkpoints" / "canary_B_step1.pt").unlink()
    import shutil

    shutil.rmtree(raw / "arm_A")
    write_retirement(
        raw,
        dict(
            status="SPENT_CANARY_RETIRED_AFTER_EXACT_REPLAY",
            source_commit=SEAL["source_commit"],
            checkpoint=ex.read(raw / "canary_B" / "CHECKPOINT_canary_B_step1.pt.json"),
            path=str(tmp_path / "out" / "checkpoints" / "canary_B_step1.pt"),
            files_deleted=1,
            replay_receipt_sha256=ex.digest(raw / "replay_B" / "REPLAY.json"),
            checks_finished_sha256=ex.digest(tmp_path / "out" / "checks" / "FINISHED.json"),
            ledger_sha256="7" * 64,
            published_ledger_commit="6" * 40,
        ),
    )
    for role in run.TRAINING_ROLES:
        outcome = run_role(raw, role, plan)
        assert outcome["training_tokens_seen"] == 10 and outcome["backward_rows"] == 8
        assert outcome["distillation_tokens_seen"] == prepared["training_distillation_positions"]
        assert outcome["dev_without_memory"] == ["dv0"]
        assert (tmp_path / "out" / "checkpoints" / f"arm_{run.ARM[role]}_step32.pt").is_file()
        step = ex.read(raw / role / "step2.json")
        assert "clip_coefficient" in step["update"] and "accumulated_gradient_sha256" not in str(
            step
        )
    result = run.summary(raw, plan)
    assert result["native_weight_updates"] == 0 + 2 + 2 + 1 + 2 + 2
    assert result["arms"] == {"A": {"cut": 4}, "B": {"cut": 8}}
    dev = [ex.read(raw / r / "DEV_BASE.json")["rows"] for r in run.TRAINING_ROLES]
    assert dev[0][0] == dev[1][0] and dev[0][1] != dev[1][1]  # memory rows read at their own cut
    # The world share from the owner's own receipts: its world rows are V22's world rows.
    world = {r["key"] for r in v22 if r["role"] == "world" and r["split"] == "train"}
    for role in run.TRAINING_ROLES:
        rows_ = [r for n in (1, 2) for r in ex.read(raw / role / f"step{n}.json")["rows"]]
        assert {r["key"] for r in rows_ if run.gradient_role(r) == "world"} == world
        assert world == {"w0", "w1"}
        squares = [r["native_grad_l2"] ** 2 for r in rows_]
        world_squares = [r["native_grad_l2"] ** 2 for r in rows_ if r["key"] in world]
        share = result["world_gradient_share"][run.ARM[role]]
        assert type(share) is float and 0 < share < 1
        assert share == pytest.approx(sum(world_squares) / sum(squares))
        assert result["gradient_shares"][run.ARM[role]]["rows"] == {
            "world": 2,
            "preservation": 2,
            "distillation": 4,
        }


# -- launchers, roles and statuses ---------------------------------------------------------------


@pytest.mark.parametrize(
    "name,command", [("checks", "dispatch-checks"), ("training", "dispatch-training")]
)
def test_launchers(name, command):
    plan = committed()
    text = (run.ROOT / f"scripts/launch_v26_phase_b_{name}.sh").read_text()
    assert text.startswith("#!/usr/bin/env bash\n")
    assert "set -euo pipefail" in text and "test ! -e" in text
    assert '[[ "$1" =~ ^[0-9a-f]{40}$ ]]' in text and 'test "$#" -eq 1' in text
    assert 'test "$(git -C "$task_work" rev-parse HEAD)" = "$1"' in text
    assert 'test -z "$(git -C "$task_work" status --porcelain --untracked-files=all)"' in text
    assert f"{command} --seal" in text and run.ENTRY in text
    assert "while" not in text and re.search(r"\brm\b", text) is None
    assert re.search(r"(?<![\w-])dispatch(?![\w-])", text) is None
    assert "task_root=/home/ryospiralarchitect/spiralreality/SpiralReality" in text
    assert plan["worktree"] == run.FURNACE + "/worktrees/latent-v26-phase-b01-20261202"
    assert 'task_work="$task_root/worktrees/latent-v26-phase-b01-20261202"' in text
    assert 'task_out="$task_root/latent-v26-phase-b01-20261202"' in text
    assert plan["output_root"] == run.FURNACE + "/latent-v26-phase-b01-20261202"
    if name == "checks":
        assert 'test -f "$task_work/configs/v26/phase_b_rows_20261202/MANIFEST.json"' in text
        assert text.index("env CUDA_VISIBLE_DEVICES= ") < text.index("qualify --device cpu")
        assert text.index("qualify --device cpu") < text.index("qualify --device cuda")
        assert text.index("qualify --device cuda") < text.index("dispatch-checks")
        assert "prepare-seal" in text and "dispatch-training" not in text
    else:
        for needed in ("checks/FINISHED.json", "CANARY_RETIREMENT.json"):
            assert f'test -f "$task_out/{needed}"' in text
        assert 'test ! -e "$task_out/checkpoints/canary_B_step1.pt"' in text
        assert 'test ! -e "$task_out/training"' in text
        assert "prepare-seal" not in text and "qualify" not in text
        assert "dispatch-checks" not in text


def test_cpu_qualification_uses_the_external_observer():
    """V24 FT02 (v1, the same test list) failed an all-passing CPU qualification: its
    in-process monitor shared subprocess.Popen with test_v22_recovery01's mock. FT03, FT04
    and the V24 readout sample from a separate observer process, which no mock can reach."""
    import qualification_isolation as v1
    import qualification_isolation_v2 as v2

    assert run.IsolatedQualificationMixin is v2.IsolatedQualificationMixin
    assert run.PhaseBRun.qualify is v2.IsolatedQualificationMixin.qualify
    assert run.PhaseBRun.qualification is v2.IsolatedQualificationMixin.qualification
    mro = run.PhaseBRun.__mro__
    assert mro.index(v2.IsolatedQualificationMixin) < mro.index(ex.SealedRun)
    assert v1.IsolatedQualificationMixin not in mro
    assert run.isolate_cli_before_imports is v1.isolate_cli_before_imports
    files = committed()["qualification_test_files"]
    assert files == run.QUALIFICATION_TEST_FILES
    assert files.index("tests/test_qualification_observer.py") == (
        files.index("tests/test_qualification_isolation.py") + 1
    )
    assert "tests/test_v22_recovery01.py" in files  # the mocking test stays qualified


def test_roles_statuses_and_updates():
    assert run.ROLES == ("teacher", "canary_A", "canary_B", "replay_B", "arm_A", "arm_B")
    assert run.CHECKS_ROLES + run.TRAINING_ROLES == run.ROLES
    assert run.STATUSES["replay_B"] == "V26_PHASE_B_REPLAY_B_COMPLETE"
    assert run.PASS == committed()["pass_status"] == "V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY"
    assert run.CHECKS_PASS == committed()["checks_pass_status"]
    assert run.RUN.updates_native and run.RUN.roles == run.ROLES
    assert isinstance(run.RUN, run.IsolatedQualificationMixin)
    assert sum(run.UPDATES.values()) == 69
    assert sum(run.UPDATES[r] for r in run.CHECKS_ROLES) == 5
    assert set(run.BODIES) == set(run.ROLES)
    assert run.ARM == {
        "canary_A": "A",
        "canary_B": "B",
        "replay_B": "B",
        "arm_A": "A",
        "arm_B": "B",
    }
