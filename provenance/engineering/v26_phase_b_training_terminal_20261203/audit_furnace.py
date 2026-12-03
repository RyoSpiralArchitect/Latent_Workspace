"""Read-only on Furnace. Hash original sealed sources, terminal manifests and two bodies."""

import datetime
import hashlib
import json
import os
import stat
import subprocess
from pathlib import Path

BASE = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
SOURCE = BASE / "worktrees/latent-v26-phase-b01-20261202"
OUT = BASE / "latent-v26-phase-b01-20261202"
COMMIT = "c433f287ce56dc54243acf484ecb4788d26a5da0"
PASS = "V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY"
ARMS = ("arm_A", "arm_B")


def require(test, msg):
    if not test:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def manifest(root, expected, exclude):
    files = {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
    require(files - exclude == set(expected) and exclude <= files, f"{root}: path set")
    for name, entry in expected.items():
        p = root / name
        require(
            not p.is_symlink() and p.stat().st_size == entry["bytes"] and sha(p) == entry["sha256"],
            str(p),
        )


def audit():
    require(OUT.resolve() == OUT and SOURCE.resolve() == SOURCE, "canonical paths")
    git = ["git", "--no-optional-locks", "-C", str(SOURCE)]
    require(
        subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip() == COMMIT, "commit"
    )
    require(
        not subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=all"]),
        "checkout dirty",
    )
    seal = read(OUT / "SOURCE_SEAL.json")
    require(seal["source_commit"] == COMMIT and len(seal["source_hashes"]) == 845, "source binding")
    for name, digest in seal["source_hashes"].items():
        require(sha(SOURCE / name) == digest, name)
    p, raw, checks = OUT / "training", OUT / "raw", OUT / "checks"
    end, total, start, historical = (
        read(p / "FINISHED.json"),
        read(raw / "FINISHED.json"),
        read(p / "STARTED.json"),
        read(checks / "FINISHED.json"),
    )
    for name in ("training/STARTED.json", "raw/STARTED.json", "checks/STARTED.json"):
        require(read(OUT / name)["seal"] == seal, name)
    require(start["plan"] == read(SOURCE / "configs/v26/PHASE_B_FT_01.json"), "plan")
    require(
        total["status"] == end["status"] == PASS and total["summary"] == end["summary"], "terminal"
    )
    require(
        end["completed_roles"] == list(ARMS)
        and end["native_weight_updates"] == 64
        and total["native_weight_updates"] == 69,
        "counts",
    )
    require(
        historical["status"] == "V26_PHASE_B_CHECKS_COMPLETE_NOT_TRAINING"
        and historical["summary"]["replay_exact"],
        "checks",
    )
    manifest(raw, total["files"], {"FINISHED.json"})
    manifest(p, end["files"], {"FINISHED.json"})
    manifest(checks, historical["files"], {"FINISHED.json"})
    for terminal in (end, historical):
        for role, entries in terminal["role_manifests"].items():
            per_role = {
                n[len(role) + 1 :]: v for n, v in total["files"].items() if n.startswith(role + "/")
            }
            require(per_role == entries, role + " outer manifest")
            require(
                read(raw / role / "FINISHED.json")["files"]
                == {n: v for n, v in entries.items() if n != "FINISHED.json"},
                role + " inner manifest",
            )
    require(sha(OUT / "CANARY_RETIREMENT.json") == start["retirement"]["sha256"], "retirement")
    stored = {}
    for role in ARMS:
        name = f"{role}_step32.pt"
        saved = read(raw / role / f"CHECKPOINT_{name}.json")
        body = OUT / "checkpoints" / name
        t = body.lstat()
        require(
            body.resolve() == body and stat.S_ISREG(t.st_mode) and t.st_size == saved["bytes"], name
        )
        digest = sha(body)
        u = body.lstat()
        require(
            (t.st_dev, t.st_ino, t.st_size, t.st_mtime_ns)
            == (u.st_dev, u.st_ino, u.st_size, u.st_mtime_ns),
            name + ": changed",
        )
        require(
            saved["path"] == name and saved["completed_steps"] == 32 and digest == saved["sha256"],
            name + ": body",
        )
        stored[role] = dict(
            name=name,
            bytes=t.st_size,
            sha256=digest,
            save_receipt_sha256=sha(raw / role / f"CHECKPOINT_{name}.json"),
            state_sha256=saved["state_sha256"],
        )
    v = os.statvfs(OUT)
    return dict(
        utc=datetime.datetime.now(datetime.UTC).isoformat(),
        source_commit=COMMIT,
        source_files=845,
        source_seal_sha256=sha(OUT / "SOURCE_SEAL.json"),
        training_finished_sha256=sha(p / "FINISHED.json"),
        raw_finished_sha256=sha(raw / "FINISHED.json"),
        checks_finished_sha256=sha(checks / "FINISHED.json"),
        canonical_raw_manifest_entries=len(total["files"]),
        manifest_scope=(
            "full raw tree plus training and checks phase manifests; "
            "checkpoint bodies independently streamed"
        ),
        bodies=stored,
        free_bytes_observed=v.f_bavail * v.f_frsize,
    )


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True))
