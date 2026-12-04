"""One exact cold uv package retirement, never a general cache cleaner.

Run as the Furnace cache owner (never root). Pass the digest independently read from
the recovered Mac archive. --verify-only writes a separate, exclusive verification
inventory; --retire repeats the archive, holder and physical checks. Neither mode
extracts or deletes the backup, touches a venv, discovers removal targets by glob,
or changes permissions. A partial retirement has a per-entry journal; never resume
it automatically. The process audit covers all observable same-user tasks and fails
closed on inaccessible peer user workloads; privileged OS services are not fully
observable by an ordinary user. A cooperative lock does not stop arbitrary root
or shell writers: run only during an operator-owned quiet period.
"""

import argparse
import contextlib
import csv
import fcntl
import hashlib
import json
import os
import pwd
import re
import stat
import subprocess
import tarfile
import time
from email import policy
from email.parser import BytesParser
from pathlib import Path, PurePosixPath

PROJECT = Path("/home/ryospiralarchitect/scratch/local-doc-triage-20260825")
UV = PROJECT / ".cache/uv"
BODY = "archive-v0/fioH5WAQbseqplnH"
ALIAS = "wheels-v6/index/7a43e96c0bbcf368/paddlepaddle-gpu/3.3.1-cp311-cp311-linux_x86_64"
INDEX = (ALIAS, ALIAS + ".http", ALIAS + ".msgpack")
BACKUP = Path("/home/ryospiralarchitect/rw_artifact_backup/ltws-v27-paddle-uv-20261204")
ARCHIVE = BACKUP / "paddle-3.3.1.tar.zst"
CHECK = BACKUP / "PADDLE_VERIFIED.json"
START = BACKUP / "PADDLE_RETIRE_STARTED.json"
JOURNAL = BACKUP / "PADDLE_UNLINKED.jsonl"
END = BACKUP / "PADDLE_RETIRE_FINISHED.json"
FAILED = BACKUP / "PADDLE_RETIRE_FAILED.json"
DIR_FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC


def need(ok, message):
    if not ok:
        raise ValueError(message)


def encode(obj):
    return (json.dumps(obj, separators=(",", ":"), sort_keys=True) + "\n").encode()


def receipt(path, data):
    with path.open("xb") as fp:
        fp.write(encode(data))
        fp.flush()
        os.fsync(fp.fileno())
    fd = os.open(BACKUP, DIR_FLAGS)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def fingerprint(s):
    return dict(
        device=s.st_dev,
        inode=s.st_ino,
        mode=s.st_mode,
        links=s.st_nlink,
        uid=s.st_uid,
        gid=s.st_gid,
        size=s.st_size,
        allocated=512 * s.st_blocks,
        mtime_ns=s.st_mtime_ns,
        ctime_ns=s.st_ctime_ns,
    )


def pathsafe(p):
    need(p.is_absolute() and p.resolve(strict=True) == p, f"nonliteral path: {p}")


def path_under(text, root):
    text = text.removesuffix(" (deleted)")
    return text == str(root) or text.startswith(str(root) + "/")


def mounts():
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        raw = re.sub(r"\\([0-7]{3})", lambda m: chr(int(m[1], 8)), line.split()[4])
        need(
            not path_under(raw, UV / BODY) and all(raw != str(UV / r) for r in INDEX),
            "mount inside a retirement target: " + raw,
        )


