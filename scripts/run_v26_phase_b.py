#!/usr/bin/env python3
"""V26 Phase B: cut 4 against branch B (cut 8) through native full FT, in two gated phases.

Design: docs/v26/PHASE_B.md. One seal binds the rows bundle, both teacher banks and the
training contract. ``dispatch-checks`` runs the teacher (V23's P bank and the D bank,
every same-weight sentinel bitwise, the per-cut D gap), ``canary_A`` (2 updates at cut
4, no save), ``canary_B`` (2 updates at cut 8, saves step 1) and a fresh-process
``replay_B``, then a fail-closed memory and time summary from the measured canaries.
Training waits for a published checks ledger and a separate retirement of the spent B
canary; ``dispatch-training`` then runs ``arm_A`` and ``arm_B``, 32 updates each from
the pinned original host. Both phases stop at the first failure. No generation,
judge, retry, automatic deletion or release; training completion is not quality.
"""

from __future__ import annotations

import argparse
import copy
import gc
import inspect
import math
import os
import random
import re
import statistics
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from qualification_isolation import isolate_cli_before_imports  # noqa: E402

isolate_cli_before_imports()
import native_snapshot_admission as snapshots  # noqa: E402
import prepare_v26_phase_b_rows as prep  # noqa: E402
import run_native_7b_canary as common  # noqa: E402
import run_v22_full_ft as previous  # noqa: E402
from qualification_isolation_v2 import IsolatedQualificationMixin  # noqa: E402
from run_v22_full_ft_recovery01 import boundary  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402
from latent_workspace import phase_b_schedule  # noqa: E402

ENTRY = "scripts/run_v26_phase_b.py"
PLAN = "configs/v26/PHASE_B_FT_01.json"
SCHEMA = "ltws-v26-phase-b-ft-01"
CHECKS_ROLES = ("teacher", "canary_A", "canary_B", "replay_B")
TRAINING_ROLES = ("arm_A", "arm_B")
ROLES = CHECKS_ROLES + TRAINING_ROLES
STATUSES = {r: f"V26_PHASE_B_{r.upper()}_COMPLETE" for r in ROLES}
PASS = "V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY"
CHECKS_PASS = "V26_PHASE_B_CHECKS_COMPLETE_NOT_TRAINING"
TINY_PASS = "V26_PHASE_B_TINY_PASS_NOT_7B"
ARM = {"canary_A": "A", "canary_B": "B", "replay_B": "B", "arm_A": "A", "arm_B": "B"}
UPDATES = {"teacher": 0, "canary_A": 2, "canary_B": 2, "replay_B": 1, "arm_A": 32, "arm_B": 32}
# Checkpoint files a role's admission must still leave room for (FT04 snapshot semantics).
FUTURE_FILES = {"teacher": 1, "canary_A": 1, "canary_B": 1, "replay_B": 0, "arm_A": 2, "arm_B": 1}
TEACHER_OBJECTIVE = "query_only_token_weighted_causal_nll"  # placeholder; no owner is built

REFERENCE_PLAN = "configs/v22/FULL_FT_RECOVERY_01.json"
REFERENCE_PLAN_SHA256 = "08eed8cc63138916302830f549d4cb4320c9c9493ca2e91a6c80b271cd1244ec"
PRESERVATION_PLAN = "configs/v23/PRESERVATION_FT_01.json"
PRESERVATION_PLAN_SHA256 = "0e175eeaffe2bfc1dd7de4fe32616b51768aa83caadd54023d1a4a9d600c28ed"
PHASE_A = {
    "plan": "configs/v26/DEPTH_SWEEP_01.json",
    "plan_sha256": "a58e677c84a22f6b96be838e754ee845995fe21a434d57596fc6bd8ebab573b2",
    "terminal": "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw/FINISHED.json",
    "terminal_sha256": "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64",
    "terminal_status": "V26_DEPTH_SWEEP_COMPLETE_NOT_TRAINING_OR_RELEASE",
    "branch_a": 4,
    "branch_b": 8,
}
CRITERION = {
    "path": "configs/v26/PHASE_B_CRITERION_01.json",
    "sha256": "6db9dd93a7738ddcf6fbae45ebbd1bd367a1f8d68fd3ff9480db45c9648f4202",
}
V23_CANARY = {
    "path": "provenance/engineering/v23_preservation_ft01_20261022/furnace/raw/canary/step1.json",
    "sha256": "81e218231e490f8e04ee314811d46e54261d7f7a4481a0d425e205c66bde9c44",
}
V23_TEACHER = {
    "path": (
        "provenance/engineering/v23_preservation_ft01_20261022/furnace/raw/teacher/"
        "TEACHER_TARGETS.json"
    ),
    "sha256": "0e7abdac8c72cd33a49ccdb9e422b2b5a32d0095a7dd509d6c94d80eb0e4705b",
}
FURNACE = "/home/ryospiralarchitect/spiralreality/SpiralReality"
ROWS_BUNDLE = f"{FURNACE}/latent-v26-phaseb-rows01-20261202"
ROWS_MANIFEST = "configs/v26/phase_b_rows_20261202/MANIFEST.json"
ROWS_MANIFEST_SCHEMA = "ltws-v26-phase-b-rows-manifest-v1"
EXPORTER = "scripts/export_v26_train.py"  # rows.train.export.path; its pin is its digest
OUTPUT_ROOT = f"{FURNACE}/latent-v26-phase-b01-20261202"
WORKTREE = f"{FURNACE}/worktrees/latent-v26-phase-b01-20261202"
ARMS = {
    "A": {"cut": 4, "checkpoint": "arm_A_step32.pt"},
    "B": {"cut": 8, "checkpoint": "arm_B_step32.pt"},
}
CANARY_CHECKPOINT = "canary_B_step1.pt"
CONTENTION_RESERVE = 7 * ex.GIB
DISTILLATION_FILE_MAX = 2_415_919_104  # 2.25 GiB: the D payload cap plus a header margin
D_ROWS_PER_WINDOW = {"boolq": 24, "squad": 24}
CANARY_D_ROWS_PER_WINDOW = {"boolq": 1, "squad": 1}
DATASETS = ("boolq", "squad")
SELECTIONS = ("d_train", "d_dev", "canary")
DISTILLATION_TEACHER_POLICY = (
    "Pinned original Mistral BF16 eager eval on CUDA; the V26 Phase B inline teacher rows "
    "(Phase A's inline prompt, then the gold answer and EOS, no memory) of every D-train, "
    "D-dev and canary pair; FP32 full-vocabulary log_softmax at every answer position; "
    "same-weight train-mode forward sentinels on every row, each required bitwise; no "
    "sampling or teacher-generated text."
)
ADMISSION_TEXT = {
    "row_seconds": (
        "mean row_seconds over the canary's step-2 rows at that cut (canary_A for cut 4, "
        "canary_B for cut 8); row_seconds = guard before + accumulate + spill boundary + "
        "receipt write + guard spilled, excluding the canary-only accumulated-gradient hash"
    ),
    "step_seconds": (
        "max step_seconds over the canary's two updates at that cut "
        "(guard before_update through guard complete)"
    ),
}
# Frozen before the seal: the frozen criterion consumes it, and the readout must not choose
# its formula with both arms' receipts in view.
WORLD_GRADIENT_SHARE = (
    "The criterion's WORLD_DOMINANCE input, per arm over its 32 training windows: the sum of "
    "native_grad_l2 squared over the V22 world rows divided by the sum of native_grad_l2 "
    "squared over all 2,259 training rows (world, P-eligible CE and KL-only D), each sum by "
    "math.fsum. native_grad_l2 is the v3 owner's FP32 L2 norm of one row's native gradient "
    "before spill, read from the arm's step1.json to step32.json row receipts. World rows are "
    "the CE rows with kl_sum null, since every instruction, prose and code row is P-eligible; "
    "the training summary checks this against the row and token census (4,097 world CE "
    "tokens) and reports every role's share per arm."
)
GRADIENT_ROLES = ("world", "preservation", "distillation")
RETIREMENT = {
    "status": "SPENT_CANARY_RETIRED_AFTER_EXACT_REPLAY",
    "checkpoint": CANARY_CHECKPOINT,
    "file": "CANARY_RETIREMENT.json",
}
RETIREMENT_KEYS = {
    "status",
    "source_commit",
    "checkpoint",
    "path",
    "files_deleted",
    "replay_receipt_sha256",
    "checks_finished_sha256",
    "ledger_sha256",
    "published_ledger_commit",
}
V23_QUALIFICATION = [
    "tests/test_native_memory.py",
    "tests/test_native_owner.py",
    "tests/test_latent_workspace_stack.py",
    "tests/test_latent_workspace_package.py",
    "tests/test_latent_workspace_ladder.py",
    "tests/test_latent_workspace_availability.py",
    "tests/test_latent_workspace_execution.py",
    "tests/test_architecture_rules.py",
    "tests/test_v20_a5_stable_route.py",
    "tests/test_native_7b_canary.py",
    "tests/test_native_7b_identity_recovery.py",
    "tests/test_v22_data.py",
    "tests/test_v22_full_ft.py",
    "tests/test_native_cuda_cache.py",
    "tests/test_v22_recovery01.py",
    "tests/test_preservation_binding.py",
    "tests/test_preservation_owner.py",
    "tests/test_objective_audit.py",
    "tests/test_v23_preservation_ft.py",
]
QUALIFICATION_TEST_FILES = V23_QUALIFICATION + [
    "tests/test_native_evaluation.py",
    "tests/test_natural_memory.py",
    "tests/test_native_snapshot_admission.py",
    "tests/test_qualification_isolation.py",
    "tests/test_qualification_observer.py",
    "tests/test_phase_b_rows.py",
    "tests/test_contamination.py",
    "tests/test_teacher_targets.py",
    "tests/test_distillation_targets.py",
    "tests/test_distillation_owner.py",
    "tests/test_phase_b_schedule.py",
    "tests/test_depth_decision.py",
    "tests/test_phase_b_evidence.py",
    "tests/test_v26_phase_b_rows_prep.py",
    "tests/test_v26_phase_b.py",
]
# The 32 files above the two new ones: 1,004 cases collected at 307f8fd3 plus the 29 of
# the ported observer tests (FT03/FT04's external CPU qualification boundary).
EXISTING_CASES = 1033
# Fields equal to V23's P-on plan (the same 89-row, 18,727-position preservation bank).
V23_FIELDS = (
    "registered_rows",
    "teacher_rows",
    "teacher_positions",
    "teacher_tensor_bytes",
    "target_file_max_bytes",
    "teacher_policy",
    "training_preservation_tokens",
    "canary_preservation_tokens",
    "vocabulary",
    "target_dtype",
    "temperature",
)
QUALIFICATION_FIELDS = (
    "qualification_devices",
    "qualification_device_env",
    "qualification_cpu_mkldnn_enabled",
    "scratch_cpu_sdpa_backend",
    "qualification_gpu_limit_gib",
    "qualification_wall_seconds",
)
PLAN_KEYS = {
    "schema",
    "design",
    "pass_status",
    "checks_pass_status",
    "no_retry",
    "reference_plan",
    "reference_plan_sha256",
    "preservation_plan",
    "preservation_plan_sha256",
    "phase_a",
    "criterion",
    "arms",
    "arm_order",
    "objective_schema",
    "coefficients",
    "initialization",
    "training_updates_per_arm",
    "training_rows_per_arm",
    "training_ce_tokens_per_arm",
    "training_preservation_tokens",
    "canary_preservation_tokens",
    "canary_updates",
    "replay_updates",
    "d_rows_per_window",
    "canary_d_rows_per_window",
    "registered_rows",
    "teacher_rows",
    "teacher_positions",
    "teacher_tensor_bytes",
    "target_file_max_bytes",
    "teacher_policy",
    "distillation_teacher_policy",
    "distillation_max_bytes",
    "distillation_target_file_max_bytes",
    "vocabulary",
    "target_dtype",
    "temperature",
    "teacher_device",
    "sentinels",
    "gap_cuts",
    "v23_canary_reference",
    "v23_teacher_reference",
    "checkpoint_names",
    "checkpoint_max_bytes",
    "write_reserve_bytes",
    "contention_reserve_bytes",
    "admission_forecast_bytes",
    "admission",
    "resources",
    "rows",
    "rows_bundle",
    "rows_manifest",
    "prepared",
    "output_root",
    "worktree",
    "canary_retirement",
    "qualification_devices",
    "qualification_device_env",
    "qualification_cpu_mkldnn_enabled",
    "scratch_cpu_sdpa_backend",
    "qualification_gpu_limit_gib",
    "qualification_wall_seconds",
    "qualification_cases",
    "qualification_test_files",
    "new_sequences",
    "judge_calls",
    "weight_deletions",
    "old_expression_gate",
    "winner",
    "non_regression",
    "world_gradient_share",
    "storage_policy",
    "scope",
}
PREPARED_KEYS = {
    "rows_manifest_sha256",
    "pairs_sha256",
    "distillation_registry_sha256",
    "distillation_rows",
    "distillation_positions",
    "distillation_tensor_bytes",
    "training_distillation_positions",
    "canary_distillation_positions",
    "guard_sha256",
    "panel_items",
}
PENDING = "Phase B rows preparation pending"
CASES_PENDING = "Qualification case count pending"


