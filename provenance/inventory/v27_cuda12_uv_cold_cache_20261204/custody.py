"""Retire exactly two old uv package payloads, only after verified Mac escrow."""

import argparse
import fcntl
import hashlib
import importlib.util
import json
import os
import re
import stat
import subprocess
import time
from email.parser import BytesParser
from pathlib import Path

BACK = Path("/home/ryospiralarchitect/rw_artifact_backup/ltws-v27-cuda12-uv-20261204")
UV = Path("/home/ryospiralarchitect/scratch/local-doc-triage-20260825/.cache/uv")
PACK = (
    ("-OpVU6HSliL1PlFG", "nvidia-cudnn-cu12", "9.9.0.52"),
    ("gz4cL468FDBDSrsF", "nvidia-cublas-cu12", "12.9.0.13"),
)
ARCH = "cuda12-uv-pair.tar.zst"
LIB_SHA = "9607af686e587092acfc80b5bc3a3a0dbd67c314730520445d6b422fa783bb9b"


def need(cond, msg):
    if not cond:
        raise ValueError(msg)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def helpers():
    path = BACK / "retire.py"
    need(not path.is_symlink() and digest(path) == LIB_SHA, "unverified holder/dirfd helpers")
    spec = importlib.util.spec_from_file_location("v27_prior_uv_custody", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    need(mod.UV == UV, "wrong cache root")
    return mod


def save(path, obj):
    with path.open("xb") as f:
        f.write((json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n").encode())
        f.flush()
        os.fsync(f.fileno())


def targets():
    for body, name, ver in PACK:
        alias = f"wheels-v6/index/7a43e96c0bbcf368/{name}/{ver}-py3-none-manylinux_2_27_x86_64"
        yield "archive-v0/" + body, alias, name, ver


def inventory(h):
    out, roots, indices = {}, [], []
    for body, alias, name, ver in targets():
        h.pathsafe(UV / body)
        h.pathsafe((UV / alias).parent)
        roots += [body, alias, alias + ".http", alias + ".msgpack"]
        indices += [alias, alias + ".http", alias + ".msgpack"]
        dist = name.replace("-", "_") + "-" + ver + ".dist-info"
        need(
            {p.name for p in (UV / body).iterdir()} == {"nvidia", dist},
            "unexpected distribution roots",
        )
        need(
            not (UV / body / dist).is_symlink()
            and not (UV / body / dist / "METADATA").is_symlink(),
            "distribution link",
        )
        md = BytesParser().parsebytes((UV / body / dist / "METADATA").read_bytes())
        need(
            md.get_all("Name") == [name] and md.get_all("Version") == [ver], "distribution identity"
        )
        need((UV / body / dist / "RECORD").is_file(), "wheel record absent")
        links = subprocess.check_output(
            [
                "find",
                str(UV / "wheels-v6"),
                "-type",
                "l",
                "-lname",
                "*" + Path(body).name,
                "-print0",
            ]
        ).split(b"\0")
        need(
            [os.fsdecode(x) for x in links if x] == [str(UV / alias)], "additional version aliases"
        )
        for line in Path("/proc/self/mountinfo").read_text().splitlines():
            mount = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), line.split()[4])
            need(
                not h.path_under(mount, UV / body) and mount not in {str(UV / i) for i in indices},
                "nested mount",
            )

        def add(rel):
            path = UV / rel
            s = path.lstat()
            need(
                rel not in out
                and s.st_uid == os.geteuid()
                and s.st_dev == UV.stat().st_dev
                and "\n" not in rel,
                "wrong member, owner or device",
            )
            info = h.fingerprint(s)
            out[rel] = info
            if rel == alias:
                need(
                    stat.S_ISLNK(s.st_mode)
                    and s.st_nlink == 1
                    and path.resolve(strict=True) == UV / body,
                    "alias mismatch",
                )
                info["target"] = os.readlink(path)
            elif stat.S_ISDIR(s.st_mode):
                need(rel == body or rel.startswith(body + "/"), "unexpected directory")
                children = sorted(path.iterdir())
                need(
                    s.st_nlink == 2 + sum(stat.S_ISDIR(c.lstat().st_mode) for c in children),
                    "directory link count",
                )
                for c in children:
                    add(str(c.relative_to(UV)))
            else:
                need(stat.S_ISREG(s.st_mode) and s.st_nlink == 1, "not a single-link regular file")

        for rel in roots[-4:]:
            add(rel)
    need(len({(v["device"], v["inode"]) for v in out.values()}) == len(out), "shared inodes")
    return out, roots, indices


def go(args):
    h = helpers()
    for path in (UV, BACK, args.tmp, UV / ".lock"):
        h.pathsafe(path)
    need(
        Path(__file__).resolve() == BACK / "custody.py"
        and os.geteuid() != 0
        and all(x.stat().st_uid == os.geteuid() for x in (UV, BACK, args.tmp, UV / ".lock")),
        "owner or location",
    )
    need(
        args.tmp.parent == Path("/dev/shm")
        and re.fullmatch(r"ltws-v27-cuda12-uv\.[A-Za-z0-9]{8}", args.tmp.name)
        and args.tmp.stat().st_dev != UV.stat().st_dev
        and args.tmp.stat().st_mode & 0o077 == 0,
        "private tmpfs required",
    )
    archive = args.tmp / ARCH
    check, begin, journal, end = [
        BACK / n for n in ("VERIFIED.json", "STARTED.json", "UNLINKED.jsonl", "FINISHED.json")
    ]
    need(
        not any(os.path.lexists(p) for p in (begin, journal, end)),
        "prior or partial retirement: stop",
    )
    with (UV / ".lock").open("rb") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        holders = h.inspect_processes()
        entries, roots, indices = inventory(h)
        env = dict(os.environ, LC_ALL="C")
        env.pop("TAR_OPTIONS", None)
        if args.mode == "prepare":
            need(not check.exists() and not os.path.lexists(archive), "no overwrite")
            with archive.open("xb") as f:
                subprocess.run(
                    ["tar", "--sort=name", "--zstd", "-cf", "-", "-C", str(UV), "--", *roots],
                    stdout=f,
                    check=True,
                    env=env,
                )
                f.flush()
                os.fsync(f.fileno())
        h.pathsafe(archive)
        need(archive.stat().st_nlink == 1 and archive.is_file(), "archive regular")
        rawsha = digest(archive)
        if args.mode == "retire":
            need(
                rawsha == args.mac_sha and digest(check) == args.verify_sha,
                "Mac archive/inventory digest",
            )
        listed = subprocess.check_output(
            ["tar", "--zstd", "--quoting-style=literal", "-tf", str(archive)], env=env, text=True
        )
        names = [n.removesuffix("/") for n in listed.splitlines()]
        need(len(names) == len(set(names)) and set(names) == set(entries), "archive member census")
        subprocess.run(
            ["tar", "--compare", "--zstd", "--file", str(archive), "--directory", str(UV)],
            check=True,
            env=env,
        )
        holders = h.inspect_processes()
        need(inventory(h)[0] == entries, "cache changed during backup/verification")
        summary = dict(
            archive_sha256=rawsha,
            archive_bytes=archive.stat().st_size,
            roots=roots,
            members=len(entries),
            allocated_bytes=sum(v["allocated"] for v in entries.values()),
            inventory_sha256=hashlib.sha256(h.encode(entries)).hexdigest(),
        )
        if args.mode == "prepare":
            save(
                check,
                dict(
                    status="VERIFIED_NOT_REMOVED",
                    summary=summary,
                    inventory=entries,
                    holders=holders,
                ),
            )
            print(json.dumps(summary | {"verify_sha256": digest(check)}), flush=True)
            return
        prior = json.loads(check.read_bytes())
        need(
            prior["status"] == "VERIFIED_NOT_REMOVED"
            and prior["summary"] == summary
            and prior["inventory"] == entries,
            "verified inventory differs",
        )
        before = h.avail()
        rootfd = os.open(UV, h.DIR_FLAGS)
        try:
            save(
                begin,
                dict(
                    status="EXCLUSIVE_RETIREMENT",
                    time=time.time(),
                    available=before,
                    holders=holders,
                    verify_sha256=digest(check),
                    mac_archive_sha256=args.mac_sha,
                ),
            )
            order = indices + sorted(
                (k for k in entries if k not in indices), key=lambda s: (-len(Path(s).parts), s)
            )
            with journal.open("xb", buffering=0) as f:
                for i, rel in enumerate(order, 1):
                    old = entries[rel]
                    with h.parent_fd(rootfd, rel, entries) as (parent, name):
                        now = h.fingerprint(os.stat(name, dir_fd=parent, follow_symlinks=False))
                        if stat.S_ISDIR(old["mode"]):
                            need(
                                all(
                                    old[k] == now[k]
                                    for k in ("inode", "device", "uid", "gid", "mode")
                                )
                                and now["links"] == 2,
                                "directory changed",
                            )
                            os.rmdir(name, dir_fd=parent)
                        else:
                            need(
                                all(now[k] == v for k, v in old.items() if k != "target"),
                                "entry changed",
                            )
                            os.unlink(name, dir_fd=parent)
                    f.write(h.encode(dict(n=i, removed=rel)))
                    os.fsync(f.fileno())
            need(not any(os.path.lexists(UV / r) for r in roots), "roots remain")
            after = h.avail()
            save(
                end,
                dict(
                    status="PAIR_RETIRED_MAC_ARCHIVE_RETAINED",
                    time=time.time(),
                    summary=summary,
                    available_before=before,
                    available_after=after,
                    delta_bytes=after - before,
                ),
            )
            print(json.dumps(json.loads(end.read_bytes())), flush=True)
        finally:
            os.close(rootfd)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["prepare", "retire"])
    p.add_argument("--tmp", type=Path, required=True)
    p.add_argument("--mac-sha")
    p.add_argument("--verify-sha")
    go(p.parse_args())
