"""Byte-exact escrow for exactly one historical transfer tar, not a cache cleaner."""

import argparse
import contextlib
import fcntl
import hashlib
import importlib.util
import json
import os
import shutil
import stat
import sys
import tarfile
from pathlib import Path

REV = "60a99aaf43164077157d64bf909b7b61143c6a6d"
REMOTE = Path("/home/ryospiralarchitect")
LOCAL = Path("/Users/ryohiga")
TRANSFER = REMOTE / "scratch/glyphprobe-t10-transfers"
NAME = "t10-llama32-3b-60a99aaf.tar"
SIBLING = "t10-smollm2-1p7b-effd688a.tar"
SIZE = 6434734080
EXPANDED = REMOTE / "scratch/glyphprobe-t10-models/llama32_3b_base_bf16" / REV
REPO = ".cache/huggingface/hub/models--mlx-community--Llama-3.2-3B-bf16"
RBACK = REMOTE / "rw_artifact_backup/ltws-v27-glyphprobe-transfer-20261204"
MBACK = LOCAL / "SpiralReality/backups/ltws-v27-glyphprobe-transfer-20261204"
FILES = [
    (
        "model-00001-of-00002.safetensors",
        61440,
        5368478882,
        "53c5d0d0bf614dd47699da0c3381565d9c29ffd20830dd0c0c41aec063ff0844",
    ),
    (
        "model-00002-of-00002.safetensors",
        5377658368,
        1057050089,
        "27918a4050dd52d318aadaa0f743d6aab0043a7ebc269ffda573c024541e4ff2",
    ),
]
AUDITOR_SHA = "9607af686e587092acfc80b5bc3a3a0dbd67c314730520445d6b422fa783bb9b"
CHUNK = 8 << 20


def need(condition, why):
    if not condition:
        raise ValueError(why)


def ident(s):
    return [
        s.st_dev,
        s.st_ino,
        s.st_mode,
        s.st_nlink,
        s.st_uid,
        s.st_size,
        s.st_mtime_ns,
        s.st_ctime_ns,
    ]


def regular(path):
    s = path.lstat()
    need(
        stat.S_ISREG(s.st_mode) and s.st_uid == os.getuid(),
        "not an owned ordinary file: " + str(path),
    )
    return s


def fsyncdir(path):
    with contextlib.ExitStack() as stack:
        d = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        stack.callback(os.close, d)
        os.fsync(d)


def save(path, obj):
    with path.open("x") as out:
        out.write(json.dumps(obj, sort_keys=True, indent=2) + "\n")
        out.flush()
        os.fsync(out.fileno())
    fsyncdir(path.parent)


def feed(f, n, *consumers):
    h = hashlib.sha256()
    while n:
        block = f.read(min(n, CHUNK))
        need(block, "unexpected EOF")
        for put in consumers:
            put(block)
        h.update(block)
        n -= len(block)
    return h.hexdigest()


def digest(path):
    s = regular(path)
    with path.open("rb") as f:
        result = feed(f, s.st_size)
        need(
            not f.read(1) and ident(s) == ident(os.fstat(f.fileno())) == ident(path.lstat()),
            "changed during hash",
        )
    return result


def parts():
    pos = 0
    for name, start, size, _ in FILES:
        yield "gaps", start - pos
        yield name, size
        pos = start + size
    yield "gaps", SIZE - pos


def private(path):
    s = path.stat()
    need(
        path.resolve(strict=True) == path
        and stat.S_ISDIR(s.st_mode)
        and s.st_uid == os.getuid() != 0
        and not s.st_mode & 0o077,
        "unsafe escrow dir",
    )


def snapshot(home, name, pin_digest):
    repo = home / REPO
    p = (repo / "snapshots" / REV / name).resolve(strict=True)
    need(
        p == repo / "blobs" / pin_digest and p.resolve(strict=True) == p,
        "unexpected pinned HF blob",
    )
    regular(p)
    return p


