"""Separate, negative-only audit of the closed X2-FT01 host reserve stop.

No code here launches qualifying, training or checkpoint operations. The
positive phase verifiers remain unchanged and must reject this evidence.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit_furnace as audit  # noqa: E402

need = audit.need
FAILED = "INCOMPLETE_NO_RETRY"
WHY = "ValueError: forecast independent snapshot host envelope"
PARENT = "ValueError: canary_I exited 1; stop without retry"
SOURCE_VERIFICATION = "5c03b997bd4fb469c497f201a79e5986bcf3f1c68c0ed659769330061674aaa6"
ARCHIVE = HERE / "STOP_RECEIPTS.json.gz"
PROOF = HERE / "STOP_VERIFICATION.json"
BLOB = HERE / "STOP_FURNACE.json"


def remote():
    root = audit.OUT
    op = audit.OP
    result = audit.audit("qualify")
    need(result["audit_sha256"] == SOURCE_VERIFICATION, "Original audit")
    need(
        audit.read(op / "OP_checks.end")["status"] == FAILED
        and audit.read(op / "checks_EXIT.json")["rc"] == 1,
        "Operator stop",
    )
    need(
        not (root / "training").exists()
        and not (op / "OP_training.start").exists()
        and not list((root / "checkpoints").iterdir()),
        "No checkpoints or training",
    )
    files = {}
    for tag in ("checks", "raw"):
        tree = audit.manifest(root / tag)
        end = audit.read(root / tag / "FINISHED.json")
        need(
            end["status"] == FAILED
            and end["error"] == PARENT
            and tree == end["files"] | {"FINISHED.json": tree["FINISHED.json"]},
            "Closed stop " + tag,
        )
        files[tag] = tree["FINISHED.json"]
    return dict(
        qualification=result,
        terminal=files,
        checkpoints=[],
        training_started=False,
        status="VERIFIED_STOP_NOT_A_PASS",
        verifier_sha256=audit.sha(HERE / "stopped.py"),
    )


def plain(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def meta(text):
    b = text.encode()
    return {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}


def verify(files, physical):
    def get(name):
        return json.loads(files[name])

    def stream(name):
        return list(map(json.loads, files[name].splitlines()))

    def manifest(folder):
        return {
            k[len(folder) + 1 :]: meta(v) for k, v in files.items() if k.startswith(folder + "/")
        }

    need(
        physical["status"] == "VERIFIED_STOP_NOT_A_PASS"
        and physical["checkpoints"] == []
        and physical["training_started"] is False
        and physical["verifier_sha256"] == audit.sha(Path(__file__).resolve()),
        "Negative audit pin",
    )
    actual = physical["qualification"]
    prior = audit.read(HERE / "QUALIFY_VERIFICATION.json")
    need(
        all(
            actual[k] == prior[k]
            for k in (
                "source_commit",
                "source_files",
                "source_seal_sha256",
                "qualification",
                "audit_sha256",
                "status",
            )
        )
        and actual["audit_sha256"] == SOURCE_VERIFICATION
        and actual["source_commit"] == audit.COMMIT
        and actual["source_seal_sha256"] == audit.SEAL
        and actual["source_files"] == 1056,
        "Original source/qualification",
    )
    need(
        get("operator/OP_checks.end")["status"] == FAILED
        and get("operator/checks_EXIT.json")["rc"] == 1,
        "Operator must have stopped",
    )
    end = get("raw/FINISHED.json")
    phase = get("checks/FINISHED.json")
    role = get("raw/canary_I/FINISHED.json")
    teacher = get("raw/teacher/FINISHED.json")
    for folder, receipt in (("raw", end), ("checks", phase), ("raw/canary_I", role)):
        need(
            receipt["status"] == FAILED
            and receipt["native_weight_updates"] is None
            and all(receipt[k] == v for k, v in audit.ZERO.items()),
            "Unsuccessful stop only",
        )
        live = manifest(folder)
        own = live.pop("FINISHED.json")
        if folder in physical["terminal"]:
            need(physical["terminal"][folder] == own, "Terminal changed")
        if folder == "raw":
            allowed = {
                "teacher/PRIVATE_TEACHER_TARGETS.safetensors",
                "teacher/PRIVATE_DISTILLATION_TEACHER_TARGETS.safetensors",
                "teacher/DISTILLATION_REGISTRY.json",
                "teacher.log",
                "canary_I.log",
            }
            need(allowed == set(receipt["files"]) - set(live), "Only private omissions")
            need(
                live == {k: v for k, v in receipt["files"].items() if k not in allowed},
                "Exact public tree",
            )
        else:
            need(live == receipt["files"], folder + " receipt")
    for receipt in (end, phase):
        need(
            receipt["completed_roles"] == ["teacher"] and receipt["error"] == PARENT,
            "Dispatcher stopped before replay",
        )
    need(
        role["role"] == "canary_I"
        and role["error"] == WHY
        and "native_snapshot_admission.py" in role["traceback"],
        "Wrong stop site",
    )
    need(
        not any(
            "checkpoint" in k.lower()
            or k.startswith(("raw/arm_", "raw/replay_", "raw/canary_W"))
            or "step2" in k
            for k in end["files"]
        ),
        "No continuation",
    )
    need(
        get("raw/STARTED.json")["seal"]["source_commit"] == audit.COMMIT
        and get("checks/STARTED.json")["seal"] == get("raw/STARTED.json")["seal"]
        and get("raw/teacher/STARTED.json")["seal"]
        == get("raw/canary_I/STARTED.json")["seal"]
        == get("raw/STARTED.json")["seal"],
        "Operator identity",
    )
    t = teacher["outcome"]
    need(
        teacher["status"] == "X2_FT01_TEACHER_COMPLETE"
        and t["native_weight_updates"] == 0
        and phase["role_manifests"] == dict(teacher=audit.role_files(end["files"], "teacher"))
        and phase["role_manifests"]["teacher"]
        == teacher["files"] | {"FINISHED.json": meta(files["raw/teacher/FINISHED.json"])},
        "Only teacher succeeded",
    )
    for label, prefix, n, count in (("P", "", 89, 18727), ("D", "DISTILLATION_", 1796, 6769)):
        rec = t["banks"][label]
        sentinels = get("raw/teacher/" + prefix + "SAME_WEIGHT_SENTINELS.json")
        need(
            rec["archive_match"] is True
            and rec["rows"] == rec["sentinels"] == len(sentinels) == n
            and all(x["bitwise_log_probabilities"] is True for x in sentinels)
            and rec["positions"] == sum(x["targets"] for x in sentinels) == count
            and rec["sha256"]
            == teacher["files"]["PRIVATE_" + prefix + "TEACHER_TARGETS.safetensors"]["sha256"],
            "Teacher sentinels",
        )
    pre = "raw/canary_I/"
    step = get(pre + "step1.json")
    u = step["update"]
    transfer = u["transfer"]
    counts = step["cursors"]["counts"]
    need(
        u["completed_steps"] == step["state"]["completed_steps"] == step["cursors"]["steps"] == 1
        and counts == dict(C=661, D=184, P=602, X=16)
        and step["cursors"]["route"] == "inline"
        and len(step["rows"]) == 69
        and len(u["changes"]) == 291,
        "Step 1",
    )
    for j, row in enumerate(step["rows"]):
        need(
            row == get(pre + f"step1_row{j}.json")
            and (row["role"] == "binding") == (j >= 61)
            and len(bytes.fromhex(row["accumulated_gradient_sha256"])) == 32,
            "Bound spill",
        )
    changed = sum(x["native_changed_elements"] for x in u["changes"])
    need(
        changed > 0 and transfer["live_cpu_buffer_bytes"] == 28992094208,
        "Visible step and recorded staging",
    )
    host = stream(pre + "HOST_RESOURCES.jsonl")
    need(
        host[-1]["phase"] == "step1:complete"
        and host[-2]["phase"] == "step1:before_update"
        and 24 * 2**30 <= host[-1]["available_bytes"] < 56 * 2**30,
        "Last guard, not exact pre-save sample",
    )
    timing = get(pre + "TIMING_1.json")
    need(
        len(timing["rows"]) == 69
        and [x["key"] for x in timing["rows"]] == [x["key"] for x in step["rows"]],
        "Recorded first window",
    )
    return dict(
        status=FAILED,
        source_commit=audit.COMMIT,
        engineering_steps_observed=1,
        terminal_native_weight_updates=end["native_weight_updates"],
        completed_roles=end["completed_roles"],
        error=WHY,
        teacher=t["banks"],
        scientific_updates=0,
        checkpoints=0,
        replays=0,
        native_changed_elements=changed,
        counts=counts,
        transfer_before_take=transfer,
        state=step["state"]["native"],
        timing_step_only=timing["step_seconds"],
        last_host_guards=host[-2:],
        min_guard_available_bytes=min(x["available_bytes"] for x in host),
        archive_files=len(files),
        forecast_host_required_bytes=56 * 2**30,
        **audit.ZERO,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--furnace", action="store_true")
    ap.add_argument("--recover", type=Path)
    args = ap.parse_args()
    if args.furnace:
        print(plain(remote()).decode(), end="")
        return
    if args.recover:
        import recover

        os.umask(0o077)
        need(
            args.recover.is_dir() and not args.recover.resolve().is_relative_to(HERE.parents[2]),
            "Private path",
        )
        need(not ARCHIVE.exists() and not PROOF.exists(), "Exclusive negative receipt")
        original = 'need(json.loads(get(op/f"OP_{stage}.end"))["status"]=="COMPLETE")'
        need(recover.COPY.count(original) == 1, "Known metadata transfer")
        transfer = recover.COPY.replace(
            original,
            'need(stage=="checks" and json.loads(get(op/"OP_checks.end"))'
            '["status"]=="INCOMPLETE_NO_RETRY")',
        )
        blob = subprocess.check_output(
            [
                "spiral",
                "run",
                "--dir",
                recover.OUT,
                "--",
                "python3",
                "-I",
                "-B",
                "-c",
                transfer,
                "checks",
            ]
        )
        raw = json.loads(gzip.decompress(blob))
        kept = {k: v for k, v in raw.items() if recover.public(k)}
        recover.save(args.recover / "stop_private_metadata.json.gz", blob)
        recover.save(
            ARCHIVE,
            gzip.compress(
                json.dumps(kept, sort_keys=True, separators=(",", ":")).encode(), mtime=0
            ),
        )
    records = json.loads(gzip.decompress(ARCHIVE.read_bytes()))
    proof = verify(records, audit.read(BLOB)) | dict(
        archive_sha256=audit.sha(ARCHIVE), physical_sha256=audit.sha(BLOB)
    )
    data = plain(proof)
    if args.recover:
        recover.save(PROOF, data)
    need(PROOF.read_bytes() == data, "Negative replay")
    print(data.decode())


if __name__ == "__main__":
    main()
