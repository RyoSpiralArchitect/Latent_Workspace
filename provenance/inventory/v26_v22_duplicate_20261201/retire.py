"""Retire exactly one duplicate body: V22 training_step32.pt, whose state V23 P-off holds.

V23 P-off (off_step32.pt) reproduced V22's complete final owner state: native
weights, CPU masters, optimizer, buffers, RNG, execution, steps, tokens and all
32 history entries have equal fingerprints. Only the payload's bound run
contract differs (each checkpoint names its own run), so the files differ.

Inventory first and publish it; execute only with its exact digest and commit,
and only on Ryō's explicit decision. Before any unlink the script rehashes both
the target and its retained twin against their original receipts and rechecks
the equal fingerprints. Fingerprints are NOT a backup: Git keeps metadata and
hashes, not tensor bytes. No directory removal, no retry.
"""

import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
from pathlib import Path

ROOT = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
V22 = ROOT / "latent-v22-full-ft-recovery01-20261021"
V23 = ROOT / "latent-v23-preservation-ft01-20261022"
TARGET = (
    V22 / "checkpoints/training_step32.pt",
    29004418636,
    "cdf605b8740a45d16d03f8e375497ad0dabd45e8548bae2733057eee83675c68",
    V22 / "raw/train_b/CHECKPOINT_training_step32.pt.json",
    V22 / "raw/train_b/STATE_training_step32.pt.json",
)
TWIN = (
    V23 / "checkpoints/off_step32.pt",
    29004418636,
    "cda148aa85193e9509575e16687e97e8a55ce8e45e71f73a620c26c7257ec5a1",
    V23 / "raw/off/CHECKPOINT_off_step32.pt.json",
    V23 / "raw/off/STATE_off_step32.pt.json",
)
FIELDS = (
    "buffers",
    "completed_steps",
    "execution",
    "history",
    "masters",
    "native",
    "optimizer",
    "rng",
    "tokens_seen",
)


def require(ok, why):
    if not ok:
        raise ValueError(why)


def read(path):
    return json.loads(path.read_text())


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, value):
    with path.open("x") as f:
        json.dump(value, f, indent=2, sort_keys=True)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def identity(path, size):
    require(path.is_absolute() and path.resolve() == path, "Canonical path")
    require(not any(p.is_symlink() for p in (path, *path.parents)), "No symlinks")
    s = path.lstat()
    require(
        stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_size == size, "Regular one-link body"
    )
    return dict(
        path=str(path),
        bytes=s.st_size,
        inode=s.st_ino,
        device=s.st_dev,
        mtime_ns=str(s.st_mtime_ns),
        ctime_ns=str(s.st_ctime_ns),
        links=s.st_nlink,
    )


def body(entry, *, full_hash):
    path, size, sha, receipt, state = entry
    before = identity(path, size)
    checkpoint = read(receipt)
    require(checkpoint["sha256"] == sha and checkpoint["bytes"] == size, "Checkpoint receipt")
    require(checkpoint["completed_steps"] == 32, "Completed step-32 body")
    if full_hash:
        print(f"hashing {path}", flush=True)
        require(digest(path) == sha, "Recorded checkpoint full SHA256")
        require(identity(path, size) == before, "Static body")
    return dict(
        **before,
        sha256=sha,
        checkpoint_receipt=checkpoint,
        receipt_sha256=digest(receipt),
        state_receipt_sha256=digest(state),
    )


def same_state():
    a, b = read(TARGET[4]), read(TWIN[4])
    require(all(a[k] == b[k] for k in FIELDS) and set(a) == set(b) == set(FIELDS), "Equal state")
    require(
        read(V23 / "raw/off/FINISHED.json")["status"] == "V23_PRESERVATION_OFF_COMPLETE",
        "V23 P-off completed",
    )
    return {k: a[k] for k in FIELDS if k != "history"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["inventory", "execute"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ledger-sha256")
    parser.add_argument("--published-commit")
    args = parser.parse_args()
    require(args.output.is_absolute(), "Explicit evidence destination")
    if args.mode == "inventory":
        args.output.mkdir(exist_ok=False)
        fingerprint = same_state()
        target, twin = body(TARGET, full_hash=True), body(TWIN, full_hash=True)
        write(
            args.output / "INVENTORY.json",
            dict(
                schema="ltws-v26-v22-duplicate-v1",
                target=target,
                retained_twin=twin,
                equal_state_fingerprint=fingerprint,
                reason=(
                    "V23 P-off reproduced V22's complete final owner state; this body is the "
                    "duplicate. Only the payload's bound run contract differs."
                ),
                consequence=(
                    "Scripts that restore this exact file under V22's run contract (V22 "
                    "comparison, causality, diagnostics; V23 state factorial) can no longer "
                    "replay byte for byte. Their sealed results are unchanged."
                ),
                excluded="Every other file: original Mistral, V23 off/on, V24 bodies, data.",
                recoverability="No weight backup here beyond the retained twin's equal state.",
                utc=datetime.datetime.now(datetime.UTC).isoformat(),
                available_before_bytes=shutil.disk_usage(ROOT).free,
            ),
        )
        return
    require(re.fullmatch(r"[0-9a-f]{40}", args.published_commit or ""), "Published commit")
    ledger_path = args.output / "INVENTORY.json"
    require(digest(ledger_path) == args.ledger_sha256, "Pinned published ledger")
    ledger = read(ledger_path)
    require(not (args.output / "DELETE_STARTED.json").exists(), "No repeat attempt")
    require(same_state() == ledger["equal_state_fingerprint"], "Equal state unchanged")
    require(body(TWIN, full_hash=True) == ledger["retained_twin"], "Retained twin intact")
    require(body(TARGET, full_hash=True) == ledger["target"], "Exact target")
    before = shutil.disk_usage(ROOT).free
    write(
        args.output / "DELETE_STARTED.json",
        dict(
            ledger_sha256=args.ledger_sha256,
            published_commit=args.published_commit,
            script_sha256=digest(Path(__file__)),
            target=ledger["target"],
            utc=datetime.datetime.now(datetime.UTC).isoformat(),
        ),
    )
    path, size = TARGET[0], TARGET[1]
    expected = ledger["target"]
    require({k: expected[k] for k in identity(path, size)} == identity(path, size), "Pre-unlink")
    path.unlink()  # One explicit validated file; no parent directory operation.
    require(body(TWIN, full_hash=False) == ledger["retained_twin"], "Twin unchanged")
    write(
        args.output / "DELETE_FINISHED.json",
        dict(
            status="RETIRED_V22_DUPLICATE_OF_V23_P_OFF",
            files_deleted=1,
            bytes_deleted=size,
            available_before_bytes=before,
            available_after_bytes=shutil.disk_usage(ROOT).free,
            utc=datetime.datetime.now(datetime.UTC).isoformat(),
            published_commit=args.published_commit,
        ),
    )
    print(json.dumps(read(args.output / "DELETE_FINISHED.json")), flush=True)


if __name__ == "__main__":
    main()
