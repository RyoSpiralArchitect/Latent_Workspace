"""Read-only Furnace audit after a completed V27 X2-FT03 phase (no torch import)."""

from __future__ import annotations

import datetime
import hashlib
import json
import os
import stat
import subprocess
import sys
from pathlib import Path

SOURCE = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v27-x2-ft03-20261227"
)
OUT = Path("/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft03-20261227")
OP = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft03-20261227-operator"
)
COMMIT = "f6e0b5a44167326ba56ab2e1bdad7c8953c5b5b4"
SEAL = "9477f3c19143377c7b780c43e4c13b3bb7584dc5d42fc77fc68fbd712ae0d69f"
PLAN = "204e8659881e5b4bb7b6951da1f5cf29fbc3c461be9657c737d310f7c4adb30a"
PASS = {
    "qualify": "V27_X2_FT03_TINY_PASS_NOT_7B",
    "checks": "V27_X2_FT03_TWO_EXACT_REPLAYS_NOT_TRAINING",
    "training": "V27_X2_FT03_TWO_FULL_UPDATES_32_EACH_NOT_QUALITY",
}
ROLES = {
    "qualify": ["cpu", "cuda"],
    "checks": ["teacher", "canary_I", "replay_I", "canary_W", "replay_W"],
    "training": ["arm_I", "arm_W"],
}
UPDATES = dict(teacher=0, canary_I=2, replay_I=1, canary_W=2, replay_W=1, arm_I=32, arm_W=32)
ZERO = dict(
    new_sequences=0,
    judge_calls=0,
    weight_deletions=0,
    old_expression_gate="FAIL",
    winner="none",
    non_regression="NOT_ESTABLISHED",
)


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def entry(path):
    st = path.lstat()
    need(path.resolve(strict=True) == path and stat.S_ISREG(st.st_mode) and st.st_nlink == 1, path)
    info = dict(bytes=st.st_size, sha256=sha(path))
    after = path.lstat()
    need(
        (st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns)
        == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns),
        "Changed during read",
    )
    return info


def manifest(path):
    result = {}
    for f in sorted(path.rglob("*")):
        need(not f.is_symlink(), f)
        if not f.is_dir():
            result[f.relative_to(path).as_posix()] = entry(f)
    return result


def role_files(files, role):
    return {name[len(role) + 1 :]: v for name, v in files.items() if name.startswith(role + "/")}


def check_phase(stage, plan, seal, files, qualified):
    path = OUT / stage
    start, end = read(path / "STARTED.json"), read(path / "FINISHED.json")
    need(
        start["seal"] == seal
        and start["plan"] == plan
        and start["roles"] == end["completed_roles"] == ROLES[stage],
        stage + " starts",
    )
    need(
        end["status"] == PASS[stage]
        and all(end[k] == v for k, v in ZERO.items())
        and end["native_weight_updates"] == sum(UPDATES[r] for r in ROLES[stage])
        and manifest(path) == end["files"] | {"FINISHED.json": entry(path / "FINISHED.json")},
        stage + " closure",
    )
    for r in ROLES[stage]:
        sub = OUT / "raw" / r
        a, b = read(sub / "STARTED.json"), read(sub / "FINISHED.json")
        need(
            a["seal"] == seal
            and a["role"] == r == b["role"]
            and a["plan"] == plan
            and a["qualification"] == qualified
            and b["status"] == "X2_FT03_" + r.upper() + "_COMPLETE"
            and all(b[k] == v for k, v in ZERO.items())
            and b["outcome"]["native_weight_updates"] == b["native_weight_updates"] == UPDATES[r],
            r + " start and terminal",
        )
        need(
            role_files(files, r)
            == end["role_manifests"][r]
            == b["files"] | {"FINISHED.json": entry(sub / "FINISHED.json")},
            r + " role manifest",
        )
    return end


def qualification(seal, plan):
    path = OUT / "qualification"
    result = {}
    for device in ("cpu", "cuda"):
        folder = path / device
        a, b = read(folder / "STARTED.json"), read(folder / "FINISHED.json")
        need(
            a["seal"] == seal
            and a["plan"] == plan
            and a["device"] == b["device"] == device
            and b["counts"] == dict(tests=1466, failures=0, errors=0, skipped=0)
            and b["status"] == PASS["qualify"]
            and b["pytest_exit_code"] == 0
            and all(b[k] == v for k, v in ZERO.items())
            and b["native_weight_updates"] == 0,
            "Qualification status " + device,
        )
        result[device] = manifest(folder)
        need(
            result[device] == b["files"] | {"FINISHED.json": entry(folder / "FINISHED.json")},
            "Qualification files " + device,
        )
        if device == "cuda":
            need(0 < b["peak_cuda_allocated_bytes"] <= 4 * 2**30, "Tiny GPU cap")
    sys.path.insert(0, str(SOURCE / "scripts"))
    from qualification_isolation_v2 import validate_audit

    audit, journal = path / "CPU_ISOLATION.json", path / "CPU_OBSERVER.jsonl"
    validate_audit(
        read(audit),
        sha(path / "cpu/FINISHED.json"),
        read(path / "cpu/STARTED.json")["pid"],
        journal,
    )
    result.update(cpu_isolation=dict(sha256=sha(audit)), cpu_observer=dict(sha256=sha(journal)))
    return result


