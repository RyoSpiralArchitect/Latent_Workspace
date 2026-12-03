"""One authorized Nemo shard on Furnace; no glob/recursive removal and no model calls."""

import hashlib
import json
import os
import runpy
import stat
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

BASE = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
OUT = BASE / "latent-v27-nemo-shard5-retirement01-20261203"
REPO = BASE / "worktrees/latent-v26-preservation-readout01-20261203"
REL = "provenance/inventory/v27_nemo_shard5_retirement01_20261203"
PIN = "e15351c507c999be765eccdd200820d5dc06183b3d25f4d52af0dd9d125e5407"
OID = "f41f0dd6989345ad1f29d6ab341cbf965bec0954bd90884913ff4cb1b8cc8402"
NAME = "model-00005-of-00005.safetensors"
SIZE = 4907496272
PAST = "d9e8cd983d766993cba419bec3e2269a78d9547abb6220ad743166dddbce6f88"
REF = "refs/ltws/ledger/v27-nemo-shard5-prepared-20261203"


def check(ok, why):
    if not ok:
        raise ValueError(why)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def now():
    return datetime.now(UTC).isoformat()


def sync_dir(path):
    fd = os.open(path, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def publish(name, data):
    with (OUT / name).open("x") as f:
        json.dump(data, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    sync_dir(OUT)


def protected(op):
    folder = BASE / "latent-v26-phase-b01-20261202/checkpoints"
    return {k: op["state"](folder / k) for k in ("arm_A_step32.pt", "arm_B_step32.pt")}


def main():
    check(Path.cwd() == OUT == OUT.resolve(strict=True), "exact non-symlink stage")
    observed = OUT / "OBSERVED.json"
    inspector = OUT / "inspect.py"
    check(
        digest(inspector) == PIN and digest(observed) == PAST,
        "original pinned inspector and candidate",
    )
    op = runpy.run_path(str(inspector))
    audit = op["inspect"]()
    previous = json.loads(observed.read_bytes())
    check(
        audit["candidates"] == previous["candidates"] and audit["smallest"] == NAME,
        "unchanged candidate, pinned identities",
    )
    sha = op["NAMES"][5]
    alias = op["SNAP"] / NAME
    blob = op["CACHE"] / "blobs" / OID
    row = audit["candidates"][1]
    check(
        sha == OID == audit["full_selected_local_sha256"]
        and row["blob_state"]["bytes"] == SIZE
        and str(alias) == row["alias"]
        and str(blob) == row["blob"]
        and audit["selected_aliases"] == [str(alias)],
        "only selected literal blob and snapshot alias",
    )
    standby = audit["candidates"][0]
    checkpoint_stats = protected(op)
    if sys.argv[1:] == ["prepare"]:
        publish(
            "PREPARED.json",
            dict(
                status="PREPARED_NOT_DELETED",
                timestamp_utc=now(),
                audit=audit,
                protected=checkpoint_stats,
                helper_sha256=digest(Path(__file__)),
                inspection_sha256=PIN,
                prior_observed_sha256=PAST,
                removed_if_executed=[str(alias), str(blob)],
                backup="No local tensor backup; restore via the pinned URL and SHA-256.",
            ),
        )
        return
    check(len(sys.argv) == 3 and sys.argv[1] == "execute", "explicit execute <ledger SHA-256> only")
    pre = OUT / "PREPARED.json"
    check(digest(pre) == sys.argv[2], "prepared checksum")
    archive = subprocess.check_output(["git", "show", f"{REF}:{REL}/PREPARED.json"], cwd=REPO)
    check(archive == pre.read_bytes(), "immutable Furnace Git pre-removal ledger")
    doc = json.loads(archive)
    check(
        doc["audit"]["candidates"] == audit["candidates"]
        and doc["protected"] == checkpoint_stats
        and doc["helper_sha256"] == digest(Path(__file__)),
        "no drift since preparation",
    )
    before = os.statvfs(blob.parent)
    bfree = before.f_frsize * before.f_bavail
    publish(
        "STARTED.json",
        dict(
            when=now(),
            prepared_sha256=sys.argv[2],
            before_bytes=bfree,
            validated_sha256=OID,
            only_remove=doc["removed_if_executed"],
            git_ledger_ref=REF,
        ),
    )
    check(not os.path.lexists(OUT / "FINISHED.json"), "one shot")
    check(
        op["state"](alias) == row["alias_state"]
        and op["state"](blob) == row["blob_state"]
        and alias.resolve(strict=True) == blob == blob.resolve(strict=True)
        and stat.S_ISREG(blob.lstat().st_mode)
        and blob.lstat().st_nlink == 1,
        "final paths",
    )
    e = subprocess.run(["fuser", str(blob)], capture_output=True)
    check((e.returncode, e.stdout, e.stderr) == (1, b"", b""), "still unused")
    alias.unlink()
    blob.unlink()
    sync_dir(alias.parent)
    sync_dir(blob.parent)
    check(not os.path.lexists(blob) and not os.path.lexists(alias), "absence")
    check(
        op["state"](Path(standby["blob"])) == standby["blob_state"]
        and op["state"](Path(standby["alias"])) == standby["alias_state"]
        and protected(op) == checkpoint_stats,
        "shard 4 and both V26 checkpoints untouched",
    )
    after = os.statvfs(blob.parent)
    afree = after.f_frsize * after.f_bavail
    publish(
        "FINISHED.json",
        dict(
            status="EXACTLY_ONE_NEMO_CACHE_SHARD_EVICTED",
            timestamp_utc=now(),
            before_bytes=bfree,
            after_bytes=afree,
            observed_change_bytes=afree - bfree,
            removed_blob_allocated_bytes=row["blob_state"]["allocated_bytes"],
            removed_blob_bytes=SIZE,
            removed_blobs=1,
            removed_aliases=1,
            sha256=OID,
            prepared_sha256=sys.argv[2],
            retained_nemo_shard="4",
            protected_v26_checkpoint_metadata_equal=True,
            local_tensor_backups_created=0,
            restore_url=audit["selected_url"],
        ),
    )


if __name__ == "__main__":
    main()