def _hex(value, length):
    return isinstance(value, str) and re.fullmatch(f"[0-9a-f]{{{length}}}", value) is not None


# -- plan --------------------------------------------------------------------------


def forecast(plan, role):
    """Disk bytes a role's admission must leave above the floor (FT04 snapshot semantics).

    The remaining checkpoint files' peak future write, the teacher's two target bodies
    for the teacher, plus the contention reserve on every role.
    """
    value = snapshots.future_write_bytes(plan["checkpoint_max_bytes"], FUTURE_FILES[role])
    if role == "teacher":
        value += plan["target_file_max_bytes"] + plan["distillation_target_file_max_bytes"]
    return value + plan["contention_reserve_bytes"]


def manifest_path(plan):
    """The committed rows manifest (one place, so tests can point at a fixture)."""
    return ROOT / plan["rows_manifest"]


def prepared_from(path):
    """The plan's ``prepared`` section, as the committed rows manifest's audit states it."""
    manifest = ex.read(path)
    ex.require(manifest["schema"] == ROWS_MANIFEST_SCHEMA, "Rows manifest schema")
    audit = manifest["audit"]
    positions = audit["positions"]
    bank = positions["bank"]
    ex.require(type(bank) is int and bank > 0, "Distillation bank positions")
    ex.require(
        bank
        == sum(positions[s][d] for s in SELECTIONS for d in DATASETS)
        == audit["distillation_positions"]
        and audit["distillation_tensor_bytes"] == bank * 4 * 32768,
        "Rows audit position census",
    )
    return dict(
        rows_manifest_sha256=ex.digest(path),
        pairs_sha256=audit["pairs_sha256"],
        distillation_registry_sha256=audit["registry_sha256"],
        distillation_rows=audit["distillation_rows"],
        distillation_positions=bank,
        distillation_tensor_bytes=bank * 4 * 32768,
        training_distillation_positions=sum(positions["d_train"][d] for d in DATASETS),
        canary_distillation_positions=sum(positions["canary"][d] for d in DATASETS),
        guard_sha256={d: audit["guard_sha256"][d] for d in DATASETS},
        panel_items={d: audit["panel"][d]["items"] for d in DATASETS},
    )


def validate_prepared(plan):
    """``prepared`` is null until commit S; then it must restate the committed manifest."""
    prepared = plan["prepared"]
    ex.require(prepared is not None, PENDING)
    ex.require(type(prepared) is dict and set(prepared) == PREPARED_KEYS, "Prepared fields")
    path = manifest_path(plan)
    ex.require(path.is_file(), "Committed rows manifest")
    manifest = ex.read(path)
    ex.require(manifest["recipe_sha256"] == ex.plan_hash(plan["rows"]), "Rows recipe binding")
    ex.require(prepared == prepared_from(path), "Prepared fields equal the rows manifest audit")
    counts = plan["rows"]["counts"]
    rows = sum(counts[s][d] for s in SELECTIONS for d in DATASETS)
    ex.require(
        all(_hex(prepared[k], 64) for k in ("rows_manifest_sha256", "pairs_sha256"))
        and _hex(prepared["distillation_registry_sha256"], 64)
        and all(_hex(prepared["guard_sha256"][d], 64) for d in DATASETS),
        "Prepared digests",
    )
    ex.require(prepared["distillation_rows"] == rows == 1796, "Distillation row census")
    ex.require(
        prepared["panel_items"]["squad"] == plan["rows"]["panel"]["squad"]
        and type(prepared["panel_items"]["boolq"]) is int
        and prepared["panel_items"]["boolq"] > 0,
        "Replication panel census",
    )
    ex.require(
        0 < prepared["training_distillation_positions"] < prepared["distillation_positions"]
        and 0 < prepared["canary_distillation_positions"] < prepared["distillation_positions"],
        "Distillation exposure census",
    )
    ex.require(
        prepared["distillation_tensor_bytes"] <= plan["distillation_max_bytes"]
        and prepared["distillation_tensor_bytes"] < plan["distillation_target_file_max_bytes"],
        "Distillation storage forecast",
    )