def inventory():
    mounts()
    pathsafe(UV)
    pathsafe(UV / BODY)
    pathsafe((UV / ALIAS).parent)
    owner, device = os.geteuid(), UV.stat().st_dev
    need(owner != 0 and owner == UV.stat().st_uid, "ordinary cache owner required")
    out = {}

    def add(rel):
        path = UV / rel
        s = path.lstat()
        need(s.st_dev == device and s.st_uid == owner, "unexpected owner/device: " + rel)
        info = fingerprint(s)
        out[rel] = info
        if rel == ALIAS:
            need(
                stat.S_ISLNK(s.st_mode)
                and s.st_nlink == 1
                and path.resolve(strict=True) == UV / BODY,
                "unexpected uv alias target",
            )
            info["target"] = os.readlink(path)
        elif stat.S_ISDIR(s.st_mode):
            need(rel == BODY or rel.startswith(BODY + "/"), "unexpected directory: " + rel)
            children = sorted(os.scandir(path), key=lambda e: e.name)
            need(
                s.st_nlink == 2 + sum(e.is_dir(follow_symlinks=False) for e in children),
                "unexpected directory hard links: " + rel,
            )
            for e in children:
                add(rel + "/" + e.name)
        else:
            need(
                stat.S_ISREG(s.st_mode)
                and s.st_nlink == 1
                and (rel in INDEX[1:] or rel.startswith(BODY + "/")),
                "refuse hard link, special file or unexpected symlink: " + rel,
            )

    for rel in (BODY, *INDEX):
        add(rel)
    need(len(out) > 4 and stat.S_ISDIR(out[BODY]["mode"]), "empty/unexpected archive tree")
    need(len({(v["device"], v["inode"]) for v in out.values()}) == len(out), "duplicate inode")
    dist = "paddlepaddle_gpu-3.3.1.dist-info"
    wheel_roots = {
        "paddle",
        "paddlepaddle_gpu-3.3.1.data",
        dist,
        "_foo.cpython-311-x86_64-linux-gnu.so",
    }
    need({p.name for p in (UV / BODY).iterdir()} == wheel_roots, "unexpected Paddle package roots")
    for name in wheel_roots:
        mode = out[BODY + "/" + name]["mode"]
        need(
            stat.S_ISREG(mode) if name.endswith(".so") else stat.S_ISDIR(mode),
            "Paddle root type: " + name,
        )
    for name in ("METADATA", "RECORD"):
        need(
            stat.S_ISREG(out[BODY + "/" + dist + "/" + name]["mode"]),
            "missing versioned distribution member: " + name,
        )
    root = UV / BODY / dist
    metadata = BytesParser(policy=policy.default).parsebytes((root / "METADATA").read_bytes())
    names, versions = metadata.get_all("Name", []), metadata.get_all("Version", [])
    need(
        len(names) == 1
        and re.sub(r"[-_.]+", "-", str(names[0]).lower()) == "paddlepaddle-gpu"
        and [str(v) for v in versions] == ["3.3.1"],
        "unexpected distribution name/version",
    )
    # Retain wheel RECORD as authored. No install/uninstall path from RECORD is executed.
    with (root / "RECORD").open(newline="", encoding="utf-8") as f:
        wheel = list(csv.reader(f, strict=True))
    need(
        all(len(r) == 3 for r in wheel)
        and all(
            sum(row[0] == dist + "/" + n for row in wheel) == 1 for n in ("METADATA", "RECORD")
        ),
        "invalid Paddle wheel RECORD identity",
    )
    return out


def service_fields(*args):
    result = subprocess.check_output(args, text=True, timeout=8)
    return dict(line.split("=", 1) for line in result.splitlines() if "=" in line)


