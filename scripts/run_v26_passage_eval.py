"""Sealed Phase B passage readout. Collect evidence; no final decision without preservation."""

import gc
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from qualification_isolation import isolate_cli_before_imports  # noqa: E402

isolate_cli_before_imports()
import run_native_7b_canary as common  # noqa: E402
import run_v22_comparison as previous  # noqa: E402
import run_v26_depth_sweep as sweep  # noqa: E402
import run_v26_phase_b as train  # noqa: E402
import v26_passage_readout as passage  # noqa: E402
from qualification_isolation_v2 import IsolatedQualificationMixin  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

ENTRY = "scripts/run_v26_passage_eval.py"
PLAN = "configs/v26/PASSAGE_EVAL_01.json"
ROLES = ("base_sentinel", "arm_A", "arm_B")
STATUS = {r: f"V26_PASSAGE_{r.upper()}_COMPLETE" for r in ROLES}
TRAIN = Path("/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-phase-b01-20261202")
SOURCE = "c433f287ce56dc54243acf484ecb4788d26a5da0"
HASHES = {
    "raw/FINISHED.json": "42ca64ebb3bfb21d101d9ec741a593d7fdad922752a4fd30ffff22531c22a689",
    "training/FINISHED.json": "169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949",
}
WEIGHTS = {
    "arm_A": "f532bb4a3ebd951c7fdc3d956d70c6c83605cab99a1e0c0857565285b7879841",
    "arm_B": "e712bbb970de625a5451699f91a6bbedcf3a7550ba5e42a2b71e4ba9c3a8e34a",
}


def validate(plan):
    old = ex.read(ROOT / sweep.PLAN)
    ex.require(plan["roles"] == list(ROLES) and plan["no_retry"] is True, "Fixed role order")
    ex.require(
        plan["training_source"] == SOURCE and plan["training_terminals"] == HASHES,
        "Training receipt binding",
    )
    ex.require(plan["checkpoint_sha256"] == WEIGHTS, "Final body bindings")
    ex.require(
        plan["resources"] == old["resources"]
        and plan["expected_runtime"] == old["expected_runtime"],
        "Original readout floors and runtime",
    )
    ex.require(
        ex.digest(ROOT / train.CRITERION["path"]) == train.CRITERION["sha256"],
        "Frozen criterion bytes",
    )
    for name, digest in plan["input_seals"].items():
        ex.require(ex.digest(ROOT / name) == digest, f"Pinned readout input {name}")
    ex.require(
        plan["planned_sequences"] == {"base_sentinel": 64, "arm_A": 7000, "arm_B": 7000},
        "Bounded greedy readout",
    )


def bound_training():
    for name, digest in HASHES.items():
        ex.require(ex.digest(TRAIN / name) == digest, f"Original training receipt: {name}")
    terminal = ex.read(TRAIN / "training/FINISHED.json")
    ex.require(
        terminal["status"] == train.PASS
        and terminal["native_weight_updates"] == 64
        and terminal["completed_roles"] == ["arm_A", "arm_B"],
        "Both 32-step arms completed",
    )
    return terminal


def bound_receipt(folder, name, manifest):
    p = folder / name
    ex.require(
        not p.is_symlink()
        and p.is_file()
        and p.stat().st_size == manifest[name]["bytes"]
        and ex.digest(p) == manifest[name]["sha256"],
        f"Bound training file: {p.name}",
    )
    return ex.read(p)


