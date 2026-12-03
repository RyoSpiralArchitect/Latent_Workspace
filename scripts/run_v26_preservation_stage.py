"""Independent, no-retry stage AFTER the primary passage readout. No auto-launch."""

from __future__ import annotations

import gc
import os
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from qualification_isolation import isolate_cli_before_imports  # noqa: E402

isolate_cli_before_imports()
import run_v26_passage_eval as primary  # noqa: E402
import v26_preservation_readout as pre  # noqa: E402

common, ex, train = primary.common, primary.ex, primary.train
ENTRY = "scripts/run_v26_preservation_stage.py"
PLAN = "configs/v26/PRESERVATION_EVAL_01.json"
PRIMARY = primary.TRAIN.parent / "latent-v26-passage-readout01-20261203"
PRIMARY_SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"
PRIMARY_PLAN = "d5510a73e41317e0bafdad9a7dd9a502229101ea30e12df0807afa6e2dbb702c"
PRIMARY_SEAL = "011b1ec98409ac946d51cb55e7329431237e7490efdb218c01143a041d623115"
TRAIN_SEAL = "2bd551d536e5f9aa1db5a31a3d6873c6404d22dbb04319a9ff0d4d0eeacc90f9"
BASE_ENDS = {
    "comparison": "c9c1c1fcf7811a2f970b6278b99b303306997643927e0b88e9a180032a4719ec",
    "mmlu_pro": "bc2fca48f4c951f804486aa7504bf2e285033d8b2fe6f3353b7705651278eb7c",
}
PANELS = ("comparison", "mmlu_pro", "audit")
ROLES = tuple(f"{p}_{a}" for p in PANELS for a in ("A", "B"))
STATUS = {r: f"V26_PRESERVATION_{r.upper()}_COMPLETE" for r in ROLES}
COUNTS = {r: {"comparison": 216, "mmlu_pro": 28, "audit": 0}[r.rsplit("_", 1)[0]] for r in ROLES}
PASS = "V26_PRESERVATION_COMPLETE_NOT_VERDICT"


def validate(plan):
    original = ex.read(ROOT / primary.PLAN)
    ex.require(
        plan["schema"] == "v26-secondary-preservation-readout-01"
        and plan["pass_status"] == PASS
        and plan["no_retry"] is True
        and plan["roles"] == list(ROLES),
        "fixed role pipeline",
    )
    ex.require(
        plan["primary_source_commit"] == PRIMARY_SOURCE
        and plan["primary_seal_sha256"] == PRIMARY_SEAL
        and plan["primary_plan_sha256"] == PRIMARY_PLAN
        and ex.digest(ROOT / primary.PLAN) == PRIMARY_PLAN,
        "pinned primary source and plan",
    )
    ex.require(plan["planned_sequences"] == COUNTS, "finite preserved sequence budget")
    for k in (
        "resources",
        "expected_runtime",
        "qualification_devices",
        "qualification_gpu_limit_gib",
        "qualification_wall_seconds",
        "qualification_cpu_mkldnn_enabled",
        "scratch_cpu_sdpa_backend",
    ):
        ex.require(plan[k] == original[k], "unchanged runtime and safety: " + k)
    ex.require(
        plan["resources"]
        == pre.policy("comparison")["resources"]
        == pre.policy("mmlu_pro")["resources"],
        "preservation safety floors",
    )
    for k, path in pre.BASE.items():
        ex.require(ex.digest(path / "FINISHED.json") == BASE_ENDS[k], "historical base terminal")