def validate(plan):
    from latent_workspace import distillation_objective, distillation_targets

    ex.require(type(plan) is dict and set(plan) == PLAN_KEYS, "Exact Phase B plan fields")
    ex.require(
        plan["schema"] == SCHEMA
        and plan["no_retry"] is True
        and plan["design"] == "docs/v26/PHASE_B.md",
        "Frozen protocol; no retry",
    )
    ex.require(
        plan["pass_status"] == PASS and plan["checks_pass_status"] == CHECKS_PASS,
        "Terminal policy",
    )
    reference = ex.read(ROOT / REFERENCE_PLAN)
    ex.require(
        plan["reference_plan"] == REFERENCE_PLAN
        and plan["reference_plan_sha256"] == REFERENCE_PLAN_SHA256 == ex.plan_hash(reference),
        "Frozen V22 numerical reference",
    )
    preservation = ex.read(ROOT / PRESERVATION_PLAN)
    ex.require(
        plan["preservation_plan"] == PRESERVATION_PLAN
        and plan["preservation_plan_sha256"]
        == PRESERVATION_PLAN_SHA256
        == ex.plan_hash(preservation),
        "Frozen V23 P-on recipe",
    )
    # Phase A: branch B is the terminal receipt's own choice, bound by its hash.
    phase_a = plan["phase_a"]
    ex.require(phase_a == PHASE_A, "Phase A binding")
    ex.require(
        ex.plan_hash(ex.read(ROOT / phase_a["plan"])) == phase_a["plan_sha256"], "Phase A plan"
    )
    ex.require(
        ex.digest(ROOT / phase_a["terminal"]) == phase_a["terminal_sha256"], "Phase A terminal"
    )
    terminal = ex.read(ROOT / phase_a["terminal"])
    branch = terminal["summary"]["branch"]
    ex.require(terminal["status"] == phase_a["terminal_status"], "Completed Phase A")
    ex.require(
        branch["branch_a"] == phase_a["branch_a"] == plan["arms"]["A"]["cut"] == 4
        and branch["branch_b"] == phase_a["branch_b"] == plan["arms"]["B"]["cut"] == 8,
        "Arm cuts are Phase A's named branches",
    )
    ex.require(
        plan["criterion"]
        == CRITERION
        == dict(path=CRITERION["path"], sha256=ex.digest(ROOT / CRITERION["path"])),
        "Frozen Phase B criterion",
    )
    # Arms differ only in their cut and checkpoint name.
    arms = plan["arms"]
    ex.require(
        type(arms) is dict
        and set(arms) == {"A", "B"}
        and all(type(a) is dict and set(a) == {"cut", "checkpoint"} for a in arms.values()),
        "Arms differ only in cut and checkpoint",
    )
    ex.require(arms == ARMS and plan["arm_order"] == ["A", "B"], "Arm A (cut 4) first, then B")
    ex.require(
        plan["checkpoint_names"]
        == [CANARY_CHECKPOINT, arms["A"]["checkpoint"], arms["B"]["checkpoint"]],
        "Exactly three planned saves",
    )
    ex.require(
        plan["objective_schema"] == distillation_objective.SCHEMA
        and plan["coefficients"] == {"preservation": 1.0, "distillation": 1.0}
        and all(type(v) is float for v in plan["coefficients"].values()),
        "Predeclared v3 coefficients",
    )
    ex.require(
        plan["d_rows_per_window"] == D_ROWS_PER_WINDOW
        and plan["canary_d_rows_per_window"] == CANARY_D_ROWS_PER_WINDOW,
        "D rows per window",
    )
    ex.require(
        plan["training_updates_per_arm"] == UPDATES["arm_A"] == UPDATES["arm_B"] == 32
        and plan["canary_updates"] == UPDATES["canary_A"] == UPDATES["canary_B"]
        and plan["replay_updates"] == UPDATES["replay_B"],
        "Planned update counts",
    )
    ex.require(
        plan["training_rows_per_arm"] == reference["planned_training_rows"] + 32 * (24 + 24)
        and plan["training_rows_per_arm"] == 2259
        and plan["training_ce_tokens_per_arm"] == reference["planned_training_tokens"] == 20860,
        "Training exposure per arm",
    )
    for field in V23_FIELDS:
        ex.require(plan[field] == preservation[field], f"V23 P-bank constant: {field}")
    ex.require(
        plan["distillation_teacher_policy"] == DISTILLATION_TEACHER_POLICY
        and plan["teacher_device"] == "cuda"
        and plan["sentinels"] == "bitwise_required",
        "Distillation teacher policy",
    )
    ex.require(
        plan["distillation_max_bytes"] == distillation_targets.MAX_BYTES
        and plan["distillation_target_file_max_bytes"] == DISTILLATION_FILE_MAX
        and plan["distillation_max_bytes"] < plan["distillation_target_file_max_bytes"],
        "Distillation storage caps",
    )
    ex.require(
        plan["gap_cuts"] == ex.read(ROOT / phase_a["plan"])["cuts"], "Per-cut gap at Phase A cuts"
    )
    ex.require(
        plan["v23_canary_reference"] == V23_CANARY
        and plan["v23_teacher_reference"] == V23_TEACHER
        and all(ex.digest(ROOT / r["path"]) == r["sha256"] for r in (V23_CANARY, V23_TEACHER)),
        "V23 diagnostic references",
    )
    ex.require(
        plan["resources"] == reference["resources"]
        and plan["checkpoint_max_bytes"] == reference["checkpoint_max_bytes"],
        "Unchanged resource limits",
    )
    ex.require(
        plan["write_reserve_bytes"] == snapshots.WRITE_RESERVE
        and plan["contention_reserve_bytes"] == CONTENTION_RESERVE,
        "Write and contention reserves",
    )
    forecasts = plan["admission_forecast_bytes"]
    ex.require(
        type(forecasts) is dict
        and set(forecasts) == set(ROLES)
        and all(forecasts[r] == forecast(plan, r) for r in ROLES),
        "Admission forecasts",
    )
    resources, admission = plan["resources"], plan["admission"]
    ex.require(
        admission
        == dict(
            peak_cuda_reserved_max_bytes=int(resources["allocator_cap_gib"] * ex.GIB),
            time_limit_seconds=int(0.8 * resources["max_elapsed_seconds"]),
            time_overhead_seconds=600,
            time_rows_per_arm=plan["training_rows_per_arm"],
            time_updates_per_arm=plan["training_updates_per_arm"],
            **ADMISSION_TEXT,
        ),
        "Canary memory and time admission",
    )
    ex.require(
        plan["rows_bundle"] == ROWS_BUNDLE
        and plan["rows_manifest"] == ROWS_MANIFEST
        and plan["output_root"] == OUTPUT_ROOT
        and plan["worktree"] == WORKTREE
        and plan["canary_retirement"] == RETIREMENT,
        "Pinned Furnace layout",
    )
    for field in QUALIFICATION_FIELDS:
        ex.require(plan[field] == reference[field], f"Unchanged qualification policy: {field}")
    ex.require(
        plan["qualification_test_files"] == QUALIFICATION_TEST_FILES,
        "Exact qualification file list",
    )
    ex.require(
        all(plan[k] == 0 for k in ("new_sequences", "judge_calls", "weight_deletions"))
        and plan["old_expression_gate"] == "FAIL"
        and plan["winner"] == "none"
        and plan["non_regression"] == "NOT_ESTABLISHED",
        "Historical ceiling; no generation/judge/deletion",
    )
    ex.require(
        all(
            isinstance(plan[k], str) and plan[k].strip()
            for k in ("initialization", "storage_policy", "scope")
        ),
        "Stated scope",
    )
    ex.require(
        plan["world_gradient_share"] == WORLD_GRADIENT_SHARE,
        "Frozen world gradient share (the criterion's WORLD_DOMINANCE input)",
    )
    # The train exporter is pinned by the recipe; the pin must name the committed file.
    export = plan["rows"]["train"]["export"]
    ex.require(
        export["path"] == EXPORTER and ex.digest(ROOT / EXPORTER) == export["sha256"],
        "Pinned train exporter is the committed scripts/export_v26_train.py",
    )
    prep.validate_recipe(plan["rows"])
    cases = plan["qualification_cases"]
    ex.require(type(cases) is int, CASES_PENDING)
    ex.require(cases > EXISTING_CASES, "Qualification count includes the new tests")
    validate_prepared(plan)


def numerical_plan(plan, objective, cut):
    """The frozen V22 numerical recipe with only the objective, cut and saves changed."""
    result = copy.deepcopy(ex.read(ROOT / plan["reference_plan"]))
    result["objective"] = objective
    result["backbone"]["cut"] = cut
    result["checkpoint_names"] = list(plan["checkpoint_names"])
    return result


def original_sha256(plan):
    """The pinned original host's tree hash, which every teacher receipt must carry."""
    return ex.read(ROOT / plan["reference_plan"])["backbone"]["identity"]["state_tree_v1_sha256"]


# -- data --------------------------------------------------------------------------


def load_v22(plan):
    """V22's rows and frozen schedule (canary, training, development), seal-checked."""
    return previous.load_data(numerical_plan(plan, TEACHER_OBJECTIVE, ARMS["A"]["cut"]))


def load_rows(plan):
    """The prepared Phase B rows bundle, bound to the committed manifest and the plan."""
    prepared = plan["prepared"]
    ex.require(prepared is not None, PENDING)
    folder = Path(plan["rows_bundle"])
    ex.require(
        ex.digest(folder / "MANIFEST.json")
        == ex.digest(manifest_path(plan))
        == prepared["rows_manifest_sha256"],
        "Committed rows manifest",
    )
    ex.require(prepared_from(manifest_path(plan)) == prepared, "Prepared fields")
    data = prep.read_bundle(folder, plan["rows"])
    ex.require(data["schema"] == prep.INPUTS_SCHEMA, "Rows bundle schema")
    ex.require(data["audit"] == ex.read(manifest_path(plan))["audit"], "Rows bundle audit")
    pairs = data["pairs"]
    ex.require(
        len(pairs) == prepared["distillation_rows"]
        and ex.plan_hash([p["sha256"] for p in pairs]) == prepared["pairs_sha256"]
        and ex.plan_hash(data["registry"]) == prepared["distillation_registry_sha256"],
        "Rows bundle pairs and registry",
    )
    return data


def registry(rows, schedule, plan):
    """Verbatim port of V23's ``registry`` (scripts/run_v23_preservation_ft.py)."""
    lookup = {r["key"]: r for r in rows}
    keys = sorted({k for stream in ("canary", "training") for w in schedule[stream] for k in w})
    registered = [lookup[k] for k in keys]
    eligible = [r["key"] for r in registered if r["role"] in ("instruction", "prose", "code")]
    ex.require(
        all(r["split"] == "train" and r["language"] == "en" for r in registered),
        "Train-only registry; never dev/confirmation targets",
    )
    ex.require(all(lookup[k]["memory_ids"] == [] for k in eligible), "Ordinary no-memory host")
    ex.require(
        len(registered) == plan["registered_rows"]
        and len(eligible) == plan["teacher_rows"]
        and sum(lookup[k]["supervised_tokens"] for k in eligible) == plan["teacher_positions"],
        "Frozen target census",
    )
    for name in ("canary", "training"):
        totals = [
            sum(lookup[k]["supervised_tokens"] for k in w if k in eligible) for w in schedule[name]
        ]
        ex.require(
            min(totals) > 0 and sum(totals) == plan[f"{name}_preservation_tokens"],
            "Positive eligible denominator for every frozen window",
        )
    return registered, eligible


def student_keys(bundle, selection, dataset):
    return [k + ":student" for k in bundle["keys"][selection][dataset]]


def rows_lookup(v22_rows, bundle):
    """V22's rows and every Phase B student row; teacher rows never enter a window."""
    rows = list(v22_rows) + [p["student"] for p in bundle["pairs"]]
    lookup = {r["key"]: r for r in rows}
    ex.require(len(lookup) == len(rows), "Distinct V22 and Phase B row keys")
    return lookup