def infrastructure_only(proc, uid, args):
    """Only the OS-attested manager/PAM helper and SSH transport; never their workload children."""
    if proc.stat().st_uid != uid:
        return False
    name = (proc / "comm").read_text().strip()
    parent = int(re.search(r"^PPid:\s*(\d+)$", (proc / "status").read_text(), re.M)[1])
    cgroup = (proc / "cgroup").read_text().strip()
    base = f"/user.slice/user-{uid}.slice"
    if cgroup == f"0::{base}/user@{uid}.service/init.scope":
        unit = service_fields(
            "systemctl",
            "show",
            f"user@{uid}.service",
            "-p",
            "MainPID",
            "-p",
            "FragmentPath",
            "-p",
            "ControlGroup",
        )
        if (
            unit.get("FragmentPath") != "/usr/lib/systemd/system/user@.service"
            or unit.get("ControlGroup") != f"{base}/user@{uid}.service"
        ):
            return False
        manager = int(unit["MainPID"])
        return (
            name == "systemd"
            and int(proc.name) == manager
            and parent == 1
            and args == ["/usr/lib/systemd/systemd", "--user"]
        ) or (name == "(sd-pam)" and parent == manager and args == ["(sd-pam)"])
    session = re.fullmatch(rf"0::{base}/session-(\d+)\.scope", cgroup)
    user = pwd.getpwuid(uid).pw_name
    if (
        not session
        or name != "sshd-session"
        or [arg.rstrip() for arg in args] != [f"sshd-session: {user}@notty"]
    ):
        return False
    details = service_fields(
        "loginctl",
        "show-session",
        session[1],
        "-p",
        "User",
        "-p",
        "Scope",
        "-p",
        "Service",
        "-p",
        "Remote",
        "-p",
        "Leader",
    )
    if details != {
        "User": str(uid),
        "Scope": f"session-{session[1]}.scope",
        "Remote": "yes",
        "Service": "sshd",
        "Leader": str(parent),
    }:
        return False
    leader = Path("/proc") / str(parent)
    daemon = service_fields(
        "systemctl", "show", "ssh.service", "-p", "MainPID", "-p", "FragmentPath"
    )
    return (
        leader.stat().st_uid == 0
        and (leader / "comm").read_text().strip() == "sshd-session"
        and daemon.get("FragmentPath") == "/usr/lib/systemd/system/ssh.service"
        and re.search(r"^PPid:\s*(\d+)$", (leader / "status").read_text(), re.M)[1]
        == daemon.get("MainPID")
    )


def inspect_processes():
    """Reject holders, mapped objects, project cwd, or package jobs from another cwd."""
    uid, mine = os.geteuid(), str(os.getpid())
    checked, infrastructure = [], []
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or p.name == mine:
            continue
        try:
            puid = p.stat().st_uid
            cmd = (p / "cmdline").read_bytes().split(b"\0")
            args = [os.fsdecode(v) for v in cmd if v]
            if not args:
                continue  # kernel thread or zombie
            # Metadata for privileged system daemons is not generally readable.
            # Do not ignore an explicit path or known Paddle job even on those.
            direct = any(str(PROJECT) + "/" in v or v == str(PROJECT) for v in args)
            need(not direct, f"PID {p.name} references project in argv")
            if puid < 1000 and puid != uid:
                need(
                    not any("paddlepaddle" in v.lower() for v in args),
                    f"privileged Paddle consumer: {p.name}",
                )
                continue
            try:
                links = [os.readlink(p / "cwd"), os.readlink(p / "exe")]
                for fd in (p / "fd").iterdir():
                    try:
                        links.append(os.readlink(fd))
                    except FileNotFoundError:
                        pass
                need(
                    not any(path_under(v, PROJECT) for v in links),
                    f"PID {p.name} holds project cwd, executable or fd",
                )
                maps = (p / "maps").read_text(errors="replace")
                need(str(PROJECT) + "/" not in maps, f"PID {p.name} has mapped project files")
                env = (p / "environ").read_bytes().split(b"\0")
                for field in env:
                    name, _, value = field.partition(b"=")
                    if name in {
                        b"VIRTUAL_ENV",
                        b"UV_CACHE_DIR",
                        b"PIP_CACHE_DIR",
                        b"CARGO_TARGET_DIR",
                        b"UV_PROJECT",
                        b"UV_PROJECT_ENVIRONMENT",
                    }:
                        need(
                            not path_under(os.fsdecode(value), PROJECT),
                            f"PID {p.name} has active project environment",
                        )
                checked.append(int(p.name))
            except PermissionError:
                if infrastructure_only(p, uid, args):
                    infrastructure.append(int(p.name))
                    continue
                raise ValueError(f"cannot inspect live non-system task {p.name}") from None
        except (FileNotFoundError, ProcessLookupError):
            continue
    return {
        "inspected_user_pids": sorted(checked),
        "os_attested_session_infrastructure_only": sorted(infrastructure),
        "excluded": "kernel/zombies, privileged system daemons",
    }