def bound_primary(plan):
    """Pin primary source + plan, independently rehash its full closed raw manifest."""
    primary.bound_training()
    raw = PRIMARY / "raw"
    seal = ex.read(PRIMARY / "SOURCE_SEAL.json")
    ex.require(
        seal["source_commit"] == PRIMARY_SOURCE == plan["primary_source_commit"]
        and ex.digest(PRIMARY / "SOURCE_SEAL.json") == PRIMARY_SEAL == plan["primary_seal_sha256"]
        and len(seal["source_hashes"]) >= 845
        and all(ex.digest(ROOT / n) == h for n, h in seal["source_hashes"].items()),
        "all primary sources inherited unchanged",
    )
    start, end = ex.read(raw / "STARTED.json"), ex.read(raw / "FINISHED.json")
    srcplan = ex.read(ROOT / primary.PLAN)
    ex.require(
        start["plan"] == srcplan
        and start["seal"] == seal
        and end["status"] == srcplan["pass_status"]
        and end["completed_roles"] == list(primary.ROLES),
        "closed canonical primary",
    )
    files = ex.manifest(raw)
    terminal_digest = files.pop("FINISHED.json")["sha256"]
    ex.require(files == end["files"], "full primary manifest")
    for r in primary.ROLES:
        p = raw / r
        started = ex.read(p / "STARTED.json")
        finished = ex.read(p / "FINISHED.json")
        ex.require(
            started["seal"] == seal
            and started["plan"] == srcplan
            and finished["status"] == primary.STATUS[r]
            and finished["new_sequences"] == srcplan["planned_sequences"][r],
            "completed primary role " + r,
        )
        rel = {
            n[len(r) + 1 :]: v
            for n, v in files.items()
            if n.startswith(r + "/") and n != r + "/FINISHED.json"
        }
        ex.require(rel == finished["files"], "primary role file set " + r)
    ex.require(primary.summary(raw, srcplan) == end["summary"], "independent primary summary")
    return dict(
        primary_terminal_sha256=terminal_digest,
        primary_source_commit=PRIMARY_SOURCE,
        primary_seal_sha256=ex.digest(PRIMARY / "SOURCE_SEAL.json"),
        primary_plan_sha256=PRIMARY_PLAN,
        training_terminal_sha256=primary.HASHES["training/FINISHED.json"],
        training_raw_terminal_sha256=primary.HASHES["raw/FINISHED.json"],
    )


def original_cpu(training):
    import torch
    from transformers import AutoModelForCausalLM

    b = ex.read(ROOT / training["reference_plan"])["backbone"]
    host = (
        int(
            next(
                line.split()[1]
                for line in Path("/proc/meminfo").read_text().splitlines()
                if line.startswith("MemAvailable:")
            )
        )
        * 1024
    )
    ex.require(
        host >= (training["resources"]["host_abort_available_gib"] + 16) * ex.GIB,
        "original CPU model headroom",
    )
    with torch.device("cpu"):
        model = AutoModelForCausalLM.from_pretrained(
            b["repository"],
            revision=b["revision"],
            local_files_only=True,
            trust_remote_code=False,
            dtype=torch.bfloat16,
            attn_implementation=b["attention"],
        )
    return model.eval().requires_grad_(False)