def windows(schedule, bundle, plan, v22_rows):
    """V22's frozen windows, unchanged and first, then the alternating D rows.

    Training: 24 BoolQ and 24 SQuAD D-train student rows after each of the 32 frozen
    windows. Canary: one BoolQ and one SQuAD canary student row after each of V23's 2
    canary windows. D-dev and teacher rows enter no window.
    """
    lookup = rows_lookup(v22_rows, bundle)
    tokens = {k: r["supervised_tokens"] for k, r in lookup.items()}
    prepared = plan["prepared"]
    result = {}
    spec = (
        ("training", "d_train", plan["d_rows_per_window"]),
        ("canary", "canary", plan["canary_d_rows_per_window"]),
    )
    for stream, selection, per in spec:
        ex.require(per["boolq"] == per["squad"], "Balanced BoolQ and SQuAD D rows")
        frozen = schedule[stream]
        extended = phase_b_schedule.extend_windows(
            frozen,
            student_keys(bundle, selection, "boolq"),
            student_keys(bundle, selection, "squad"),
            per_window=per["boolq"],
        )
        ex.require(
            all(w[: len(f)] == list(f) for w, f in zip(extended, frozen, strict=True)),
            "Frozen windows first and unchanged",
        )
        allowed = {k for w in frozen for k in w} | {
            k for d in DATASETS for k in student_keys(bundle, selection, d)
        }
        ex.require(all(k in allowed for w in extended for k in w), f"Only {selection} D rows")
        result[stream] = extended
    forbidden = {k for d in DATASETS for k in student_keys(bundle, "d_dev", d)}
    forbidden |= {p["teacher"]["key"] for p in bundle["pairs"]}
    ex.require(
        not forbidden & {k for s in result.values() for w in s for k in w},
        "No D-dev or teacher row in any window",
    )
    d_keys = {p["student"]["key"] for p in bundle["pairs"]}
    training = phase_b_schedule.exposure(result["training"], tokens, d_keys)
    per = plan["d_rows_per_window"]
    ex.require(
        training["windows"] == plan["training_updates_per_arm"]
        and training["ce_rows"] + training["d_rows"] == plan["training_rows_per_arm"]
        and training["d_rows"] == plan["training_updates_per_arm"] * (per["boolq"] + per["squad"])
        and training["ce_tokens"] == plan["training_ce_tokens_per_arm"]
        and training["d_positions"] == prepared["training_distillation_positions"],
        "Planned training exposure",
    )
    canary = phase_b_schedule.exposure(result["canary"], tokens, d_keys)
    ex.require(
        canary["windows"] == plan["canary_updates"]
        and canary["d_positions"] == prepared["canary_distillation_positions"],
        "Planned canary exposure",
    )
    return result


# -- role context, model and banks ---------------------------------------------------


def predecessor(args, role, seal):
    path = args.output.parent / role
    start, end = ex.read(path / "STARTED.json"), ex.read(path / "FINISHED.json")
    files = ex.manifest(path)
    files.pop("FINISHED.json")
    ex.require(
        start["seal"] == seal
        and start["role"] == role
        and end["files"] == files
        and end["status"] == STATUSES[role],
        "Exact completed predecessor",
    )
    return path


def banks(folder, plan, seal, v22_rows, schedule, bundle):
    """The P and D banks from a completed teacher folder, each pinned by its receipt."""
    from latent_workspace.distillation_targets import DistillationTargets
    from latent_workspace.preservation_objective import PreservationTargets

    registered, eligible = registry(v22_rows, schedule, plan)
    native = original_sha256(plan)
    receipt = ex.read(folder / "TEACHER_TARGETS.json")
    ex.require(
        receipt["source_commit"] == seal["source_commit"]
        and receipt["native_sha256"] == native
        and receipt["teacher_policy"] == plan["teacher_policy"],
        "Frozen P teacher execution",
    )
    preservation = PreservationTargets.load(
        folder / "PRIVATE_TEACHER_TARGETS.safetensors",
        receipt,
        registered,
        eligible,
        expected_receipt_plan_sha256=ex.plan_hash(receipt),
    )
    d_receipt = ex.read(folder / "DISTILLATION_TEACHER_TARGETS.json")
    ex.require(
        d_receipt["source_commit"] == seal["source_commit"]
        and d_receipt["native_sha256"] == native
        and d_receipt["teacher_policy"] == plan["distillation_teacher_policy"],
        "Frozen D teacher execution",
    )
    ex.require(
        ex.read(folder / "DISTILLATION_REGISTRY.json") == bundle["registry"],
        "Teacher wrote the prepared student registry",
    )
    pairs = bundle["pairs"]
    distillation = DistillationTargets.load(
        folder / "PRIVATE_DISTILLATION_TEACHER_TARGETS.safetensors",
        d_receipt,
        [p["teacher"] for p in pairs],
        [p["student"] for p in pairs],
        bundle["registry"],
        expected_receipt_plan_sha256=ex.plan_hash(d_receipt),
        expected_registry_sha256=plan["prepared"]["distillation_registry_sha256"],
        max_bytes=plan["distillation_max_bytes"],
    )
    return preservation, distillation


def context(args, plan, seal):
    """Everything a training-type role reads before loading the model."""
    from latent_workspace import distillation_objective

    bundle = load_rows(plan)
    v22_rows, schedule, manifest, _ = load_v22(plan)
    lookup = rows_lookup(v22_rows, bundle)
    _, eligible = registry(v22_rows, schedule, plan)
    teacher = predecessor(args, "teacher", seal)
    preservation, distillation = banks(teacher, plan, seal, v22_rows, schedule, bundle)
    coefficients = plan["coefficients"]
    return SimpleNamespace(
        bundle=bundle,
        v22_rows=v22_rows,
        schedule=schedule,
        manifest=manifest,
        lookup=lookup,
        rows=list(lookup.values()),
        windows=windows(schedule, bundle, plan, v22_rows),
        p_keys=set(eligible),
        d_keys={p["student"]["key"] for p in bundle["pairs"]},
        ddev=[k for d in DATASETS for k in student_keys(bundle, "d_dev", d)],
        P=preservation,
        D=distillation,
        objective=distillation_objective.objective(
            coefficients["preservation"], preservation, coefficients["distillation"], distillation
        ),
    )


def prepare(core, args, plan, seal, *, cut, stream, forecast, objective, data=None):
    """FT04's ``prepare`` at ``cut`` with the role's planned admission forecast.

    Returns ``graph, config, contract, guard, setup``.
    """
    ex.require(forecast == plan["admission_forecast_bytes"][args.role], "Planned role admission")
    setup = numerical_plan(plan, objective, cut)
    core.load_runtime()
    import torch
    from transformers import AutoModelForCausalLM
    from transformers.optimization import Adafactor

    from latent_workspace.native_memory import NativeMemoryCausalLM
    from latent_workspace.native_owner import NativeOptimizerConfig

    runtime = common.load("run_v16_adapter_full_recovery_02").runtime(core, setup)
    ex.qualification_backend_policy(torch, setup)
    ex.require(
        ex.hashlib.sha256(inspect.getsource(Adafactor.step).encode()).hexdigest()
        == setup["adafactor_step_sha256"],
        "Adafactor source",
    )
    ex.require(torch.cuda.device_count() == 1, "One visible device")
    guard = core.legacy.Guard(plan["resources"], args.output)
    guard("admission", admission=True, forecast_bytes=forecast)
    torch.cuda.set_per_process_memory_fraction(
        plan["resources"]["allocator_cap_gib"]
        * ex.GIB
        / torch.cuda.get_device_properties(0).total_memory
    )
    torch.cuda.reset_peak_memory_stats()
    bp = setup["backbone"]
    print(f"{args.role}: loading original host, cut={cut}, stream={stream}", flush=True)
    model = AutoModelForCausalLM.from_pretrained(
        bp["repository"],
        revision=bp["revision"],
        local_files_only=True,
        trust_remote_code=False,
        dtype=torch.bfloat16,
        attn_implementation=bp["attention"],
    ).to("cuda")
    model.config.use_cache = False
    identity = common.original_identity(
        model, bp["identity"], args.output, legacy_hash=core.legacy.old.prior.state_hash
    )
    model.requires_grad_(True).train()
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    graph = NativeMemoryCausalLM(model, cut=cut)
    ex.require(graph.require_full_update() == bp["parameters"], "Full native parameter set")
    random.seed(setup["seed"])
    core.np.random.seed(setup["seed"])
    torch.manual_seed(setup["seed"])
    contract = dict(
        source_commit=seal["source_commit"],
        original_base_sha256=identity["state_tree_v1_sha256"],
        data_sha256=ex.plan_hash(
            {
                "v22_manifest_sha256": setup["data_manifest_sha256"],
                "rows_manifest_sha256": plan["prepared"]["rows_manifest_sha256"],
                "stream": stream,
            }
        ),
        objective=setup["objective"],
    )
    config = NativeOptimizerConfig(**setup["optimizer"])
    data = data or {}
    ex.write_new(
        args.output / "CONTEXT.json",
        dict(
            contract=contract,
            graph=graph.contract(),
            cut=cut,
            runtime=runtime,
            optimizer=setup["optimizer"],
            v22_manifest=data.get("v22_manifest"),
            rows_manifest_audit=data.get("rows_manifest_audit"),
            rows_prepared=plan["prepared"],
            stream=stream,
            imports=common.engine_imports(seal),
            parameter_elements=graph.require_full_update(),
        ),
    )
    guard("original_loaded")
    return graph, config, contract, guard, setup


# -- per-row and per-step helpers ------------------------------------------------------


