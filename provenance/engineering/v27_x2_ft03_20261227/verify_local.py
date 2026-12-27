"""Offline V27 X2 replay. No model, no sampling, no remote access.

This validates all portable receipt bytes and their links to the read-only
Furnace audit. The separate physical digest audit is not a backup of a body.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "scripts"), str(ROOT / "src")]
import audit_furnace as physical  # noqa: E402
import qualification_isolation_v2 as isolation  # noqa: E402
import v27_x2_gate as gate  # noqa: E402
import v27_x2_training as ft  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

need = ex.require
ROLES = physical.ROLES
SHA = physical.sha
read = ex.read
GIB = 2**30


def unpack(stage, root):
    code = stage.upper()
    proof = read(HERE / f"{code}_VERIFICATION.json")
    blob = HERE / f"{code}_RECEIPTS.json.gz"
    need(
        proof["audit_sha256"] == SHA(HERE / "audit_furnace.py")
        and proof["source_commit"] == physical.COMMIT
        and proof["stage"] == stage
        and proof["status"] == "VERIFIED"
        and proof["source_seal_sha256"] == physical.SEAL
        and proof["source_files"] == 1065,
        "Furnace proof",
    )
    with gzip.open(blob, "rt", encoding="utf-8") as stream:
        files = json.load(stream)
    for name, text in files.items():
        path = root / name
        need(
            path.resolve() == path
            and path.is_relative_to(root)
            and path.suffix in (".json", ".xml", ".jsonl", ".start", ".end")
            and path.name != "DISTILLATION_REGISTRY.json"
            and type(text) is str,
            "Only public metadata",
        )
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as out:
            out.write(text.encode("utf-8"))
    need(read(root / f"operator/OP_{stage}.end")["status"] == "COMPLETE", "Operator terminal")
    for k in ROLES[stage] if stage == "qualify" else [stage]:
        lease = read(root / f"operator/{k}_LEASE.json")
        need(
            lease["clients"] == []
            and len(lease["gpu_mib"]) == 1
            and int(lease["gpu_mib"][0]) >= 31 * 1024
            and lease["host"] >= 100 * GIB
            and lease["disk"] >= (119 if k == "training" else 123.75) * GIB
            and read(root / f"operator/{k}_EXIT.json")["rc"] == 0,
            "Fresh operator lease and clean exit",
        )
    return proof


def qualification(root, proof, seal, plan):
    path = root / "qualification"
    q = proof["qualification"]
    tests = {}
    for role in ROLES["qualify"]:
        d = path / role
        a = read(d / "STARTED.json")
        b = gate.closed(d, gate.TINY)
        need(
            a["seal"] == seal
            and a["plan"] == plan
            and a["device"] == b["device"] == role
            and b["counts"]
            == dict(tests=plan["qualification_cases"], skipped=0, failures=0, errors=0)
            and b["pytest_exit_code"] == 0
            and b["cpu_mkldnn_enabled"] is False
            and b["real_model_updates"] == 0
            and all(b[k] == v for k, v in ex.CEILING.items())
            and ex.manifest(d) == q[role],
            "Complete qualification",
        )
        cases = list(ElementTree.parse(d / "TESTS.xml").iter("testcase"))
        tests[role] = [(c.get("file"), c.get("classname"), c.get("name")) for c in cases]
        need(
            len(cases) == 1466
            and not any(
                c.find(k) is not None for c in cases for k in ("error", "failure", "skipped")
            )
            and set(c.get("file") for c in cases) == set(plan["qualification_test_files"]),
            "Every test file; no substitutions",
        )
    need(
        tests["cpu"] == tests["cuda"] and 0 < b["peak_cuda_allocated_bytes"] <= 4 * GIB,
        "Matched test selection and tiny CUDA envelope",
    )
    audit, journal = path / "CPU_ISOLATION.json", path / "CPU_OBSERVER.jsonl"
    isolation.validate_audit(
        read(audit),
        SHA(path / "cpu/FINISHED.json"),
        read(path / "cpu/STARTED.json")["pid"],
        journal,
    )
    need(
        q["cpu_isolation"] == dict(sha256=SHA(audit))
        and q["cpu_observer"] == dict(sha256=SHA(journal)),
        "CPU audit bytes",
    )
    return dict(
        per_device=len(tests["cpu"]),
        test_files=len(plan["qualification_test_files"]),
        tests_sha256=ex.plan_hash(tests["cpu"]),
        cpu_external_samples=len(read(audit)["samples"]),
        peak_tiny_cuda_allocated_bytes=b["peak_cuda_allocated_bytes"],
    )


def jsonl(path):
    return [json.loads(x) for x in path.read_bytes().splitlines()]


def release_files(folder, step, update, plan):
    """Reconstruct intermediate groups from the final index after full group validation."""
    host = ft.host
    stats = host.inspect(
        folder,
        step,
        update,
        plan["resources"]["host_abort_available_gib"] * GIB,
        group_bytes=host.conversion_budget(plan),
    )
    final = read(host.filename(folder, step, "after_conversion"))
    count = final["group_index"]
    need(
        type(count) is int and 0 <= count < update["transfer"]["consumed_parameter_count"],
        "Conversion group count",
    )
    expected = {host.filename(folder, step, phase) for phase in host.PHASES}
    expected.update(host.filename(folder, step, f"{host.DURING}_{i:04d}") for i in range(count))
    return stats | dict(conversion_groups=count + 1), expected


def resources(folder, role, plan, cfg):
    limits = plan["resources"]
    start = read(folder / "STARTED.json")
    finish = read(folder / "FINISHED.json")
    observed = read(folder / "ORIGINAL_IDENTITY.json")
    original = ex.read(ROOT / cfg["reference_plan"])["backbone"]["identity"]
    need(
        observed["expected"] == observed["observed"] == original
        and all(observed["matches"].values()),
        "Both original identity schemes",
    )
    host = jsonl(folder / "HOST_RESOURCES.jsonl")
    gpu = jsonl(folder / "RESOURCES.jsonl")
    names = [row["phase"] for row in host]
    need(
        host[0]["forecast_bytes"] == ft.reserve(plan, role, cfg)
        and names[0:2] == ["admission", "original_loaded"]
        and names[-1] == ("teacher_complete" if role == "teacher" else "completed")
        and names == [r["phase"] for r in gpu],
        "Complete sampled resource ledger",
    )
    for i, (a, b) in enumerate(zip(host, gpu, strict=True)):
        need(
            a["disk_free_bytes"] - a["forecast_bytes"] >= limits["disk_free_gib"] * GIB
            and a["available_bytes"]
            >= limits["host_abort_available_gib" if i else "host_admission_available_gib"] * GIB
            and a["elapsed_seconds"] <= limits["max_elapsed_seconds"]
            and b["free_bytes"] >= limits["abort_free_gib" if i else "admission_free_gib"] * GIB
            and b["own_pid"] == start["pid"]
            and all(proc["pid"] == start["pid"] for proc in b["processes"])
            and b.get("peak_reserved", 0) <= limits["allocator_cap_gib"] * GIB,
            "Resource bounds " + role,
        )
    snapshots = {
        row["phase"].split(":", 1)[1]: row
        for row in host
        if row["phase"].startswith("before_snapshot:")
    }
    expected_ops = (
        []
        if role == "teacher"
        else ["checkpoint_read" if role.startswith("replay_") else "checkpoint_write"]
    )
    if role != "teacher" and role not in ft.TRAIN:
        expected_ops.append("payload_hash")
    need(
        [name.split(":", 1)[1] for name in names if name.startswith("before_snapshot:")]
        == expected_ops
        and all(
            snapshots[op]["forecast_bytes"] == ft.old.snapshots.OPERATIONS[op]
            for op in expected_ops
        ),
        "Exact snapshot operations and disk reservations",
    )
    # The guarded host check precedes the journal sample by a separate read.
    # Report each sample; do not substitute it for the in-process admission.
    releases = []
    expected = set()
    if role != "teacher":
        phases = set(names)
        for step in range(2 if role.startswith("replay") else 1, 33 if role in ft.TRAIN else 3):
            record = read(folder / f"step{step}.json")
            sample, paths = release_files(folder, step, record["update"], plan)
            releases.append(sample)
            expected.update(paths)
            rows = record["rows"]
            for j in range(len(rows)):
                cache = read(folder / f"CACHE_step{step}_row{j}.json")
                need(
                    f"step{step}:row{j}:before" in phases
                    and f"step{step}:row{j}:spilled" in phases
                    and cache["boundary"] == "spill"
                    and cache["action"] == "SYNCHRONIZE_EMPTY_CACHE"
                    and cache["after"]["allocated_bytes"] == cache["before"]["allocated_bytes"],
                    "Each observed spill releases only unused cache",
                )
    need(
        set(folder.glob("HOST_RETURN_*.json")) == expected and len(releases) == ft.UPDATES[role],
        "Exact release count",
    )
    idle = dict(
        calls=len(expected),
        updates=len(releases),
        groups_per_update=[row["conversion_groups"] for row in releases],
    )
    if releases:
        banks = {row["bank_bytes"] for row in releases}
        need(len(banks) == 1, "Same logical bank throughout a role")
        idle.update(
            bank_bytes=banks.pop(),
            min_released_per_bank=[
                min(row["released"][index] for row in releases) for index in (0, 1)
            ],
            min_sampled_available=min(row["min_available"] for row in releases),
            total_seconds=sum(row["seconds"] for row in releases),
        )
    return dict(
        pinned_host=idle,
        snapshot_available={k: v["available_bytes"] for k, v in snapshots.items()},
        pairs=len(host),
        host_entry=host[0]["available_bytes"],
        gpu_entry=gpu[0]["free_bytes"],
        min_host=min(x["available_bytes"] for x in host),
        min_disk=min(x["disk_free_bytes"] for x in host),
        min_disk_projected=min(x["disk_free_bytes"] - x["forecast_bytes"] for x in host),
        min_gpu=min(x["free_bytes"] for x in gpu),
        peak_reserved=finish["outcome"]["peak_cuda_reserved_bytes"],
        elapsed_seconds=finish["elapsed_seconds"],
    )


def audit_files(root, phase, proof, seal, plan, qualified, stats):
    directory = root / phase
    start = read(directory / "STARTED.json")
    terminal = gate.closed(directory, physical.PASS[phase])
    need(
        start["seal"] == seal
        and start["plan"] == plan
        and start["roles"] == terminal["completed_roles"] == ROLES[phase]
        and terminal["native_weight_updates"] == (6 if phase == "checks" else 64)
        and all(terminal[k] == v for k, v in physical.ZERO.items())
        and proof[phase + "_sha256"] == SHA(directory / "FINISHED.json")
        and proof["qualification"] == qualified,
        "Exact sealed phase",
    )
    cfg = ft.recipe(plan)
    raw = root / "raw"
    for role in ROLES[phase]:
        d = raw / role
        a, b = read(d / "STARTED.json"), read(d / "FINISHED.json")
        end_manifest = terminal["role_manifests"][role]
        need(
            end_manifest
            == b["files"]
            | {
                "FINISHED.json": dict(
                    bytes=(d / "FINISHED.json").stat().st_size, sha256=SHA(d / "FINISHED.json")
                )
            }
            and b["status"] == ft.STATUS[role]
            and a["role"] == b["role"] == role
            and a["seal"] == seal
            and a["plan"] == plan
            and a["qualification"] == qualified
            and b["native_weight_updates"]
            == b["outcome"]["native_weight_updates"]
            == ft.UPDATES[role]
            and all(b[k] == v for k, v in physical.ZERO.items()),
            "Role terminal: " + role,
        )
        omitted = (
            {
                "PRIVATE_TEACHER_TARGETS.safetensors",
                "PRIVATE_DISTILLATION_TEACHER_TARGETS.safetensors",
                "DISTILLATION_REGISTRY.json",
            }
            if role == "teacher"
            else set()
        )
        files = ex.manifest(d)
        need(
            (end_manifest.keys() - files.keys()) == omitted
            and files == {k: v for k, v in end_manifest.items() if k not in omitted},
            "Every nonprivate role receipt: " + role,
        )
        stats[role] = resources(d, role, plan, cfg)
    return terminal


def verify_retirement(root, checks, proof):
    binding = read(root / "training/STARTED.json")["retirement"]
    before, after = (read(HERE / f"CANARY_{tag}.json") for tag in ("BEFORE", "DELETED"))
    wanted = {
        str(physical.OUT / "checkpoints" / ft.NAMES["canary_" + arm]): v["checkpoint"]
        for arm, v in checks["summary"]["routes"].items()
    }
    need(
        binding["before_sha256"] == SHA(HERE / "CANARY_BEFORE.json") == after["before_sha256"]
        and binding["after_sha256"] == SHA(HERE / "CANARY_DELETED.json")
        and binding["bodies_removed"] == 2
        and before["checkpoints"] == wanted
        and before["source_commit"] == physical.COMMIT
        and before["backups"] == 0
        and before["checks_sha256"] == proof["checks_sha256"]
        and before["exact_replays"] == ["inline", "workspace"]
        and binding["before"] == after["before_commit"]
        and after["status"] == "TWO_CANARIES_RETIRED_NO_BACKUP"
        and after["removed"] == {n: v["sha256"] for n, v in wanted.items()},
        "Separate canary ledger",
    )


def verify_teacher(root, plan, cfg):
    folder = root / "raw/teacher"
    native = ft.old.original_sha256(cfg)
    metrics = {}
    files = read(folder / "FINISHED.json")["files"]
    for label, prefix, n, m in (("P", "", 89, 18727), ("D", "DISTILLATION_", 1796, 6769)):
        name = prefix + "TEACHER_TARGETS.json"
        data = read(folder / name)
        archive = data | dict(source_commit="c433f287ce56dc54243acf484ecb4788d26a5da0")
        # Reverse only the original writer commit, using the same exact JSON framing.
        original = (json.dumps(archive, sort_keys=True, allow_nan=False, indent=2) + "\n").encode()
        need(
            ex.hashlib.sha256(original).hexdigest() == plan["teacher_archive_sha256"][name]
            and data["native_sha256"] == native
            and data["source_commit"] == physical.COMMIT,
            "Only source commit differs from archived teacher",
        )
        body = files["PRIVATE_" + prefix + "TEACHER_TARGETS.safetensors"]
        need(
            body == dict(bytes=data["bytes"], sha256=data["sha256"])
            and len(data["rows"]) == n
            and data["tensor_bytes"] == m * 32768 * 4,
            "Teacher body link and positions",
        )
        sentinels = read(folder / (prefix + "SAME_WEIGHT_SENTINELS.json"))
        ft.old.require_bitwise(sentinels, n, label)
        need(
            all(
                a["key"] == b["key"]
                and a["supervised_tokens"] == b["targets"]
                and b["max_abs_log_probability_difference"] == 0
                for a, b in zip(data["rows"], sentinels, strict=True)
            )
            and sum(r["targets"] for r in sentinels) == m,
            "Teacher row and target order",
        )
        metrics[label] = dict(rows=n, positions=m, bitwise=n, **body)
    return metrics


def verify_bodies(raw, phase, proof):
    for a in "IW":
        role = ("canary_" if phase == "checks" else "arm_") + a
        name = ft.NAMES[role]
        saved = gate.checkpoint(raw, role)
        expected = saved | dict(
            save_receipt_sha256=SHA(raw / role / ("CHECKPOINT_" + name + ".json"))
        )
        need(proof["bodies"][name] == expected, "Separate full-file hash audit " + role)
    need(len(proof["bodies"]) == 2, "Exactly two bodies checked")


def inline_memory_comparison(raw, plan, cfg):
    """Compare equivalent sampled boundaries, not a causal estimate of OS memory."""
    pin = plan["recovery"]
    folder = raw / "canary_I"
    with gzip.open(ROOT / pin["archive"], "rt", encoding="utf-8") as f:
        prior = json.load(f)
    prefix = "raw/canary_I/"
    ft.host.reference(folder, pin["reference"])
    for name in pin["reference"]:
        need(
            prior[prefix + name].encode() == (folder / name).read_bytes(),
            "Old/new raw numerical bytes " + name,
        )
    old = [json.loads(line) for line in prior[prefix + "HOST_RESOURCES.jsonl"].splitlines()]
    current = jsonl(folder / "HOST_RESOURCES.jsonl")
    need(
        old[-1]["phase"] == "step1:complete"
        and [r["phase"] for r in old] == [r["phase"] for r in current[: len(old)]],
        "Same sampled prefix through FT01 stop",
    )
    need(len(current) > len(old), "Missing inline first save guard")
    saved = current[len(old)]
    need(saved["phase"] == "before_snapshot:checkpoint_write", "Inline first save guard")
    extra = read(ROOT / cfg["reference_plan"])["snapshot_host_extra_bytes"]
    save_floor = extra + plan["resources"]["host_abort_available_gib"] * GIB
    first = read(folder / "step1.json")
    boundaries = [read(ft.host.filename(folder, 1, phase)) for phase in ft.host.PHASES]
    return dict(
        identical_files=pin["reference"],
        rows=len(first["rows"]),
        snapshot_required=save_floor,
        prior_complete_available=old[-1]["available_bytes"],
        current_complete_available=current[len(old) - 1]["available_bytes"],
        next_snapshot_sample=saved["available_bytes"],
        step_complete_delta=current[len(old) - 1]["available_bytes"] - old[-1]["available_bytes"],
        releases=boundaries,
    )


def verify_phases(stage, root, seal, plan, qualified):
    raw = root / "raw"
    proof = unpack("checks", root)
    start = read(raw / "STARTED.json")
    need(
        start["seal"] == seal and start["plan"] == plan and start["qualification"] == qualified,
        "Qualified trial",
    )
    stats = {}
    checks = audit_files(root, "checks", proof, seal, plan, qualified, stats)
    ft.common.exact(
        checks["summary"], gate.checks_summary(raw, plan), "All replays and projections"
    )
    verify_bodies(raw, "checks", proof)
    result = dict(
        resources=stats,
        inline_memory=inline_memory_comparison(raw, plan, ft.recipe(plan)),
        teacher=verify_teacher(root, plan, ft.recipe(plan)),
        engineering_updates=6,
        checks_sha256=proof["checks_sha256"],
        timing={k: v["timing"] for k, v in checks["summary"]["routes"].items()},
    )
    if stage == "checks":
        return result
    final = unpack("training", root)
    train = audit_files(root, "training", final, seal, plan, qualified, stats)
    ft.common.exact(train["summary"], gate.summary(raw, plan), "Matched training")
    verify_bodies(raw, "training", final)
    all_roles = read(raw / "FINISHED.json")
    files = all_roles["files"]
    need(
        all_roles["status"] == gate.TRAINED
        and all_roles["completed_roles"] == list(ft.ROLES)
        and all_roles["native_weight_updates"] == 70
        and train["summary"] == all_roles["summary"]
        and all(all_roles[k] == v for k, v in physical.ZERO.items())
        and final["raw_entries"] == len(files) + 1
        and final["raw_sha256"] == SHA(raw / "FINISHED.json")
        and final["checks_sha256"] == proof["checks_sha256"],
        "Checks, training and total",
    )
    for phase in (checks, train):
        for role, items in phase["role_manifests"].items():
            need(items == physical.role_files(files, role), "Raw-to-role manifest")
    present = ex.manifest(raw)
    present.pop("FINISHED.json")
    excluded = {
        k for k in files if k.endswith((".log", ".safetensors", "/DISTILLATION_REGISTRY.json"))
    }
    need(
        present == {k: v for k, v in files.items() if k not in excluded} and len(excluded) == 10,
        "All raw files except seven logs, two private tensors and registry",
    )
    verify_retirement(root, checks, proof)
    return result | dict(
        scientific_updates=64,
        total_updates=70,
        terminal_sha256=final["raw_sha256"],
        arms=train["summary"]["arms"],
    )


def verify(stage, root):
    need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "Mask GPU for offline replay")
    proof = unpack("qualify", root)
    seal = read(root / "SEAL.json")
    need(
        SHA(root / "SEAL.json") == physical.SEAL
        and seal["source_commit"] == physical.COMMIT
        and len(seal["source_hashes"]) == 1065,
        "Same execution seal",
    )
    for name, digest in seal["source_hashes"].items():
        need(SHA(ROOT / name) == digest, "Use matching execution files for " + name)
    plan = read(ROOT / gate.PLAN)
    gate.validate(plan)
    info = dict(
        qualification=qualification(root, proof, seal, plan), stage=stage, source=physical.COMMIT
    )
    if stage != "qualify":
        info.update(verify_phases(stage, root, seal, plan, proof["qualification"]))
    return info


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=list(ROLES))
    with tempfile.TemporaryDirectory() as path:
        print(json.dumps(verify(parser.parse_args().stage, Path(path).resolve()), indent=2))