def evaluate(core, args, plan, seal):
    from latent_workspace.optimizer_state import tree_hash

    chain = bound_primary(plan)
    ex.write_new(args.output / "PRIMARY_CHAIN.json", chain)
    panel, key = args.role.rsplit("_", 1)
    arm = "arm_" + key
    trainplan = ex.read(ROOT / train.PLAN)
    trainseal = ex.read(primary.TRAIN / "SOURCE_SEAL.json")
    ex.require(
        ex.digest(primary.TRAIN / "SOURCE_SEAL.json") == TRAIN_SEAL
        and trainseal["source_commit"] == primary.SOURCE
        and len(trainseal["source_hashes"]) == 845
        and all(ex.digest(ROOT / n) == h for n, h in trainseal["source_hashes"].items()),
        "original training seal",
    )
    rows = train.load_rows(trainplan)

    def prepare(c, a, p):
        def restore(graph, ra, _rp):
            primary.restore_at(graph, ra, arm, trainplan, rows, trainseal)

        return pre.comparison.prepare(c, a, {**p, **plan}, restore=restore)

    if panel == "comparison":
        return pre.run_comparison(core, args, seal, prepare)
    if panel == "mmlu_pro":
        return pre.run_mmlu_pro(core, args, seal, prepare)
    ex.require(panel == "audit", "known audit")
    old = ex.read(ROOT / primary.sweep.PLAN)
    graph, _, guard, before = prepare(core, args, ex.read(ROOT / old["comparison_plan"]))
    pre.check_graph(graph, before, key)
    ctx = train.context(SimpleNamespace(output=primary.TRAIN / "raw" / arm), trainplan, trainseal)
    p = pre.matched_p_bank(graph, ctx, guard, key)
    ex.write_new(args.output / "P_BANK.json", p)
    del ctx
    gc.collect()
    terminal = primary.bound_training()
    filename = "DDEV_STEP32.json"
    manifest = terminal["role_manifests"][arm]
    dev = primary.bound_receipt(primary.TRAIN / "raw" / arm, filename, manifest)
    ex.write_new(args.output / "DDEV_FINAL.json", dev)
    ex.require(
        ex.digest(args.output / "DDEV_FINAL.json") == manifest[filename]["sha256"],
        "original D-dev bytes",
    )
    ex.write_new(
        args.output / "DDEV_SOURCE.json",
        dict(
            reused=True,
            source=f"raw/{arm}/{filename}",
            sha256=manifest[filename]["sha256"],
            checkpoint=primary.WEIGHTS[arm],
            interpretation="SAME_FINAL_WEIGHTS_TRAINING_DIAGNOSTIC_NOT_A_FRESH_RUN",
        ),
    )
    guard("original_cpu")
    model = original_cpu(trainplan)
    layer = pre.layer_changes(model.state_dict(), graph.model.state_dict(), guard, key)
    ex.write_new(args.output / "LAYER_CHANGES.json", layer)
    del model
    gp = tree_hash(graph.model.state_dict())
    ex.require(gp == before, "unchanged final graph")
    ex.write_new(args.output / "WEIGHT_IDENTITY.json", dict(before=before, after=gp, equal=True))
    guard("complete")
    return dict(
        new_sequences=0,
        native_weight_updates=0,
        checkpoint_saves=0,
        p_rows=len(p["rows"]),
        p_positions=p["positions"],
        layer_groups=len(layer["groups"]),
        ddev_reused=True,
        engine_imports=common.engine_imports(seal),
        **common.peak(),
    )


def summary(raw, plan):
    chain = bound_primary(plan)
    for r in ROLES:
        folder = raw / r
        end = ex.read(folder / "FINISHED.json")
        ex.require(
            end["status"] == STATUS[r]
            and end["new_sequences"] == end["outcome"]["new_sequences"] == COUNTS[r]
            and ex.read(folder / "PRIMARY_CHAIN.json") == chain,
            "complete bound secondary role",
        )
        files = ex.manifest(folder)
        files.pop("FINISHED.json")
        ex.require(files == end["files"], "secondary role manifests")
        native = ex.read(folder / "WEIGHT_IDENTITY.json")
        ex.require(
            native["equal"] and native["before"] == native["after"] == pre.NATIVE[r[-1]],
            "unchanged final identity",
        )
    numbers = {}
    for key in ("A", "B"):
        audit = raw / ("audit_" + key)
        ex.require(
            len(ex.read(audit / "LAYER_CHANGES.json")["groups"]) == 35
            and ex.read(audit / "DDEV_SOURCE.json")["reused"],
            "native drift and D-dev closure",
        )
        numbers[key] = pre.preservation_numbers(
            raw / ("comparison_" + key), raw / ("mmlu_pro_" + key), ex.read(audit / "P_BANK.json")
        )
    return dict(
        new_sequences=488,
        native_weight_updates=0,
        checkpoint_saves=0,
        **chain,
        preservation=numbers,
        completed_roles=list(ROLES),
        winner="none",
        non_regression="NOT_ESTABLISHED",
        stage="PRESERVATION_NOT_VERDICT",
    )


RUN = primary.Reader(
    root=ROOT,
    entry=ENTRY,
    plan_path=PLAN,
    tiny_pass="TINY_V26_SECONDARY_PRESERVATION_PASS",
    roles=ROLES,
    role_status=STATUS,
    validate=validate,
    load=common.load,
)

if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(RUN.main(dict.fromkeys(ROLES, evaluate), summary))