def update(owner, rows, keys, guard, output, step, *, after_spill=None, timing):
    """``common.update`` with timings; its two receipts are byte-identical to it.

    ``row_seconds`` covers guard before, accumulate, the spill boundary, the receipt
    write and guard spilled; ``hash_seconds`` is the canary-only gradient hash, which
    training rows never pay. Timings go to ``timing`` only, never into a receipt.
    """
    from latent_workspace.optimizer_state import tree_hash

    selected = {row["key"]: row for row in rows}
    owner.begin_window([(key, selected[key]["supervised_tokens"]) for key in keys])
    receipts, timed = [], []
    for index, key in enumerate(keys):
        t0 = time.monotonic()
        guard(f"step{step}:row{index}:before")
        values = owner.accumulate(
            key, common.batch(selected[key], next(owner.model.parameters()).device)
        )
        if after_spill is not None:
            after_spill(owner, "spill", output / f"CACHE_step{step}_row{index}.json")
        t1 = time.monotonic()
        # Read-only hash of the accumulated native-dtype CPU gradients.
        values["accumulated_gradient_sha256"] = tree_hash(
            {spec.name: owner.window._buffers[id(spec.parameter)] for spec in owner.window._specs}
        )
        t2 = time.monotonic()
        receipts.append(values)
        ex.write_new(output / f"step{step}_row{index}.json", values)
        guard(f"step{step}:row{index}:spilled")
        t3 = time.monotonic()
        timed.append(
            dict(
                key=key,
                role=values.get("role"),
                row_seconds=(t1 - t0) + (t3 - t2),
                hash_seconds=t2 - t1,
            )
        )
    s0 = time.monotonic()
    guard(f"step{step}:before_update")
    result = owner.step()
    ex.require(owner.completed_steps == step, "Completed step mismatch")
    ex.require(any(r["master_changed"] for r in result["changes"]), "No CPU master changed")
    ex.require(
        sum(r["native_changed_elements"] for r in result["changes"]) > 0,
        "All native BF16 updates were invisible",
    )
    measured = dict(rows=receipts, update=result, state=common.fingerprint(owner))
    ex.write_new(output / f"step{step}.json", measured)
    guard(f"step{step}:complete")
    timing.append(dict(step=step, rows=timed, step_seconds=time.monotonic() - s0))
    return measured


def timing_summary(cut, steps):
    """``row_s``: mean row seconds over step 2's rows; ``step_s``: the slowest step."""
    ex.require(type(cut) is int and steps, "Timed steps")

    def mean(step):
        rows = [r["row_seconds"] for s in steps if s["step"] == step for r in s["rows"]]
        return statistics.fmean(rows) if rows else None

    ex.require(any(s["step"] == 2 and s["rows"] for s in steps), "Warm step-2 rows timed")
    return dict(
        cut=cut,
        steps=steps,
        row_s=mean(2),
        step_s=max(s["step_seconds"] for s in steps),
        step1_row_mean=mean(1),
        step2_row_mean=mean(2),
    )


def execution_record(owner, cut):
    """The owner's execution fingerprint, with and without the graph boundary."""
    from latent_workspace.optimizer_state import tree_hash

    stripped = copy.deepcopy(owner.execution)
    del stripped["graph"]["boundary"]
    return dict(
        cut=cut,
        boundary=owner.execution["graph"]["boundary"],
        sha256=tree_hash(owner.execution),
        sha256_without_boundary=tree_hash(stripped),
    )


def cursors(owner):
    return (
        dict(tokens_seen=owner.preservation_tokens_seen, history=owner.preservation_history),
        dict(tokens_seen=owner.distillation_tokens_seen, history=owner.distillation_history),
    )


def checkpoint(owner, core, args, setup, guard, name):
    """FT04's 32-GiB write admission and receipts, plus both v3 cursors."""
    receipt = snapshots.checkpoint(owner, core, args, setup, guard, name)
    preservation, distillation = cursors(owner)
    ex.write_new(args.output / f"PRESERVATION_{name}.json", preservation)
    ex.write_new(args.output / f"DISTILLATION_{name}.json", distillation)
    return receipt


def restore(graph, config, contract, core, args, setup, guard, reference, name, *, P, D):
    """``native_snapshot_admission.restore`` for v3: the owner restores with both banks."""
    import torch

    from latent_workspace.native_owner import NativeFullUpdateOwner

    receipt = ex.read(reference / f"CHECKPOINT_{name}.json")
    path = args.checkpoints / name
    ex.require(
        path.stat().st_size == receipt["bytes"] and ex.digest(path) == receipt["sha256"],
        "Checkpoint file receipt",
    )
    snapshots.admit(core, setup, guard, operation="checkpoint_read")
    payload = torch.load(path, map_location="cpu", weights_only=False)
    owner = NativeFullUpdateOwner.restore(
        graph,
        payload,
        config=config,
        expected_run_contract=contract,
        expected_state_sha256=receipt["state_sha256"],
        preservation=P,
        distillation=D,
    )
    del payload
    gc.collect()
    common.exact(
        common.fingerprint(owner),
        ex.read(reference / f"STATE_{name}.json"),
        "fresh-process checkpoint state",
    )
    preservation, distillation = cursors(owner)
    common.exact(preservation, ex.read(reference / f"PRESERVATION_{name}.json"), "P cursor")
    common.exact(distillation, ex.read(reference / f"DISTILLATION_{name}.json"), "D cursor")
    ex.write_new(
        args.output / "RESTORE.json", dict(exact=True, checkpoint=receipt, reference=str(reference))
    )
    boundary(owner, "restore", args.output / "CACHE_restore.json")
    guard("restore:cache_released")
    return owner


def assert_cursor(owner, lookup, windows, step, d_keys, p_keys):
    """The v3 cursor after ``step`` windows. CE excludes D rows (V22's version does not)."""
    done = windows[:step]
    expected = [[(k, lookup[k]["supervised_tokens"]) for k in w] for w in done]
    common.exact(owner.history, expected, "frozen schedule cursor")
    ex.require(owner.completed_steps == step, "Completed steps")
    ce = sum(n for w in expected for k, n in w if k not in d_keys)
    ex.require(owner.tokens_seen == ce, "CE token cursor excludes D rows")
    p_history = [[(k, n) for k, n in w if k in p_keys and k not in d_keys] for w in expected]
    common.exact(owner.preservation_history, p_history, "P history")
    ex.require(
        owner.preservation_tokens_seen == sum(n for w in p_history for _, n in w), "P cursor"
    )
    d_history = [[(k, n) for k, n in w if k in d_keys] for w in expected]
    common.exact(owner.distillation_history, d_history, "D history")
    ex.require(
        owner.distillation_tokens_seen == sum(n for w in d_history for _, n in w), "D cursor"
    )


def position_types(kind, positions):
    if kind == "boolq":
        ex.require(positions == 2, "A BoolQ answer is its verdict, then EOS")
        return ["verdict", "eos"]
    ex.require(kind == "squad" and positions >= 2, "A SQuAD answer is a span, then EOS")
    return ["span"] * (positions - 1) + ["eos"]


def _means(sums, counts):
    return {k: sums[k] / counts[k] for k in sorted(counts)}


def evaluate_distillation(graph, lookup, keys, D, guard, output):
    """D-dev KL at the graph's cut (teacher -> student, per answer position); not quality."""
    import torch

    from latent_workspace.optimizer_state import restore_rng, rng_state

    device = next(graph.parameters()).device
    before = rng_state()
    rows, sums, counts = [], Counter(), Counter()
    try:
        with torch.no_grad():
            for key in keys:
                ex.require(key in D, "Unregistered D-dev key")
                guard(f"ddev:{key}")
                row = lookup[key]
                data = common.batch(row, device)
                D.require_batch(key, data)
                terms = [float(t) for t in D.kl_terms(key, graph(**data).logits)]
                ex.require(all(math.isfinite(t) for t in terms), "Finite D-dev KL")
                kinds = position_types(row["kind"], len(terms))
                rows.append(
                    dict(
                        key=key,
                        kind=row["kind"],
                        cut=graph.cut,
                        position_types=kinds,
                        kl_terms=terms,
                        kl_sum=sum(terms),
                    )
                )
                for kind, term in zip(kinds, terms, strict=True):
                    sums[f"{row['kind']}/{kind}"] += term
                    counts[f"{row['kind']}/{kind}"] += 1
    finally:
        restore_rng(before)
    result = dict(
        cut=graph.cut,
        rows=rows,
        positions_by_kind_position=dict(sorted(counts.items())),
        mean_kl_by_kind_position=_means(sums, counts),
        interpretation="D_DEV_KL_ONLY_NOT_QUALITY",
        new_sequences=0,
    )
    if output is not None:
        ex.write_new(output, result)
    return result


def topk_mass(D, lookup, ks=(16, 64, 256)):
    """The teacher's probability mass in its top k tokens per D answer position."""
    import torch

    rows, sums, counts = [], defaultdict(float), Counter()
    for key in D.keys():
        _, targets = D.teacher_log_probs(key)
        kind = lookup[key]["kind"]
        kinds = position_types(kind, targets.shape[0])
        probabilities = targets.exp()
        mass = {}
        for k in ks:
            values = probabilities.topk(min(k, targets.shape[1]), dim=-1).values
            mass[str(k)] = [float(v) for v in values.sum(-1, dtype=torch.float64)]
            for ptype, value in zip(kinds, mass[str(k)], strict=True):
                sums[f"{kind}/{ptype}/top{k}"] += value
                counts[f"{kind}/{ptype}/top{k}"] += 1
        rows.append(dict(key=key, kind=kind, position_types=kinds, mass=mass))
    return dict(
        ks=list(ks),
        rows=rows,
        mean_mass=_means(sums, counts),
        interpretation="DIAGNOSTIC_INPUT_TO_A_LATER_TARGET_CONTRACT_NOT_A_GATE",
    )


def p_bank_comparison(receipt, plan):
    """Equality with V23's P bank, a diagnostic: the source commit differs by design."""
    reference = plan["v23_teacher_reference"]
    ex.require(ex.digest(ROOT / reference["path"]) == reference["sha256"], "V23 teacher receipt")
    v23 = ex.read(ROOT / reference["path"])

    def rows(value):
        return [(r["key"], r["row_sha256"], r["shape"]) for r in value["rows"]]

    return dict(
        reference_sha256=reference["sha256"],
        reference_body_sha256=v23["sha256"],
        body_sha256=receipt["sha256"],
        body_sha256_equal=receipt["sha256"] == v23["sha256"],
        rows_equal=rows(receipt) == rows(v23),
        tensor_bytes_equal=receipt["tensor_bytes"] == v23["tensor_bytes"],
        interpretation="DIAGNOSTIC_NOT_A_GATE",
    )