def archive_verify(expected, entries):
    pathsafe(ARCHIVE)
    attrs = ARCHIVE.stat()
    need(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1, "backup must be an ordinary file")
    with ARCHIVE.open("rb") as archive:
        h = hashlib.sha256()
        while buf := archive.read(4 << 20):
            h.update(buf)
        need(h.hexdigest() == expected, "backup differs from independent expected SHA256")
        archive.seek(0)
        env = os.environ.copy()
        env.pop("TAR_OPTIONS", None)
        env["LC_ALL"] = "C"
        dec = subprocess.Popen(["zstd", "-dcq"], stdin=archive, stdout=subprocess.PIPE, env=env)
        try:
            seen = set()
            with tarfile.open(fileobj=dec.stdout, mode="r|") as tar:
                for member in tar:
                    name = member.name.removeprefix("./").removesuffix("/")
                    need(
                        name == str(PurePosixPath(name))
                        and ".." not in PurePosixPath(name).parts
                        and not name.startswith("/")
                        and name in entries
                        and name not in seen,
                        "unsafe, unplanned or duplicate TAR member: " + name,
                    )
                    seen.add(name)
                    info = entries[name]
                    if stat.S_ISLNK(info["mode"]):
                        need(
                            name == ALIAS and member.issym() and member.linkname == info["target"],
                            "unexpected archive symlink",
                        )
                    elif stat.S_ISDIR(info["mode"]):
                        need(member.isdir(), "archive dir type: " + name)
                    else:
                        need(
                            member.isreg() and not member.islnk() and member.size == info["size"],
                            "archive regular-file type/size: " + name,
                        )
            # TAR ends before the zstd stream. Drain remaining padding so the decoder
            # can check its checksum and exit (avoid SIGPIPE/deadlock).
            while dec.stdout.read(1 << 20):
                pass
            need(dec.wait() == 0 and seen == set(entries), "archive census/decoder failure")
        finally:
            dec.stdout.close()
            if dec.poll() is None:
                dec.terminate()
                dec.wait()
        archive.seek(0)
        subprocess.run(
            ["tar", "--compare", "--zstd", "--file=-", "--directory", str(UV)],
            stdin=archive,
            env=env,
            check=True,
        )
        need(
            fingerprint(os.fstat(archive.fileno()))
            == fingerprint(attrs)
            == fingerprint(ARCHIVE.stat()),
            "archive changed during verification",
        )
    return attrs.st_size


@contextlib.contextmanager
def parent_fd(root_fd, rel, entries):
    fd = os.dup(root_fd)
    parts = PurePosixPath(rel).parts
    try:
        for i, part in enumerate(parts[:-1]):
            nxt = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = nxt
            expected = entries.get("/".join(parts[: i + 1]))
            if expected:
                actual = os.fstat(fd)
                need(
                    (actual.st_dev, actual.st_ino) == (expected["device"], expected["inode"]),
                    "parent directory replaced",
                )
        yield fd, parts[-1]
    finally:
        os.close(fd)


def avail():
    fs = os.statvfs(UV)
    return fs.f_bavail * fs.f_frsize