def capture(expected):
    private(RBACK)
    need(TRANSFER.resolve(strict=True) == TRANSFER, "unexpected transfer directory")
    src = TRANSFER / NAME
    meta = regular(src)
    need(meta.st_size == SIZE and meta.st_nlink == 1, "wrong tar body")
    sibling = ident(regular(TRANSFER / SIBLING))
    with src.open("rb") as f:
        with tarfile.open(fileobj=f, mode="r:") as tar:
            big = [(m.name, m.offset_data, m.size) for m in tar if m.isreg() and m.size > 16 << 20]
        need(
            big == [(REV + "/" + n, off, size) for n, off, size, _ in FILES],
            "unexpected tar layout",
        )
        f.seek(0)
        whole = hashlib.sha256()
        rows = []
        with (RBACK / "TAR_GAPS.bin").open("xb") as gaps:
            for name, size in parts():
                sinks = [whole.update] + ([gaps.write] if name == "gaps" else [])
                rows.append([name, size, feed(f, size, *sinks)])
            gaps.flush()
            os.fsync(gaps.fileno())
        need(
            not f.read(1)
            and whole.hexdigest() == expected
            and ident(meta) == ident(os.fstat(f.fileno())) == ident(src.lstat()),
            "tar changed or independent SHA mismatch",
        )
    survivors = {}
    for n, _, _, d in FILES:
        hf = snapshot(REMOTE, n, d)
        ex = EXPANDED / n
        need(
            ex.resolve(strict=True) == ex and regular(ex) and digest(ex) == d,
            "expanded shard mismatch",
        )
        same = hf.samefile(ex)
        need(
            (same or digest(hf) == d) and next(v[2] for v in rows if v[0] == n) == d,
            "payload mismatch",
        )
        survivors[n] = {"expanded": str(ex), "snapshot_blob": str(hf), "same_inode": same}
    m = dict(
        original=str(src),
        bytes=SIZE,
        sha256=expected,
        identity=ident(meta),
        allocated=meta.st_blocks * 512,
        untouched_sibling=sibling,
        segments=rows,
        furnace_survivors=survivors,
        gap_bytes=(RBACK / "TAR_GAPS.bin").stat().st_size,
        gaps_sha256=digest(RBACK / "TAR_GAPS.bin"),
    )
    save(RBACK / "FILE_LAYOUT.json", m)
    print(expected, m["gap_bytes"], flush=True)


def reconstruct(base, mode, target=None):
    private(base)
    regular(base / "FILE_LAYOUT.json")
    m = json.loads((base / "FILE_LAYOUT.json").read_bytes())
    need(
        (m["original"], m["bytes"]) == (str(TRANSFER / NAME), SIZE)
        and [list(x) for x in parts()] == [x[:2] for x in m["segments"]]
        and digest(base / "TAR_GAPS.bin") == m["gaps_sha256"],
        "wrong recovery layout",
    )
    h = hashlib.sha256()
    with contextlib.ExitStack() as stack:
        out = stack.enter_context(target.open("xb")) if target else None
        gaps = stack.enter_context((base / "TAR_GAPS.bin").open("rb"))
        for name, size, d in m["segments"]:
            if name == "gaps":
                f = gaps
            else:
                need(any(n == name and s == size and v == d for n, _, s, v in FILES), "wrong shard")
                if mode == "pin":
                    src = snapshot(LOCAL, name, d)
                    os.link(src, base / name, follow_symlinks=False)
                    need((base / name).samefile(src), "Mac pin is not a hardlink")
                p = (EXPANDED if base == RBACK else base) / name
                s = regular(p)
                need(s.st_size == size and p.resolve(strict=True) == p, "wrong survivor")
                f = stack.enter_context(p.open("rb"))
            need(feed(f, size, h.update, *([out.write] if out else [])) == d, "segment mismatch")
            if name != "gaps":
                need(
                    not f.read(1) and ident(s) == ident(os.fstat(f.fileno())) == ident(p.lstat()),
                    "shard changed",
                )
        need(not gaps.read(1) and h.hexdigest() == m["sha256"], "whole archive mismatch")
        if out:
            out.flush()
            os.fsync(out.fileno())
    return m