def canary_diagnostic(output, plan):
    """canary_A's step-1 V22 rows against V23's positive-P canary, by key; not a gate."""
    reference = plan["v23_canary_reference"]
    ex.require(ex.digest(ROOT / reference["path"]) == reference["sha256"], "V23 canary receipt")
    v23 = {r["key"]: r for r in ex.read(ROOT / reference["path"])["rows"]}
    rows = []
    for row in ex.read(output / "step1.json")["rows"]:
        if row.get("role") != "ce" or row["key"] not in v23:
            continue
        old = v23[row["key"]]
        rows.append(
            dict(
                key=row["key"],
                loss_sum=row["loss_sum"],
                v23_loss_sum=old["loss_sum"],
                loss_sum_equal=row["loss_sum"] == old["loss_sum"],
                kl_sum=row["kl_sum"],
                v23_kl_sum=old["kl_sum"],
                kl_sum_equal=row["kl_sum"] == old["kl_sum"],
            )
        )
    return dict(
        reference_sha256=reference["sha256"],
        rows=rows,
        compared=len(rows),
        interpretation="DIAGNOSTIC_NOT_A_GATE",
    )


def require_bitwise(sentinels, count, label):
    ex.require(
        len(sentinels) == count and all(s["bitwise_log_probabilities"] is True for s in sentinels),
        f"Every {label} same-weight sentinel must be bitwise",
    )


# -- role bodies ----------------------------------------------------------------------


def teacher(core, args, plan, seal):
    """Both banks from the original host (cut-independent), sentinels, the per-cut D gap."""
    from latent_workspace import teacher_targets
    from latent_workspace.native_memory import NativeMemoryCausalLM
    from latent_workspace.optimizer_state import tree_hash

    out, prepared = args.output, plan["prepared"]
    bundle = load_rows(plan)
    v22_rows, schedule, manifest, _ = load_v22(plan)
    registered, eligible = registry(v22_rows, schedule, plan)
    lookup = rows_lookup(v22_rows, bundle)
    windows(schedule, bundle, plan, v22_rows)
    graph, _, contract, guard, _ = prepare(
        core,
        args,
        plan,
        seal,
        cut=plan["arms"]["A"]["cut"],
        stream="teacher",
        forecast=forecast(plan, "teacher"),
        objective=TEACHER_OBJECTIVE,
        data=dict(v22_manifest=manifest, rows_manifest_audit=bundle["audit"]),
    )
    device = next(graph.parameters()).device
    ex.require(device.type == plan["teacher_device"], "Teacher on its pinned device")
    common_args = dict(
        vocabulary=plan["vocabulary"],
        device=device,
        native_sha256=contract["original_base_sha256"],
        source_commit=seal["source_commit"],
        guard=guard,
    )
    receipt, sentinels = teacher_targets.build(
        graph,
        registered,
        eligible,
        path=out / "PRIVATE_TEACHER_TARGETS.safetensors",
        teacher_policy=plan["teacher_policy"],
        expected_tensor_bytes=plan["teacher_tensor_bytes"],
        max_file_bytes=plan["target_file_max_bytes"],
        **common_args,
    )
    ex.write_new(out / "TEACHER_TARGETS.json", receipt)
    ex.write_new(out / "SAME_WEIGHT_SENTINELS.json", sentinels)
    require_bitwise(sentinels, plan["teacher_rows"], "P")
    teacher_rows = [p["teacher"] for p in bundle["pairs"]]
    d_receipt, d_sentinels = teacher_targets.build(
        graph,
        teacher_rows,
        [r["key"] for r in teacher_rows],
        path=out / "PRIVATE_DISTILLATION_TEACHER_TARGETS.safetensors",
        teacher_policy=plan["distillation_teacher_policy"],
        expected_tensor_bytes=prepared["distillation_tensor_bytes"],
        max_file_bytes=plan["distillation_target_file_max_bytes"],
        **common_args,
    )
    ex.write_new(out / "DISTILLATION_TEACHER_TARGETS.json", d_receipt)
    ex.write_new(out / "DISTILLATION_SAME_WEIGHT_SENTINELS.json", d_sentinels)
    ex.write_new(out / "DISTILLATION_REGISTRY.json", bundle["registry"])
    require_bitwise(d_sentinels, prepared["distillation_rows"], "D")
    _, D = banks(out, plan, seal, v22_rows, schedule, bundle)
    ddev = [k for d in DATASETS for k in student_keys(bundle, "d_dev", d)]
    gap = {}
    for cut in plan["gap_cuts"]:
        print(f"teacher: D-dev gap at cut {cut}", flush=True)
        at_cut = NativeMemoryCausalLM(graph.model, cut=cut).eval()
        gap[str(cut)] = evaluate_distillation(at_cut, lookup, ddev, D, guard, None)
    graph.train()
    ex.write_new(
        out / "DISTILLATION_GAP.json",
        dict(
            cuts=gap,
            weights="original",
            interpretation="PROMPT_TO_LATENT_GAP_BY_DEPTH_NOT_QUALITY",
            new_sequences=0,
        ),
    )
    ex.write_new(out / "TEACHER_TOPK_MASS.json", topk_mass(D, lookup))
    ex.write_new(out / "P_BANK_V23_COMPARISON.json", p_bank_comparison(receipt, plan))
    ex.require(
        tree_hash(graph.model.state_dict()) == contract["original_base_sha256"],
        "Teacher never updates native weights",
    )
    guard("teacher_complete")
    return dict(
        native_weight_updates=UPDATES["teacher"],
        teacher_rows=len(receipt["rows"]),
        target_positions=sum(r["supervised_tokens"] for r in receipt["rows"]),
        distillation_rows=len(d_receipt["rows"]),
        distillation_positions=sum(r["supervised_tokens"] for r in d_receipt["rows"]),
        sentinels_bitwise=True,
        **common.peak(),
    )


def canary(core, args, plan, seal):
    """canary_A (cut 4, no save) or canary_B (cut 8, saves step 1): 2 updates."""
    from latent_workspace.native_owner import NativeFullUpdateOwner

    role, out = args.role, args.output
    cut = plan["arms"][ARM[role]]["cut"]
    saves = role == "canary_B"
    ctx = context(args, plan, seal)
    graph, config, contract, guard, setup = prepare(
        core,
        args,
        plan,
        seal,
        cut=cut,
        stream="canary",
        forecast=forecast(plan, role),
        objective=ctx.objective,
        data=dict(v22_manifest=ctx.manifest, rows_manifest_audit=ctx.bundle["audit"]),
    )
    owner = NativeFullUpdateOwner(
        graph, config=config, run_contract=contract, preservation=ctx.P, distillation=ctx.D
    )
    ex.write_new(out / "INITIAL.json", common.fingerprint(owner))
    ex.write_new(out / "EXECUTION.json", execution_record(owner, cut))
    timing = []
    ex.require(len(ctx.windows["canary"]) == plan["canary_updates"], "Planned canary windows")
    for step, keys in enumerate(ctx.windows["canary"], 1):
        print(f"{role}: update {step}/{plan['canary_updates']}", flush=True)
        update(owner, ctx.rows, keys, guard, out, step, after_spill=boundary, timing=timing)
        if step == 1 and saves:
            checkpoint(owner, core, args, setup, guard, CANARY_CHECKPOINT)
    if saves:
        ex.write_new(
            out / "STEP2_PAYLOAD.json",
            dict(state_sha256=snapshots.payload_sha(owner, core, setup, guard)),
        )
    assert_cursor(
        owner, ctx.lookup, ctx.windows["canary"], plan["canary_updates"], ctx.d_keys, ctx.p_keys
    )
    ex.require(
        owner.preservation_tokens_seen == plan["canary_preservation_tokens"]
        and owner.distillation_tokens_seen == plan["prepared"]["canary_distillation_positions"],
        "Planned canary P and D exposure",
    )
    timed = timing_summary(cut, timing)
    ex.write_new(out / "TIMING.json", timed)
    if role == "canary_A":
        ex.write_new(out / "V23_CANARY_DIAGNOSTIC.json", canary_diagnostic(out, plan))
    return dict(
        native_weight_updates=plan["canary_updates"],
        tokens_seen=owner.tokens_seen,
        preservation_tokens_seen=owner.preservation_tokens_seen,
        distillation_tokens_seen=owner.distillation_tokens_seen,
        backward_rows=sum(map(len, ctx.windows["canary"])),
        checkpoints=int(saves),
        cut=cut,
        row_s=timed["row_s"],
        step_s=timed["step_s"],
        **common.peak(),
    )


def replay(core, args, plan, seal):
    """Fresh process: restore canary_B's step 1 with both banks and redo step 2 exactly."""
    role, out = args.role, args.output
    reference = predecessor(args, "canary_B", seal)
    cut = plan["arms"][ARM[role]]["cut"]
    ctx = context(args, plan, seal)
    graph, config, contract, guard, setup = prepare(
        core,
        args,
        plan,
        seal,
        cut=cut,
        stream="canary",
        forecast=forecast(plan, role),
        objective=ctx.objective,
        data=dict(v22_manifest=ctx.manifest, rows_manifest_audit=ctx.bundle["audit"]),
    )
    owner = restore(
        graph,
        config,
        contract,
        core,
        args,
        setup,
        guard,
        reference,
        CANARY_CHECKPOINT,
        P=ctx.P,
        D=ctx.D,
    )
    ex.require(owner.completed_steps == 1, "Restored canary step 1")
    timing = []
    actual = update(
        owner,
        ctx.rows,
        ctx.windows["canary"][1],
        guard,
        out,
        2,
        after_spill=boundary,
        timing=timing,
    )
    common.exact(actual, ex.read(reference / "step2.json"), "Exact v3 update/rows/gradients")
    state = snapshots.payload_sha(owner, core, setup, guard)
    ex.require(
        state == ex.read(reference / "STEP2_PAYLOAD.json")["state_sha256"], "Exact v3 payload"
    )
    ex.write_new(out / "REPLAY.json", dict(exact=True, state_sha256=state))
    ex.write_new(out / "TIMING.json", timing_summary(cut, timing))
    return dict(
        native_weight_updates=plan["replay_updates"], exact_replay=True, cut=cut, **common.peak()
    )