def main():
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--retire", action="store_true")
    p.add_argument("--archive-sha256", required=True)
    args = p.parse_args()
    digest = args.archive_sha256
    need(re.fullmatch("[0-9a-f]{64}", digest), "expected lowercase archive SHA256")
    pathsafe(BACKUP)
    pathsafe(UV)
    need(
        BACKUP.stat().st_uid == os.geteuid() and not BACKUP.is_relative_to(PROJECT), "backup parent"
    )
    need(
        not any(os.path.lexists(x) for x in (START, JOURNAL, END, FAILED)), "prior retirement; stop"
    )
    with contextlib.ExitStack() as stack:
        lock_file = UV / ".lock"
        pathsafe(lock_file)
        fd = os.open(lock_file, os.O_RDONLY | os.O_NOFOLLOW)
        stack.callback(os.close, fd)
        need(stat.S_ISREG(os.fstat(fd).st_mode), "invalid uv lock")
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        holders = inspect_processes()
        entries = inventory()
        archive_bytes = archive_verify(digest, entries)
        holders = inspect_processes()
        need(entries == inventory(), "cache changed while comparing")
        rootfd = os.open(UV, DIR_FLAGS)
        stack.callback(os.close, rootfd)
        identity = dict(
            archive=str(ARCHIVE),
            archive_sha256=digest,
            archive_bytes=archive_bytes,
            roots=[BODY, *INDEX],
            inventory_sha256=hashlib.sha256(encode(entries)).hexdigest(),
            expected_allocated_bytes=sum(v["allocated"] for v in entries.values()),
        )
        if args.verify_only:
            receipt(
                CHECK,
                dict(
                    status="VERIFIED_NOT_REMOVED",
                    **identity,
                    inventory=entries,
                    holder_check=holders,
                    timestamp=time.time(),
                ),
            )
            print(json.dumps(identity), flush=True)
            return
        pathsafe(CHECK)
        prior = json.loads(CHECK.read_bytes())
        need(
            prior["status"] == "VERIFIED_NOT_REMOVED"
            and all(prior[k] == v for k, v in identity.items())
            and prior["inventory"] == entries,
            "verify-only receipt disagrees",
        )
        begin = avail()
        receipt(
            START,
            dict(
                status="RETIRING_ONLY_LISTED_ENTRIES",
                **identity,
                timestamp=time.time(),
                holder_check=holders,
                available_before=begin,
                verify_sha256=hashlib.sha256(CHECK.read_bytes()).hexdigest(),
            ),
        )
        done = 0
        try:
            with JOURNAL.open("xb", buffering=0) as journal:
                # Remove the uv indices before the package, then deepest entries first.
                order = list(INDEX) + sorted(
                    (r for r in entries if r not in INDEX),
                    key=lambda r: (-len(PurePosixPath(r).parts), r),
                )
                for rel in order:
                    old = entries[rel]
                    with parent_fd(rootfd, rel, entries) as (parent, name):
                        now = fingerprint(os.stat(name, dir_fd=parent, follow_symlinks=False))
                        if stat.S_ISDIR(old["mode"]):
                            need(
                                all(
                                    old[k] == now[k]
                                    for k in ("inode", "device", "uid", "gid", "mode")
                                )
                                and now["links"] == 2,
                                "directory changed unexpectedly: " + rel,
                            )
                            os.rmdir(name, dir_fd=parent)  # only succeeds for an empty directory
                        else:
                            need(
                                all(now[k] == v for k, v in old.items() if k != "target"),
                                "replaced or newly linked entry: " + rel,
                            )
                            os.unlink(name, dir_fd=parent)
                    done += 1
                    journal.write(encode({"sequence": done, "removed": rel}))
                    if done % 128 == 0:
                        os.fsync(journal.fileno())
                os.fsync(journal.fileno())
            need(
                not any(os.path.lexists(UV / r) for r in (BODY, *INDEX)), "expected targets remain"
            )
            finish = avail()
            receipt(
                END,
                dict(
                    status="CACHE_RETIRED_BACKUP_RETAINED",
                    **identity,
                    timestamp=time.time(),
                    removed_entries=done,
                    available_after=finish,
                    available_before=begin,
                    filesystem_available_delta_bytes=finish - begin,
                ),
            )
            print(f"Removed {done} entries; filesystem available delta: {finish - begin} bytes.")
        except BaseException as err:
            receipt(
                FAILED,
                dict(
                    status="STOPPED_DO_NOT_RESUME",
                    **identity,
                    completed_entries=done,
                    timestamp=time.time(),
                    error=f"{type(err).__name__}: {err}",
                ),
            )
            raise


if __name__ == "__main__":
    main()
