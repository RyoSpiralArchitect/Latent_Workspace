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
OUT = BASE / "latent-v27-nemo-shard4-retirement01-20261204"
PIN = "a7f7a1c75ffe5038cf8c6ffb05f30335590b06a089a1f7e22ee87b3d7ce3c9d9"
OID = "02a05716064ca298c767b7accf9aed9153f9e090eff4605b871de005ce7ce3a9"
NAME = "model-00004-of-00005.safetensors"
SIZE = 4907529456
PAST = "d9e8cd983d766993cba419bec3e2269a78d9547abb6220ad743166dddbce6f88"
REF = "refs/ltws/ledger/v27-nemo-shard4-prepared-20261204"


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
    inspector = OUT / "inspect_shard.py"
    check(
        digest(inspector) == PIN and digest(observed) == PAST,
        "original pinned inspector and candidate",
    )
    op = runpy.run_path(str(inspector))
    audit = op["inspect"]()
    previous = json.loads(observed.read_bytes())
    check(
        audit["candidates"] == [previous["candidates"][0]] and audit["selected"] == NAME,
        "unchanged candidate, pinned identities",
    )
    sha = op["NAMES"][4]
    alias = op["SNAP"] / NAME
    blob = op["CACHE"] / "blobs" / OID
    row, = audit["candidates"]
    check(
        sha == OID == audit["full_selected_local_sha256"]
        and row["blob_state"]["bytes"] == SIZE
        and str(alias) == row["alias"]
        and str(blob) == row["blob"]
        and audit["selected_aliases"] == [str(alias)],
        "only selected literal blob and snapshot alias",
    )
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
    archive = subprocess.check_output(["git", "show", f"{REF}:PREPARED.json"], cwd=OUT)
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
        protected(op) == checkpoint_stats and not list(op["SNAP"].glob("*.safetensors")),
        "V26 checkpoints untouched; no Nemo tensor alias remains",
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
            remaining_nemo_snapshot_shards=0,
            protected_v26_checkpoint_metadata_equal=True,
            local_tensor_backups_created=0,
            restore_url=audit["selected_url"],
        ),
    )


if __name__ == "__main__":
    main()