def train(core, args, plan, seal):
    """arm_A or arm_B: 32 updates from the original host at the arm's cut, one final save."""
    from latent_workspace.native_owner import NativeFullUpdateOwner

    role, out = args.role, args.output
    raw = out.parent
    reference = predecessor(args, "replay_B", seal)
    ex.require(ex.read(reference / "REPLAY.json")["exact"] is True, "Exact replay gate")
    ex.require(
        ex.read(raw.parent / "checks" / "FINISHED.json")["status"] == CHECKS_PASS, "Checks gate"
    )
    validate_retirement(raw, args.checkpoints, seal, plan)
    if role == "arm_B":
        predecessor(args, "arm_A", seal)
    arm = plan["arms"][ARM[role]]
    cut = arm["cut"]
    ctx = context(args, plan, seal)
    graph, config, contract, guard, setup = prepare(
        core,
        args,
        plan,
        seal,
        cut=cut,
        stream="training",
        forecast=forecast(plan, role),
        objective=ctx.objective,
        data=dict(v22_manifest=ctx.manifest, rows_manifest_audit=ctx.bundle["audit"]),
    )
    # Every arm starts from the original host, never from a canary or an earlier arm.
    owner = NativeFullUpdateOwner(
        graph, config=config, run_contract=contract, preservation=ctx.P, distillation=ctx.D
    )
    ex.write_new(out / "INITIAL.json", common.fingerprint(owner))
    ex.write_new(out / "EXECUTION.json", execution_record(owner, cut))
    development = ctx.schedule["development"]
    previous.evaluate_dev(graph, ctx.v22_rows, development, guard, out / "DEV_BASE.json")
    evaluate_distillation(graph, ctx.lookup, ctx.ddev, ctx.D, guard, out / "DDEV_BASE.json")
    steps = plan["training_updates_per_arm"]
    training = ctx.windows["training"]
    ex.require(len(training) == steps, "Planned training windows")
    for step, keys in enumerate(training, 1):
        print(f"{role}: update {step}/{steps}", flush=True)
        previous.train_update(owner, ctx.rows, keys, guard, out, step, after_spill=boundary)
    assert_cursor(owner, ctx.lookup, training, steps, ctx.d_keys, ctx.p_keys)
    ex.require(
        owner.tokens_seen == plan["training_ce_tokens_per_arm"]
        and owner.preservation_tokens_seen == plan["training_preservation_tokens"]
        and owner.distillation_tokens_seen == plan["prepared"]["training_distillation_positions"],
        "Complete matched CE, P and D exposure",
    )
    checkpoint(owner, core, args, setup, guard, arm["checkpoint"])
    previous.evaluate_dev(graph, ctx.v22_rows, development, guard, out / "DEV_STEP32.json")
    evaluate_distillation(graph, ctx.lookup, ctx.ddev, ctx.D, guard, out / "DDEV_STEP32.json")
    return dict(
        native_weight_updates=steps,
        training_tokens_seen=owner.tokens_seen,
        preservation_tokens_seen=owner.preservation_tokens_seen,
        distillation_tokens_seen=owner.distillation_tokens_seen,
        backward_rows=sum(map(len, training)),
        checkpoints=1,
        cut=cut,
        dev_without_memory=sorted(k for k in development if ctx.lookup[k]["memory_ids"] == []),
        **common.peak(),
    )


# -- summaries, retirement and the gated phases ----------------------------------------


def _ends(raw, plan, roles):
    counts = dict(
        teacher=0,
        canary_A=plan["canary_updates"],
        canary_B=plan["canary_updates"],
        replay_B=plan["replay_updates"],
        arm_A=plan["training_updates_per_arm"],
        arm_B=plan["training_updates_per_arm"],
    )
    ends = {}
    for role in roles:
        end = ex.read(raw / role / "FINISHED.json")
        ex.require(
            end["status"] == STATUSES[role] and end["native_weight_updates"] == counts[role],
            f"Completed role and update count: {role}",
        )
        ends[role] = end["outcome"]
    return ends, counts


def checks_summary(raw, plan):
    """Fail closed on the checks: teacher, canary cursors, exact replay, memory and time."""
    prepared, admission = plan["prepared"], plan["admission"]
    ends, counts = _ends(raw, plan, CHECKS_ROLES)
    teacher_end = ends["teacher"]
    ex.require(
        teacher_end["sentinels_bitwise"] is True
        and teacher_end["teacher_rows"] == plan["teacher_rows"]
        and teacher_end["target_positions"] == plan["teacher_positions"]
        and teacher_end["distillation_rows"] == prepared["distillation_rows"]
        and teacher_end["distillation_positions"] == prepared["distillation_positions"],
        "Teacher banks with bitwise sentinels",
    )
    for role in ("canary_A", "canary_B"):
        end = ends[role]
        ex.require(
            end["cut"] == plan["arms"][ARM[role]]["cut"]
            and end["preservation_tokens_seen"] == plan["canary_preservation_tokens"]
            and end["distillation_tokens_seen"] == prepared["canary_distillation_positions"]
            and end["checkpoints"] == int(role == "canary_B"),
            f"Planned canary cursors: {role}",
        )
    ex.require(
        ex.read(raw / "replay_B" / "REPLAY.json")["exact"] is True
        and ends["replay_B"]["exact_replay"] is True,
        "Exact fresh-process replay",
    )
    limit = admission["peak_cuda_reserved_max_bytes"]
    memory = {}
    for role in ("canary_A", "canary_B", "replay_B"):
        peak = ends[role]["peak_cuda_reserved_bytes"]
        ex.require(type(peak) is int and 0 <= peak <= limit, f"Peak CUDA reserved: {role}")
        cut = str(plan["arms"][ARM[role]]["cut"])
        memory[cut] = max(memory.get(cut, 0), peak)
    timing = {}
    for role in ("canary_A", "canary_B"):
        cut = plan["arms"][ARM[role]]["cut"]
        measured = ex.read(raw / role / "TIMING.json")
        ex.require(
            measured["cut"] == cut and measured == timing_summary(cut, measured["steps"]),
            f"Recomputed canary timing: {role}",
        )
        seconds = (
            admission["time_rows_per_arm"] * measured["row_s"]
            + admission["time_updates_per_arm"] * measured["step_s"]
            + admission["time_overhead_seconds"]
        )
        ex.require(seconds <= admission["time_limit_seconds"], f"Arm time forecast at cut {cut}")
        timing[str(cut)] = dict(
            row_s=measured["row_s"],
            step_s=measured["step_s"],
            forecast_seconds=seconds,
            limit_seconds=admission["time_limit_seconds"],
        )
    return dict(
        memory=memory,
        memory_limit_bytes=limit,
        time=timing,
        teacher={
            k: teacher_end[k]
            for k in (
                "teacher_rows",
                "target_positions",
                "distillation_rows",
                "distillation_positions",
                "sentinels_bitwise",
            )
        },
        replay_exact=True,
        native_weight_updates=sum(counts[r] for r in CHECKS_ROLES),
    )


def gradient_role(receipt):
    """A v3 training row's gradient role: a KL-only D row, a P-eligible CE row or a world row."""
    if receipt["role"] == "distillation":
        return "distillation"
    ex.require(receipt["role"] == "ce", "A v3 training row is CE or distillation")
    return "world" if receipt["kl_sum"] is None else "preservation"


def gradient_shares(receipts):
    """``WORLD_GRADIENT_SHARE``: each role's share of the summed squared row gradient norms."""
    squares = {role: [] for role in GRADIENT_ROLES}
    rows, tokens = Counter(), Counter()
    for receipt in receipts:
        role, norm = gradient_role(receipt), receipt["native_grad_l2"]
        ex.require(
            type(norm) is float and math.isfinite(norm) and norm >= 0, "Finite row gradient norm"
        )
        squares[role].append(norm * norm)
        rows[role] += 1
        tokens[role] += receipt["tokens"]
    total = math.fsum(value for role in GRADIENT_ROLES for value in squares[role])
    ex.require(math.isfinite(total) and total > 0, "Positive finite gradient total")
    sums = {role: math.fsum(squares[role]) for role in GRADIENT_ROLES}
    shares = {role: sums[role] / total for role in GRADIENT_ROLES}
    return dict(
        rows={role: rows[role] for role in GRADIENT_ROLES},
        tokens={role: tokens[role] for role in GRADIENT_ROLES},
        squared_norm_sums=sums,
        shares=shares,
        world_gradient_share=shares["world"],
    )


def arm_gradient_shares(folder, plan):
    """``gradient_shares`` over an arm's 32 step receipts, bound to the plan's census.

    The CE rows with a P term must carry exactly the P tokens and the rest exactly the
    remaining CE tokens, so the rows without one are V22's world rows.
    """
    steps, per = plan["training_updates_per_arm"], plan["d_rows_per_window"]
    receipts = [r for n in range(1, steps + 1) for r in ex.read(folder / f"step{n}.json")["rows"]]
    result = gradient_shares(receipts)
    rows, tokens = result["rows"], result["tokens"]
    ex.require(
        sum(rows.values()) == plan["training_rows_per_arm"]
        and rows["distillation"] == steps * (per["boolq"] + per["squad"])
        and tokens["preservation"] == plan["training_preservation_tokens"]
        and tokens["world"] + tokens["preservation"] == plan["training_ce_tokens_per_arm"]
        and tokens["distillation"] == plan["prepared"]["training_distillation_positions"],
        "Gradient-share row and token census",
    )
    return result


