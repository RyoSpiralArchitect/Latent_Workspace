"""Sealed read-only comparisons of V26 bodies; not a V27 learner or a gate."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from qualification_isolation import isolate_cli_before_imports  # noqa: E402

isolate_cli_before_imports()
import run_v26_preservation_stage as prior  # noqa: E402

primary, ex = prior.primary, prior.ex
ENTRY = "scripts/run_v27_diagnostic.py"
PLAN = "configs/v27/DIAGNOSTIC_01.json"
ROLES = ("base", "arm_A", "arm_B")
STATUS = {r: f"V27_DIAGNOSTIC_{r.upper()}_COMPLETE" for r in ROLES}
BASE_NATIVE = "9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189"
PRES = primary.TRAIN.parent / "latent-v26-preservation-readout01-20261203"
PASS = "V27_DIAGNOSTIC_COMPLETE_NOT_TRAINING_OR_VERDICT"


def validate(plan):
    ref = ex.read(ROOT / prior.PLAN)
    ex.require(
        plan["roles"] == list(ROLES) and plan["pass_status"] == PASS and plan["no_retry"] is True,
        "fixed roles",
    )
    for k in (
        "resources",
        "expected_runtime",
        "primary_source_commit",
        "primary_plan_sha256",
        "primary_seal_sha256",
        "qualification_devices",
        "qualification_device_env",
        "qualification_gpu_limit_gib",
        "qualification_wall_seconds",
        "qualification_cpu_mkldnn_enabled",
        "scratch_cpu_sdpa_backend",
    ):
        ex.require(plan[k] == ref[k], "frozen safety or previous source: " + k)
    ex.require(
        plan["planned_sequences"] == {"base": 328, "arm_A": 248, "arm_B": 248}, "bounded generation"
    )
    ex.require(
        plan["planned_mechanism_forwards"] == {"base": 864, "arm_A": 432, "arm_B": 432}
        and set(plan["probe_inputs"])
        == {"configs/v27/free_generation_01.json", "configs/v27/mech_01.json"},
        "bounded causal probes and frozen stimulus panels",
    )
    ex.require(
        ex.digest(ROOT / prior.PLAN)
        == "8199d26e60f798be985acc50940ba663f6194cb4d50985f90ee4ccb4c31bc66e",
        "preservation plan",
    )
    for name, sha in plan["probe_inputs"].items():
        ex.require(ex.digest(ROOT / name) == sha, f"diagnostic input: {name}")


def predecessors(plan):
    chain = prior.bound_primary(plan)
    raw = PRES / "raw"
    end = ex.read(raw / "FINISHED.json")
    src = ex.read(PRES / "SOURCE_SEAL.json")
    start = ex.read(raw / "STARTED.json")
    # Both stages execute from the SAME new immutable checkout in succession.
    # They have separate plans, receipts, tests and output directories.
    ex.require(
        start["seal"] == src == primary.common.load("run_v16_adapter_migration").identity()
        and start["plan"] == ex.read(ROOT / prior.PLAN),
        "shared immutable code, own plans",
    )
    ex.require(
        end["status"] == prior.PASS
        and end["completed_roles"] == list(prior.ROLES)
        and end["new_sequences"] == 488
        and end["summary"]["primary_terminal_sha256"] == chain["primary_terminal_sha256"],
        "preservation ended successfully on this primary",
    )
    files = ex.manifest(raw)
    seal = files.pop("FINISHED.json")["sha256"]
    ex.require(files == end["files"], "preservation full manifest")
    return {**chain, "preservation_terminal_sha256": seal}


def hook_state(graph):
    # Capture key+identity of every hook, not merely a count at the patched layer.
    return tuple(
        (name, kind, tuple((k, id(v)) for k, v in getattr(mod, kind).items()))
        for name, mod in graph.named_modules()
        for kind in ("_forward_hooks", "_forward_pre_hooks")
    )


def evaluate(core, args, plan, source):
    import torch
    import v27_free_readout as free
    import v27_mech_readout as mech

    from latent_workspace.optimizer_state import tree_hash

    chain = predecessors(plan)
    ex.write_new(args.output / "PREDECESSORS.json", chain)
    training = ex.read(ROOT / primary.train.PLAN)
    phase_a = ex.read(ROOT / primary.sweep.PLAN)
    old = ex.read(ROOT / phase_a["comparison_plan"])
    trseal = ex.read(primary.TRAIN / "SOURCE_SEAL.json")
    ex.require(
        ex.digest(primary.TRAIN / "SOURCE_SEAL.json") == prior.TRAIN_SEAL
        and trseal["source_commit"] == primary.SOURCE
        and len(trseal["source_hashes"]) == 845
        and all(ex.digest(ROOT / n) == h for n, h in trseal["source_hashes"].items()),
        "training lineage",
    )

    def restore(g, a, _):
        primary.restore_at(g, a, args.role, training, primary.train.load_rows(training), trseal)

    graph, tok, guard, before = primary.previous.prepare(
        core, args, {**old, **plan}, restore=None if args.role == "base" else restore
    )
    native = BASE_NATIVE if args.role == "base" else prior.pre.NATIVE[args.role[-1]]
    ex.require(before == native, "right 7B body")
    initial_cut, initial_hooks = graph.cut, hook_state(graph)
    probes = {}
    for label, module in (("free", free), ("mech", mech)):
        folder = args.output / label
        folder.mkdir(exist_ok=False)
        guard(label + ":start")
        with torch.inference_mode():
            probes[label] = module.run(graph, tok, guard, folder, args.role)
        ex.require(
            hook_state(graph) == initial_hooks
            and not graph.model.training
            and not any(p.requires_grad for p in graph.parameters()),
            "restored hooks and inference policy",
        )
        graph.cut = initial_cut
        ex.write_new(args.output / (label.upper() + "_SUMMARY.json"), probes[label])
    count = probes["free"]["new_sequences"]
    ex.require(
        count == plan["planned_sequences"][args.role]
        and probes["mech"]["new_sequences"] == 0
        and probes["mech"]["native_forwards"] == plan["planned_mechanism_forwards"][args.role],
        "exact diagnostic scope",
    )
    after = tree_hash(graph.model.state_dict())
    ex.require(after == before, "no native model mutation")
    ex.write_new(args.output / "WEIGHT_IDENTITY.json", dict(before=before, after=after, equal=True))
    guard("complete")
    return dict(
        new_sequences=count,
        native_weight_updates=0,
        checkpoint_saves=0,
        judge_calls=0,
        **chain,
        **primary.common.peak(),
    )


def summary(raw, plan):
    import v27_free_readout as free
    import v27_mech_readout as mech

    seals = []
    total = 0
    for role in ROLES:
        p = raw / role
        end = ex.read(p / "FINISHED.json")
        files = ex.manifest(p)
        files.pop("FINISHED.json")
        ex.require(
            files == end["files"]
            and end["status"] == STATUS[role]
            and end["new_sequences"] == plan["planned_sequences"][role],
            "complete role: " + role,
        )
        total += end["new_sequences"]
        seals.append(ex.read(p / "PREDECESSORS.json"))
    ex.require(total == 824 and seals[0] == seals[1] == seals[2], "matched paired readout")
    # No new model calls when assembling; store every pair, not merely illustrative wins.
    dest = raw / "analysis"
    dest.mkdir(exist_ok=False)
    ex.write_new(dest / "MECH_PAIRED.json", mech.paired(raw))
    for role in ROLES[1:]:
        free.write_comparison(raw / "base/free", raw / role / "free", role, dest / role)
    return dict(
        new_sequences=total,
        native_weight_updates=0,
        checkpoint_saves=0,
        judge_calls=0,
        stage="V27_DIAGNOSTIC_ONLY",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        **seals[0],
    )


RUN = primary.Reader(
    root=ROOT,
    entry=ENTRY,
    plan_path=PLAN,
    tiny_pass="TINY_V27_PROBES_ONLY",
    roles=ROLES,
    role_status=STATUS,
    validate=validate,
    load=primary.common.load,
)
if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(RUN.main(dict.fromkeys(ROLES, evaluate), summary))