def audit(stage):
    for root in (SOURCE, OUT, OP):
        need(root.resolve(strict=True) == root and root.is_dir(), root)
    git = ["git", "--no-optional-locks", "-C", str(SOURCE)]
    need(
        subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == COMMIT
        and not subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=all"]),
        "Source drift",
    )
    need(
        sha(OUT / "SEAL.json") == sha(OP / "MAC_SEAL.json") == SEAL
        and sha(SOURCE / "configs/v27/X2_FT_03.json") == PLAN,
        "External pins",
    )
    seal = read(OUT / "SEAL.json")
    plan = read(SOURCE / "configs/v27/X2_FT_03.json")
    need(seal["source_commit"] == COMMIT and len(seal["source_hashes"]) == 1065, "Source identity")
    for name, digest in seal["source_hashes"].items():
        need(
            (SOURCE / name).resolve(strict=True) == SOURCE / name and sha(SOURCE / name) == digest,
            name,
        )
    for s in PASS:
        need(read(OP / f"OP_{s}.end")["status"] == "COMPLETE", s)
        for k in ROLES[s] if s == "qualify" else (s,):
            need(read(OP / f"{k}_EXIT.json")["rc"] == 0, k)
        if s == stage:
            break
    qualified = qualification(seal, plan)
    result = dict(
        stage=stage,
        source_commit=COMMIT,
        source_files=len(seal["source_hashes"]),
        source_seal_sha256=SEAL,
        qualification=qualified,
    )
    if stage != "qualify":
        raw = OUT / "raw"
        files = manifest(raw)
        begin = read(raw / "STARTED.json")
        need(
            begin["seal"] == seal and begin["plan"] == plan and begin["qualification"] == qualified,
            "Same qualified source",
        )
        checks = check_phase("checks", plan, seal, files, qualified)
        result.update(checks_sha256=sha(OUT / "checks/FINISHED.json"), raw_entries=len(files))
        if stage == "training":
            end = check_phase("training", plan, seal, files, qualified)
            terminal = read(raw / "FINISHED.json")
            need(
                files == terminal["files"] | {"FINISHED.json": entry(raw / "FINISHED.json")}
                and terminal["completed_roles"] == list(UPDATES)
                and terminal["native_weight_updates"] == 70
                and terminal["status"] == PASS[stage]
                and terminal["summary"] == end["summary"]
                and all(terminal[k] == v for k, v in ZERO.items()),
                "Complete trial",
            )
            result.update(
                training_sha256=sha(OUT / "training/FINISHED.json"),
                raw_sha256=sha(raw / "FINISHED.json"),
            )
        else:
            need(
                not (raw / "FINISHED.json").exists() and not (OUT / "training").exists(),
                "Only inspect canaries before training",
            )
        bodies = {}
        for arm in "IW":
            role = ("canary_" if stage == "checks" else "arm_") + arm
            step = 1 if stage == "checks" else 32
            name = f"{role}_step{step}.pt"
            receipt = raw / role / f"CHECKPOINT_{name}.json"
            saved = read(receipt)
            verified = entry(OUT / "checkpoints" / name)
            need(
                saved["completed_steps"] == step
                and saved["path"] == name
                and verified == {k: saved[k] for k in verified},
                "Body readback " + name,
            )
            if stage == "checks":
                route = checks["summary"]["routes"][arm]
                need(
                    route["checkpoint"] == saved
                    and route["proof"]["exact"] is True
                    and route["proof"] == read(raw / f"replay_{arm}/REPLAY.json")
                    and read(raw / f"replay_{arm}/RESTORE.json")["checkpoint"] == saved,
                    "Two exact canary replay chains",
                )
            else:
                need(
                    terminal["summary"]["arms"][role]["checkpoint"] == saved,
                    "Committed final checkpoint: " + role,
                )
            bodies[name] = dict(save_receipt_sha256=sha(receipt), **saved)
        need(set(bodies) == {x.name for x in (OUT / "checkpoints").iterdir()}, "Unexpected files")
        result["bodies"] = bodies
    fs = os.statvfs(OUT)
    return result | dict(
        status="VERIFIED",
        observed_free_bytes=fs.f_bavail * fs.f_frsize,
        utc=datetime.datetime.now(datetime.UTC).isoformat(),
        execution="no model or weight load",
        audit_sha256=sha(Path(__file__).resolve()),
    )


if __name__ == "__main__":
    need(len(sys.argv) == 2 and sys.argv[1] in PASS, "Select phase")
    print(json.dumps(audit(sys.argv[1]), sort_keys=True, indent=2))