def summary(raw, plan):
    """Training terminal: complete arms, matched exposure, equal starts but for the cut, and
    each arm's frozen world gradient share."""
    prepared = plan["prepared"]
    ends, counts = _ends(raw, plan, ROLES)
    for role in TRAINING_ROLES:
        end = ends[role]
        ex.require(
            end["training_tokens_seen"] == plan["training_ce_tokens_per_arm"]
            and end["preservation_tokens_seen"] == plan["training_preservation_tokens"]
            and end["distillation_tokens_seen"] == prepared["training_distillation_positions"]
            and end["backward_rows"] == plan["training_rows_per_arm"]
            and end["checkpoints"] == 1
            and end["cut"] == plan["arms"][ARM[role]]["cut"],
            f"Matched exposure: {role}",
        )

    def read(role, name):
        return ex.read(raw / role / name)

    names = {r: plan["arms"][ARM[r]]["checkpoint"] for r in TRAINING_ROLES}
    common.exact(
        *(read(r, f"STATE_{names[r]}.json")["history"] for r in TRAINING_ROLES),
        "Identical window histories",
    )
    left, right = (
        {k: v for k, v in read(r, "INITIAL.json").items() if k != "execution"}
        for r in TRAINING_ROLES
    )
    common.exact(left, right, "Identical initial native/master/optimizer/RNG/cursors")
    a, b = (read(r, "EXECUTION.json") for r in TRAINING_ROLES)
    ex.require(
        a["sha256_without_boundary"] == b["sha256_without_boundary"]
        and a["sha256"] != b["sha256"]
        and a["boundary"] != b["boundary"]
        and [a["boundary"]["boundary_layer"], b["boundary"]["boundary_layer"]]
        == [plan["arms"]["A"]["cut"], plan["arms"]["B"]["cut"]],
        "Executions differ only in the graph boundary",
    )
    keys = [ends[r]["dev_without_memory"] for r in TRAINING_ROLES]
    ex.require(keys[0] == keys[1] and keys[0], "Same no-memory development rows")
    base = [
        {row["key"]: row for row in read(r, "DEV_BASE.json")["rows"] if row["key"] in keys[0]}
        for r in TRAINING_ROLES
    ]
    ex.require(len(base[0]) == len(keys[0]), "Every no-memory development row scored")
    common.exact(base[0], base[1], "Identical no-memory base development forward")
    shares = {ARM[r]: arm_gradient_shares(raw / r, plan) for r in TRAINING_ROLES}
    n = plan["training_updates_per_arm"]
    return dict(
        native_weight_updates=sum(counts.values()),
        engineering_updates=counts["canary_A"] + counts["canary_B"],
        replay_updates=counts["replay_B"],
        training_updates=2 * n,
        training_updates_per_arm=n,
        retained_checkpoints=2,
        arms={k: dict(cut=v["cut"]) for k, v in plan["arms"].items()},
        world_gradient_share={arm: s["world_gradient_share"] for arm, s in shares.items()},
        gradient_shares=shares,
        old_expression_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def validate_retirement(raw, checkpoints, seal, plan):
    """No auto-delete: a separate, published, exact retirement of the spent B canary."""
    name = plan["canary_retirement"]["checkpoint"]
    path = raw.parent / plan["canary_retirement"]["file"]
    retired = ex.read(path)
    ex.require(type(retired) is dict and set(retired) == RETIREMENT_KEYS, "Retirement fields")
    ex.require(
        retired["status"] == plan["canary_retirement"]["status"]
        and retired["source_commit"] == seal["source_commit"]
        and retired["checkpoint"] == ex.read(raw / "canary_B" / f"CHECKPOINT_{name}.json")
        and retired["path"] == str(checkpoints / name)
        and retired["files_deleted"] == 1
        and retired["replay_receipt_sha256"] == ex.digest(raw / "replay_B" / "REPLAY.json")
        and retired["checks_finished_sha256"] == ex.digest(raw.parent / "checks" / "FINISHED.json"),
        "Exact spent-canary retirement",
    )
    ex.require(
        _hex(retired["ledger_sha256"], 64) and _hex(retired["published_ledger_commit"], 40),
        "Published ledger identity",
    )
    ex.require(ex.read(raw / "replay_B" / "REPLAY.json")["exact"] is True, "Exact replay first")
    ex.require(not (checkpoints / name).exists(), "No concurrent spent canary")
    return dict(path=str(path), sha256=ex.digest(path))


class PhaseBRun(IsolatedQualificationMixin, ex.SealedRun):
    pass


RUN = PhaseBRun(
    root=ROOT,
    entry=ENTRY,
    plan_path=PLAN,
    tiny_pass=TINY_PASS,
    roles=ROLES,
    role_status=STATUSES,
    validate=validate,
    load=common.load,
    updates_native=True,
)
BODIES = dict(
    teacher=teacher, canary_A=canary, canary_B=canary, replay_B=replay, arm_A=train, arm_B=train
)


def gate(raw, ckpt, seal, plan):
    """The training phase's gate: an unchanged passing checks phase and a retirement."""
    start = ex.read(raw / "STARTED.json")
    ex.require(
        start["seal"] == seal and start["plan"] == plan and start["checkpoints"] == str(ckpt),
        "Same sealed trial",
    )
    ex.require(not (raw / "FINISHED.json").exists(), "No terminal trial reuse")
    checks = raw.parent / "checks"
    start, end = ex.read(checks / "STARTED.json"), ex.read(checks / "FINISHED.json")
    files = ex.manifest(checks)
    files.pop("FINISHED.json")
    ex.require(
        start["seal"] == seal
        and start["plan"] == plan
        and end["files"] == files
        and end["status"] == CHECKS_PASS
        and end["completed_roles"] == list(CHECKS_ROLES),
        "Complete checks gate",
    )
    for role in CHECKS_ROLES:
        folder = predecessor(argparse.Namespace(output=raw / role), role, seal)
        ex.require(end["role_manifests"][role] == ex.manifest(folder), "Checks unchanged")
    return validate_retirement(raw, ckpt, seal, plan)


def phase(args, training):
    source, core, seal, check, plan = RUN.preflight(args)
    qualified = RUN.qualification(args.qualification, seal, plan)
    raw, ckpt = args.output.resolve(), args.checkpoints.resolve()
    ex.require(
        raw.name == "raw" and ckpt.parent == raw.parent and ckpt.name == "checkpoints",
        "Fixed layout",
    )
    ex.require(not raw.is_relative_to(ROOT) and not ckpt.is_relative_to(ROOT), "Outside source")
    phase_dir = raw.parent / ("training" if training else "checks")
    ex.require(not phase_dir.exists(), "Exclusive phase; no retry")
    if training:
        retirement = gate(raw, ckpt, seal, plan)
    else:
        retirement = None
        ex.require(not raw.exists() and not ckpt.exists(), "Fresh trial only")
        raw.mkdir(parents=True, exist_ok=False)
        ckpt.mkdir(parents=True, exist_ok=False)
        ex.write_new(
            raw / "STARTED.json",
            dict(
                seal=seal,
                plan=plan,
                pid=os.getpid(),
                source_check=check,
                qualification=qualified,
                checkpoints=str(ckpt),
                controller="v26-phase-b-two-phase-v1",
            ),
        )
    roles = TRAINING_ROLES if training else CHECKS_ROLES
    ex.require(all(not (raw / r).exists() for r in roles), "No role reuse")
    phase_dir.mkdir(exist_ok=False)
    ex.write_new(
        phase_dir / "STARTED.json",
        dict(seal=seal, plan=plan, roles=list(roles), pid=os.getpid(), retirement=retirement),
    )
    args.output, args.checkpoints = raw, ckpt
    began = time.monotonic()
    result = dict(status=ex.INCOMPLETE, completed_roles=[], **ex.CEILING)
    result["native_weight_updates"] = None
    try:
        for role in roles:
            command = RUN.role_command(args, role)
            with (raw / f"{role}.log").open("x") as log:
                child = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                ex.write_new(raw / f"DISPATCH_{role}.json", dict(pid=child.pid, command=command))
                code = child.wait()
            ex.require(code == 0, f"{role} exited {code}; stop without retry")
            predecessor(argparse.Namespace(output=raw / role), role, seal)
            result["completed_roles"].append(role)
        result["role_manifests"] = {r: ex.manifest(raw / r) for r in roles}
        result["summary"] = summary(raw, plan) if training else checks_summary(raw, plan)
        source.verify(ROOT, seal, ENTRY)
        ex.require(
            core.identity() == seal
            and RUN.qualification(args.qualification, seal, plan) == qualified,
            "Source/qualification unchanged",
        )
        result.update(
            native_weight_updates=sum(UPDATES[r] for r in roles),
            status=PASS if training else CHECKS_PASS,
        )
    except BaseException as exc:
        result.update(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
    result["elapsed_seconds"] = time.monotonic() - began
    result["files"] = ex.manifest(phase_dir)
    ex.write_new(phase_dir / "FINISHED.json", result)
    if training or result["status"] != CHECKS_PASS:
        terminal = {k: v for k, v in result.items() if k not in ("files", "role_manifests")}
        if training:
            terminal["completed_roles"] = [*CHECKS_ROLES, *result["completed_roles"]]
            if result["status"] == PASS:
                terminal["native_weight_updates"] = sum(UPDATES.values())
        terminal["files"] = ex.manifest(raw)
        ex.write_new(raw / "FINISHED.json", terminal)
    print(
        ex.canonical({k: v for k, v in result.items() if k not in ("files", "role_manifests")}),
        flush=True,
    )
    return int(result["status"] == ex.INCOMPLETE)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("dispatch-checks", "dispatch-training"):
        parser = argparse.ArgumentParser()
        parser.add_argument("command", choices=("dispatch-checks", "dispatch-training"))
        for field in ("seal", "output", "checkpoints", "qualification"):
            parser.add_argument(f"--{field}", type=Path, required=True)
        args = parser.parse_args(argv)
        return phase(args, args.command == "dispatch-training")
    ex.require("dispatch" not in argv, "Use the gated dispatch-checks and dispatch-training")
    return RUN.main(BODIES, summary, argv)


if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(main())