def retire(expected_mac, expected_tar):
    private(RBACK)
    mac = RBACK / "MAC_VERIFIED.json"
    need(digest(mac) == expected_mac, "unexpected Mac custody receipt")
    att = json.loads(mac.read_bytes())
    m = reconstruct(RBACK, "verify")
    need(
        att
        == dict(
            status="BYTE_EXACT_MAC_RECONSTRUCTION_WITH_PINNED_SHARDS",
            bytes=SIZE,
            sha256=expected_tar,
            layout_sha256=digest(RBACK / "FILE_LAYOUT.json"),
            pins=[n for n, *_ in FILES],
        )
        and expected_tar == m["sha256"],
        "Mac/remote reconstruction disagreement",
    )
    helper = RBACK / "retire.py"
    need(digest(helper) == AUDITOR_SHA, "altered process audit helper")
    spec = importlib.util.spec_from_file_location("old_auditor", helper)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.PROJECT = TRANSFER
    need(
        not any((RBACK / f).exists() for f in ("UNLINK_STARTED.json", "FINISHED.json")), "no retry"
    )
    need(TRANSFER.resolve(strict=True) == TRANSFER, "transfer directory changed")
    with contextlib.ExitStack() as stack:
        directory = os.open(TRANSFER, os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY)
        stack.callback(os.close, directory)
        fd = os.open(NAME, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
        with os.fdopen(fd, "rb") as f:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            need(
                ident(os.fstat(fd)) == m["identity"]
                and feed(f, SIZE) == expected_tar
                and not f.read(1),
                "original changed",
            )
            holders = mod.inspect_processes()
            s = os.stat(NAME, dir_fd=directory, follow_symlinks=False)
            need(
                ident(s) == ident(os.fstat(fd)) == m["identity"]
                and stat.S_ISREG(s.st_mode)
                and s.st_nlink == 1
                and ident(regular(TRANSFER / SIBLING)) == m["untouched_sibling"]
                and os.path.samestat(os.fstat(directory), TRANSFER.lstat()),
                "target or sibling changed",
            )
            before = shutil.disk_usage(TRANSFER).free
            save(
                RBACK / "UNLINK_STARTED.json",
                dict(
                    original=m["original"],
                    sha256=expected_tar,
                    mac_receipt_sha256=expected_mac,
                    process_audit=holders,
                    available_before=before,
                ),
            )
            need(
                ident(os.stat(NAME, dir_fd=directory, follow_symlinks=False)) == m["identity"],
                "target replaced",
            )
            os.unlink(NAME, dir_fd=directory)
            os.fsync(directory)
    after = shutil.disk_usage(TRANSFER).free
    need(
        not os.path.lexists(TRANSFER / NAME)
        and ident(regular(TRANSFER / SIBLING)) == m["untouched_sibling"],
        "post census",
    )
    save(
        RBACK / "FINISHED.json",
        dict(
            status="EXACTLY_ONE_RECOVERABLE_TRANSFER_TAR_RETIRED",
            removed=[str(TRANSFER / NAME)],
            sha256=expected_tar,
            bytes=SIZE,
            allocated=m["allocated"],
            mac_receipt_sha256=expected_mac,
            available_before=before,
            available_after=after,
            filesystem_delta_bytes=after - before,
            sibling_unchanged=True,
            shard_files_removed=0,
        ),
    )
    print(after, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["capture", "mac-pin", "retire", "restore"])
    p.add_argument("--tar-sha256")
    p.add_argument("--mac-receipt-sha256")
    p.add_argument("--new-file", type=Path)
    a = p.parse_args()
    os.umask(0o077)
    if a.operation == "capture":
        capture(a.tar_sha256)
    elif a.operation == "mac-pin":
        m = reconstruct(MBACK, "pin")
        need(m["sha256"] == a.tar_sha256, "independent SHA disagrees")
        save(
            MBACK / "MAC_VERIFIED.json",
            dict(
                status="BYTE_EXACT_MAC_RECONSTRUCTION_WITH_PINNED_SHARDS",
                bytes=SIZE,
                sha256=m["sha256"],
                layout_sha256=digest(MBACK / "FILE_LAYOUT.json"),
                pins=[n for n, *_ in FILES],
            ),
        )
    elif a.operation == "retire":
        retire(a.mac_receipt_sha256, a.tar_sha256)
    else:
        root = MBACK if sys.platform == "darwin" else RBACK
        need(
            a.new_file
            and a.new_file.is_absolute()
            and not os.path.lexists(a.new_file)
            and a.new_file.parent.resolve(strict=True) == a.new_file.parent
            and shutil.disk_usage(a.new_file.parent).free >= SIZE + (2 << 30),
            "new spacious destination required",
        )
        print(reconstruct(root, "restore", a.new_file)["sha256"])
