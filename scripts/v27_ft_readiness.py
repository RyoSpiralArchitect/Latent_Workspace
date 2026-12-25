"""Rebuild a non-dispatching V27 dossier. Verification success is not FT admission."""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_booth_endpoints as metrics  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
import v27_x2_witness as witness  # noqa: E402
from prepare_v27_selectivity_inputs import TEMPLATE_HASH, TOKENIZER_HASH, need, sha  # noqa: E402

LOCK = ROOT / "configs/v27/FT_READINESS_01.json"
LOCK_SHA = "9d99adccdd040c6cf1cf0fe8531caf3a11c5655c7a7b36405b5e5f0cc09c3ab7"
OLD = ROOT / "provenance/engineering/v27_binding_calibration01_20261204/A_REPORT.json"
OLD_SHA = "c8c158e91b88e3e09cc95afec1409ea4a9067da8fc7f80dcbd91a455350f0108"
BASE_SHA = "e69e0132ecbe08f309e0d22e3823c27aa6ac9f0a80bc62ace6e662361aa7ef70"
HOLD = "HOLD_B_INLINE_JOINT_NOT_OBSERVED_IN_EVERY_GROUP"


def checked(path, pin):
    raw = path.read_bytes()
    need(sha(raw) == pin, f"unexpected {path.name}")
    return json.loads(raw)


def capacity(plan):
    """Reserve for two disjoint restart checkpoints plus two final bodies."""
    gib = 2**30
    provision = dict(
        floor=plan["resources"]["disk_free_gib"] * gib,
        contention=plan["contention_reserve_bytes"],
        preservation=plan["target_file_max_bytes"],
        distillation=plan["distillation_target_file_max_bytes"],
        retained_before_last_write=3 * plan["checkpoint_max_bytes"],
        last_write=plan["write_reserve_bytes"],
    )
    need(provision["last_write"] >= plan["checkpoint_max_bytes"], "save envelope")
    return dict(bytes=provision, subtotal_gib=sum(provision.values()) / gib)


def learner(plan, ledger):
    ref = json.loads((ROOT / plan["reference_plan"]).read_bytes())
    need(
        witness.bridge.ex.plan_hash(ref) == plan["reference_plan_sha256"]
        and ref["backbone"]["cut"] == 4
        and ref["seed"] == 47
        and plan["coefficients"] == dict(preservation=1.0, distillation=1.0),
        "matched native recipe",
    )
    need(
        ledger["weight_updates"] == 0
        and ledger["status"] == "REAL_SCHEDULE_ONLY_NO_MODEL"
        and ledger["inputs"]["v22_manifest_sha256"] == ref["data_manifest_sha256"]
        and ledger["inputs"]["rows_manifest_sha256"] == plan["prepared"]["rows_manifest_sha256"]
        and all(
            w["step"] == i + 1 and w["rows"] == w["old_rows"] + 8 and w["X"] == 16
            for i, w in enumerate(ledger["ledger"])
        ),
        "schedule ancestry",
    )
    return dict(
        backbone=ref["backbone"],
        seed=ref["seed"],
        optimizer=ref["optimizer"],
        adafactor_step_sha256=ref["adafactor_step_sha256"],
        teacher_temperature=plan["temperature"],
        coefficients=plan["coefficients"],
        v26_plan_sha256=BASE_SHA,
        x2_ledger_sha256=witness.LEDGER,
        inputs=ledger["inputs"],
        arms=ledger["arms"],
        per_arm=ledger["total"],
        resource_floors=plan["resources"],
        checkpoint_format="ltws-native-owner-binding-v4",
        meter_width=8,
        material="x2",
        restart="two independent 1+1 replays against two uninterrupted steps",
        starts="independent_original_only",
        losses="(CE_C+CE_X)/N_C + KL_P/N_P + KL_D/N_D",
        capacity=capacity(plan),
    )


def check_vocab(groups):
    words = {word for _, _, vocab in panel.GROUPS for word in vocab}
    letters = {letter for _, codes, _ in panel.GROUPS for letter in codes}
    people = {person for names, _, _ in panel.GROUPS for person in names}
    training = {r["target"] for g in groups for r in g}
    previous = training | set(panel.station.WORDS) | set("".join(panel.station.PLATFORMS))
    need(len(words) == 10 and len(letters) == len(people) == 4, "disjoint Booth groups")
    need(not ((words | letters | people) & previous), "Station or X vocabulary reuse")
    need(training == set(witness.bank.x1.WORDS), "same training answer inventory")


def build(path, *, prepared=False):
    need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "explicit CPU isolation required")
    old = checked(OLD, OLD_SHA)["report"]["stage_a_screen"]
    need(
        old["disposition"] == HOLD
        and old["groups_denominator"] == 4
        and old["groups_with_at_least_one_joint_layout"] == 1,
        "historical hold",
    )
    plan = checked(ROOT / witness.bridge.old.PLAN, BASE_SHA)
    ledger = witness.schedule(live_tokenizer=path if prepared else None)
    check_vocab(witness.bank.verify(path))
    tasks, labels = panel.material(path)
    views = panel.audit(tasks, labels)
    controls = {r: metrics.position_control(labels, r) for r in panel.ROUTES}
    need(
        all(
            c
            == dict(
                joint=128, protected_repairs=128, both_assignments=0, repaired_but_swap_wrong=128
            )
            for c in controls.values()
        ),
        "position sentinel",
    )
    return dict(
        schema="ltws-v27-x2-readiness-01",
        status="HOLD_NO_DISPATCH",
        authorization=False,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        prior=dict(audit=OLD_SHA, decision=HOLD, groups=4, joint=1),
        pending=[
            "independent_unforced_original_control",
            "explicit_decision_on_new_scope_preserving_hold_B",
            "sealed_7b_driver_and_source",
            "cpu_cuda_qualification",
            "fresh_resource_and_retention_plan",
            "teacher_identity_and_two_file_restarts",
            "separate_go_decision",
        ],
        learner=learner(plan, ledger),
        development=dict(
            schema="booth-01",
            groups=2,
            displays=512,
            cap=panel.CAP,
            forced_tokens=0,
            per_route=5120,
            primary="composed_joint_bare_256",
            addressing_diagnostic="two_assignments_x_eight_cells_128",
            negative_control=controls,
            secondary_stratum="original_only_24_link_and_direct_bare",
            bodies=["original", "x2_inline", "x2_workspace"],
            axes=panel.AXES,
            tokenizer=TOKENIZER_HASH,
            template=TEMPLATE_HASH,
            views=views,
            source={
                f: sha((ROOT / "scripts" / f).read_bytes())
                for f in ("v27_booth_panel.py", "v27_booth_endpoints.py")
            },
        ),
        actions=dict(model_calls=0, training_updates=0, judge_calls=0, checkpoint_writes=0),
    )


def verify(report):
    expected = checked(LOCK, LOCK_SHA)
    need(panel.canonical(report) == panel.canonical(expected), "readiness contract drift")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", required=True, type=Path)
    parser.add_argument("--verify-prepared", action="store_true")
    args = parser.parse_args()
    result = build(args.tokenizer, prepared=args.verify_prepared)
    verify(result)
    print(
        json.dumps(
            dict(
                status=result["status"],
                lock=LOCK_SHA,
                authorization=False,
                actions=result["actions"],
                schedule="MATCHED_OPERATOR_ROWS"
                if args.verify_prepared
                else "ARCHIVED_LEDGER_ONLY",
            ),
            sort_keys=True,
        )
    )