def restore_at(graph, args, arm, training, rows, seal):
    """Match native owner-v3 state, execution and both objective histories before inference."""
    import torch

    from latent_workspace.native_owner import NativeFullUpdateOwner, NativeOptimizerConfig

    terminal = bound_training()
    files = terminal["role_manifests"][arm]
    folder = TRAIN / "raw" / arm

    def get(n):
        return bound_receipt(folder, n, files)

    name = training["arms"][arm[-1]]["checkpoint"]
    cut = training["arms"][arm[-1]]["cut"]
    graph.cut = cut  # the shared native wrapper derives its contract from this boundary
    receipt = get(f"CHECKPOINT_{name}.json")
    saved = TRAIN / "checkpoints" / name
    ex.require(
        receipt["path"] == name
        and receipt["completed_steps"] == training["training_updates_per_arm"]
        and receipt["sha256"] == WEIGHTS[arm]
        and not saved.is_symlink()
        and saved.is_file()
        and saved.stat().st_size == receipt["bytes"]
        and ex.digest(saved) == receipt["sha256"],
        "Pinned final step32 body",
    )
    end = get("FINISHED.json")["outcome"]
    ctx = get("CONTEXT.json")
    ex.require(
        ctx["contract"]["source_commit"] == seal["source_commit"] == SOURCE,
        "Original owner contract",
    )
    v22, schedule, _, _ = train.load_v22(training)
    P, D = train.banks(TRAIN / "raw/teacher", training, seal, v22, schedule, rows)
    # The real V26 restore must not drop either objective, change cut or rebuild state.
    live_core = common.load("run_v16_adapter_migration")
    numerical = ex.read(ROOT / training["reference_plan"])
    ex.require(
        live_core.legacy.backward.host_available()
        >= numerical["snapshot_host_extra_bytes"]
        + numerical["resources"]["host_abort_available_gib"] * ex.GIB,
        "Host memory headroom for checkpoint restore",
    )
    payload = torch.load(saved, map_location="cpu", weights_only=False)
    owner = NativeFullUpdateOwner.restore(
        graph,
        payload,
        config=NativeOptimizerConfig(**ctx["optimizer"]),
        expected_run_contract=ctx["contract"],
        expected_state_sha256=receipt["state_sha256"],
        preservation=P,
        distillation=D,
    )
    del payload
    gc.collect()
    state = common.fingerprint(owner)
    common.exact(state, get(f"STATE_{name}.json"), "Full final owner state")
    cursors = train.cursors(owner)
    for key, cursor in zip(("PRESERVATION", "DISTILLATION"), cursors, strict=True):
        common.exact(cursor, get(f"{key}_{name}.json"), key)
    ex.require(
        owner.completed_steps == training["training_updates_per_arm"]
        and owner.tokens_seen
        == end["training_tokens_seen"]
        == training["training_ce_tokens_per_arm"]
        and owner.preservation_tokens_seen
        == end["preservation_tokens_seen"]
        == training["training_preservation_tokens"]
        and owner.distillation_tokens_seen
        == end["distillation_tokens_seen"]
        == training["prepared"]["training_distillation_positions"],
        "All exposure cursors",
    )
    ex.write_new(
        args.output / "RESTORE.json",
        dict(
            exact=True,
            arm=arm,
            cut=cut,
            checkpoint=receipt,
            fingerprint=state,
            source_commit=SOURCE,
            preservation_tokens=owner.preservation_tokens_seen,
            distillation_tokens=owner.distillation_tokens_seen,
        ),
    )
    del owner, P, D
    gc.collect()


def evaluate(core, args, plan, seal):
    from latent_workspace.optimizer_state import tree_hash

    terminal = bound_training()
    trainplan = ex.read(ROOT / train.PLAN)
    trainseal = ex.read(TRAIN / "SOURCE_SEAL.json")
    ex.require(
        ex.digest(TRAIN / "SOURCE_SEAL.json")
        == "2bd551d536e5f9aa1db5a31a3d6873c6404d22dbb04319a9ff0d4d0eeacc90f9"
        and trainseal["source_commit"] == SOURCE
        and len(trainseal["source_hashes"]) == 845
        and all(ex.digest(ROOT / n) == h for n, h in trainseal["source_hashes"].items()),
        "Inherited 845 training source files unchanged",
    )
    phase_a = ex.read(ROOT / sweep.PLAN)
    old = ex.read(ROOT / phase_a["comparison_plan"])
    data, _ = sweep.load_inputs(phase_a)
    rows = train.load_rows(trainplan) if args.role != "base_sentinel" else None

    def restore(graph, a, p):
        restore_at(graph, a, args.role, trainplan, rows, trainseal)

    graph, tokenizer, guard, before = previous.prepare(
        core, args, {**old, **plan}, restore=None if rows is None else restore
    )
    if rows is None:
        out = passage.run_sentinel(graph, tokenizer, guard, data, phase_a, args.output)
        count = out["tasks"]["squad"]["new_sequences"]
    else:
        out = passage.run_arm(
            graph, tokenizer, guard, data, rows["panel"], phase_a, args.output, arm=args.role[-1]
        )
        count = sum(x["new_sequences"] for x in out["files"].values())
    ex.require(count == plan["planned_sequences"][args.role], "Actual SQuAD sequence count")
    after = tree_hash(graph.model.state_dict())
    ex.require(after == before, "No native mutation")
    ex.write_new(args.output / "WEIGHT_IDENTITY.json", dict(before=before, after=after, equal=True))
    guard("complete")
    return dict(
        new_sequences=count,
        native_weight_updates=0,
        checkpoint_saves=0,
        training_status=terminal["status"],
        **common.peak(),
    )


def summary(raw, plan):
    ends = [ex.read(raw / r / "FINISHED.json") for r in ROLES]
    ex.require(
        all(e["status"] == STATUS[r] for e, r in zip(ends, ROLES, strict=True)),
        "Complete primary roles",
    )
    total = sum(e["outcome"]["new_sequences"] for e in ends)
    ex.require(total == 14064, "Complete generation census")
    return dict(
        new_sequences=total,
        native_weight_updates=0,
        stage="PASSAGE_ONLY",
        sentinel_match=ex.read(raw / "base_sentinel/SENTINEL.json")["match"],
        winner="none",
        non_regression="NOT_ESTABLISHED",
        preservation="PENDING_SEPARATE_RECEIPTS",
    )


class Reader(IsolatedQualificationMixin, previous.EvaluationRun):
    pass


RUN = Reader(
    root=ROOT,
    entry=ENTRY,
    plan_path=PLAN,
    tiny_pass="TINY_V26_PASSAGE_ONLY",
    roles=ROLES,
    role_status=STATUS,
    validate=validate,
    load=common.load,
)
if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(RUN.main(dict.fromkeys(ROLES, evaluate), summary))
