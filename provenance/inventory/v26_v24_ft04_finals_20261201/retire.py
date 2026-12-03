"""Retire exactly the two V24 FT04 final bodies after their completed readout (V26 L1).

Ryō chose lifecycle L1 on 2026-12-01: free disk for V26 Phase B's two arms by
retiring V24 FT04's inline_step32.pt and workspace_step32.pt. Both arms
completed, their only planned consumer (the V24 recruitment readout) completed,
and no pending plan loads them. They are NOT duplicated anywhere: this deletes
their only tensor bytes. Receipts, state fingerprints and results stay.

Inventory first, publish it, then execute with its exact digest and commit.
Fingerprints/receipts are NOT a backup. No directory removal and no retry.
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
FT04 = ROOT / "latent-v24-recruitment-ft04-20261023"
READOUT = ROOT / "latent-v24-recruitment-readout01-20261027"
V23 = ROOT / "latent-v23-preservation-ft01-20261022"
TARGETS = [
    (
        FT04 / "checkpoints/inline_step32.pt",
        29004413900,
        "a906d6dcfe8d4ced05bcc76580f807b155a3ff98167b186d4eaebaad0bf6d468",
        FT04 / "raw/inline/CHECKPOINT_inline_step32.pt.json",
    ),
    (
        FT04 / "checkpoints/workspace_step32.pt",
        29004413900,
        "2b62622f1702384a718662d975181540b13618ddfde0dedc80166ff1523d688f",
        FT04 / "raw/workspace/CHECKPOINT_workspace_step32.pt.json",
    ),
]
KEPT = [
    (V23 / "checkpoints/off_step32.pt", 29004418636),
    (V23 / "checkpoints/on_step32.pt", 29004428108),
]
STATUSES = {
    FT04 / "training/FINISHED.json": "V24_ROUTE_FT_32_EACH_COMPLETE_NOT_QUALITY",
    FT04 / "raw/inline/FINISHED.json": "V24_RECRUITMENT_INLINE_COMPLETE",
    FT04 / "raw/workspace/FINISHED.json": "V24_RECRUITMENT_WORKSPACE_COMPLETE",
    READOUT / "raw/FINISHED.json": "V24_RECRUITMENT_READOUT_COMPLETE_NOT_QUALITY",
}
EVIDENCE = [
    FT04 / "SOURCE_SEAL.json",
    FT04 / "raw/inline/STATE_inline_step32.pt.json",
    FT04 / "raw/workspace/STATE_workspace_step32.pt.json",
    READOUT / "SOURCE_SEAL.json",
    *STATUSES,
]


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


def gates():
    for path, status in STATUSES.items():
        require(read(path)["status"] == status, f"Completed: {path.name} {status}")
    return [identity(p, n) for p, n in KEPT]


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
        kept = gates()
        entries = []
        for path, size, expected, receipt in TARGETS:
            print(f"hashing {path}", flush=True)
            before = identity(path, size)
            require(digest(path) == expected, "Recorded checkpoint full SHA256")
            require(identity(path, size) == before, "Static body")
            checkpoint = read(receipt)
            require(
                checkpoint["sha256"] == expected
                and checkpoint["bytes"] == size
                and checkpoint["completed_steps"] == 32,
                "Checkpoint receipt",
            )
            entries.append(
                dict(
                    **before,
                    sha256=expected,
                    checkpoint_receipt=checkpoint,
                    receipt_path=str(receipt),
                    receipt_sha256=digest(receipt),
                )
            )
        write(
            args.output / "INVENTORY.json",
            dict(
                schema="ltws-v26-v24-ft04-finals-v1",
                targets=entries,
                retained=kept,
                evidence={str(p): dict(sha256=digest(p), bytes=p.stat().st_size) for p in EVIDENCE},
                total_bytes=sum(e["bytes"] for e in entries),
                reason=(
                    "Ryō chose V26 lifecycle L1 (2026-12-01). Both FT04 arms and their only "
                    "planned consumer, the V24 recruitment readout, completed; no pending plan "
                    "on main or the V24/V25/V26 branches loads these bodies."
                ),
                consequence=(
                    "Their only tensor bytes. Any future FT04 replay, readout or continuation "
                    "would need retraining from original Mistral at source 4b69c6b0."
                ),
                excluded=(
                    "Original Mistral, V23 off/on step32, every other body, all receipts and "
                    "results, data and every other project."
                ),
                recoverability=(
                    "No weight backup. Git preserves metadata/hashes, not recoverable tensor bytes."
                ),
                utc=datetime.datetime.now(datetime.UTC).isoformat(),
                available_before_bytes=shutil.disk_usage(ROOT).free,
            ),
        )
        return
    require(re.fullmatch(r"[0-9a-f]{40}", args.published_commit or ""), "Published commit")
    ledger_path = args.output / "INVENTORY.json"
    require(digest(ledger_path) == args.ledger_sha256, "Pinned published ledger")
    ledger = read(ledger_path)
    require(len(ledger["targets"]) == len(TARGETS) == 2, "Exactly two targets")
    require(not (args.output / "DELETE_STARTED.json").exists(), "No repeat attempt")
    require(gates() == ledger["retained"], "Retained files stable")
    for path, info in ledger["evidence"].items():
        require(digest(Path(path)) == info["sha256"], "Historical evidence unchanged")
    # Validate every body before deleting any. Revalidate identity immediately before unlink.
    for expected, (path, size, sha, _) in zip(ledger["targets"], TARGETS, strict=True):
        require(
            {k: expected[k] for k in identity(path, size)} == identity(path, size), "Static target"
        )
        require(expected["path"] == str(path) and expected["sha256"] == sha, "Exact allowlist")
        print(f"hashing {path}", flush=True)
        require(digest(path) == sha, "Final full SHA256")
    before = shutil.disk_usage(ROOT).free
    write(
        args.output / "DELETE_STARTED.json",
        dict(
            ledger_sha256=args.ledger_sha256,
            published_commit=args.published_commit,
            script_sha256=digest(Path(__file__)),
            targets=ledger["targets"],
            utc=datetime.datetime.now(datetime.UTC).isoformat(),
        ),
    )
    for index, (expected, (path, size, _, _)) in enumerate(
        zip(ledger["targets"], TARGETS, strict=True)
    ):
        require(
            {k: expected[k] for k in identity(path, size)} == identity(path, size),
            "Pre-unlink identity",
        )
        path.unlink()  # One explicit validated file; no parent directory operation.
        write(
            args.output / f"DELETED_{index}.json", dict(path=str(path), sha256=expected["sha256"])
        )
    require(gates() == ledger["retained"], "Retained weights unchanged")
    write(
        args.output / "DELETE_FINISHED.json",
        dict(
            status="RETIRED_V24_FT04_FINALS_FOR_V26_PHASE_B",
            files_deleted=2,
            bytes_deleted=ledger["total_bytes"],
            available_before_bytes=before,
            available_after_bytes=shutil.disk_usage(ROOT).free,
            utc=datetime.datetime.now(datetime.UTC).isoformat(),
            recoverability=ledger["recoverability"],
            published_commit=args.published_commit,
        ),
    )
    print(json.dumps(read(args.output / "DELETE_FINISHED.json")), flush=True)


if __name__ == "__main__":
    main()
