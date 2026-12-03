"""One-shot, unprivileged, exact allowlist cache retirement on Furnace."""

import hashlib
import json
import os
import socket
import stat
import subprocess
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

USER_DIR = Path("/home/ryospiralarchitect")
CACHE = USER_DIR / ".cache/huggingface/hub/models--mistralai--Mistral-Nemo-Instruct-2407"
REV = "04d8a90549d23fc6bd7f642064003592df51e9b3"
SNAP = CACHE / "snapshots" / REV
OUT = USER_DIR / "spiralreality/SpiralReality/latent-v26-nemo-partial-retirement01-20261203"
API = (
    "https://huggingface.co/api/models/mistralai/Mistral-Nemo-Instruct-2407/revision/"
    + REV
    + "?blobs=true"
)
BASE = "https://huggingface.co/mistralai/Mistral-Nemo-Instruct-2407/resolve/" + REV + "/"
OIDS = (
    "37597b50c825674e56ff1b058f0d148b57dcbc1c39727b641a87ffbf247886ec",
    "cec7e36f1451270477569401d5c06af9df8f12da341ff446322796979a30d88b",
    "fd68cdd7584ed9bdb5d891cd72fe05abbb50b6ad2860d147786d27a15f764aaa",
)
ALL_NAMES = tuple(f"model-{i:05d}-of-00005.safetensors" for i in range(1, 6))
NAMES = ALL_NAMES[:3]


def check(flag, name):
    if not flag:
        raise RuntimeError(name)


def now():
    return datetime.now(UTC).isoformat()


def free():
    v = os.statvfs(CACHE)
    return v.f_bavail * v.f_frsize


def digest(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_new(name, data):
    with (OUT / name).open("x") as file:
        json.dump(data, file, indent=2, sort_keys=True)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())


def ident(p):
    s = p.lstat()
    return dict(
        dev=s.st_dev,
        ino=s.st_ino,
        nlink=s.st_nlink,
        bytes=s.st_size,
        allocated_bytes=s.st_blocks * 512,
        mode=s.st_mode,
        uid=s.st_uid,
        mtime_ns=s.st_mtime_ns,
        ctime_ns=s.st_ctime_ns,
    )


def local():
    check(socket.gethostname() == "spiralreality", "unexpected Furnace")
    check(Path(__file__).resolve().parent == OUT == OUT.resolve(), "operator directory")
    for p in (CACHE, SNAP, CACHE / "blobs"):
        check(p.is_dir() and p.resolve() == p, f"unsafe directory: {p}")
    check(CACHE.stat().st_dev == OUT.stat().st_dev, "storage mismatch")
    check({f.name for f in SNAP.glob("*.safetensors")} == set(ALL_NAMES), "snapshot shape")
    items = []
    for filename, oid in zip(NAMES, OIDS, strict=True):
        alias, blob = SNAP / filename, CACHE / "blobs" / oid
        a, b = ident(alias), ident(blob)
        link = "../../blobs/" + oid
        check(
            stat.S_ISLNK(a["mode"])
            and os.readlink(alias) == link
            and alias.resolve(strict=True) == blob,
            f"alias: {filename}",
        )
        check(stat.S_ISREG(b["mode"]) and blob.resolve(strict=True) == blob, str(blob))
        check(
            a["uid"] == b["uid"] == os.getuid() and a["nlink"] == b["nlink"] == 1,
            f"owner or hard links: {filename}",
        )
        items.append(
            dict(
                filename=filename,
                oid=oid,
                blob=str(blob),
                alias=str(alias),
                blob_stat=b,
                alias_stat=a,
                alias_link=link,
                url=BASE + filename,
            )
        )
    return items


def upstream(items):
    with urllib.request.urlopen(API, timeout=30) as stream:
        metadata = json.load(stream)
    check(
        metadata["private"] is False and metadata["gated"] is False and metadata["sha"] == REV,
        "anonymous public pinned revision",
    )
    index = {s["rfilename"]: s for s in metadata["siblings"]}
    response = []
    for r in items:
        row = index[r["filename"]]
        size = r["blob_stat"]["bytes"]
        check(
            row["size"] == size and row["lfs"]["size"] == size and row["lfs"]["sha256"] == r["oid"],
            "upstream LFS identity",
        )
        req = urllib.request.Request(r["url"], headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(req, timeout=30) as stream:
            span = stream.headers.get("Content-Range")
            check(stream.status == 206 and span == f"bytes 0-0/{size}", "pinned byte range")
            # Compare the fetched byte; never retain a signed redirect URL.
            with Path(r["blob"]).open("rb") as file:
                check(stream.read(2) == file.read(1), "first byte")
        response.append(
            dict(
                filename=r["filename"],
                sha256=row["lfs"]["sha256"],
                bytes=size,
                anonymous_http_status=206,
                content_range=span,
            )
        )
    return dict(
        repo="mistralai/Mistral-Nemo-Instruct-2407",
        gated=False,
        private=False,
        api=API,
        revision=REV,
        files=response,
    )


def stage_status(items):
    targets = {r["blob"] for r in items}
    allowed = {r["alias"] for r in items}
    dir_targets = {
        str(p) for p in (CACHE, CACHE.parent, CACHE / "blobs", CACHE / "snapshots", SNAP)
    }
    # The cache parent is account-private. Scan the entire account on its own volume
    # and unprivileged user-owned tmp links; do not inspect another account's files.
    args = ["find", str(USER_DIR), "-xdev", "-type", "l", "-print0"]
    links = subprocess.check_output(args).split(b"\0")[:-1]
    tmp_links = []
    for d in Path("/tmp").iterdir():
        if d.lstat().st_uid != os.getuid():
            continue
        if d.is_symlink():
            tmp_links.append(os.fsencode(d))
        elif d.is_dir():
            tmp_links.extend(
                subprocess.check_output(["find", str(d), "-xdev", "-type", "l", "-print0"]).split(
                    b"\0"
                )[:-1]
            )
    found = set()
    for raw in [*links, *tmp_links]:
        path = os.fsdecode(raw)
        target = os.path.realpath(path)
        if target in targets or target in dir_targets:
            found.add(path)
    check(found == allowed, f"extra/missing aliases: {sorted(found ^ allowed)}")
    # fuser 1 is no users only with empty stderr/stdout. It doesn't support '--'.
    cmd = subprocess.run(["fuser", *sorted(targets)], capture_output=True)
    check((cmd.returncode, cmd.stdout, cmd.stderr) == (1, b"", b""), "open file or fuser error")
    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True
    ).strip()
    check(not gpu, "GPU became active")
    own = set()
    pid = os.getpid()
    while pid > 1:
        own.add(pid)
        pid = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
    users, os_daemon_maps_unreadable = [], []
    needles = [
        s.lower().encode() for s in (str(CACHE), "mistralai/Mistral-Nemo-Instruct-2407", REV, *OIDS)
    ]
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name) in own:
            continue
        try:
            if p.stat().st_uid != os.getuid():
                continue
            args = (p / "cmdline").read_bytes().lower()
            try:
                maps = (p / "maps").read_bytes().lower()
            except PermissionError:
                name = (p / "comm").read_text().strip()
                check(name in ("systemd", "(sd-pam)", "sshd-session"), f"unreadable process: {p}")
                os_daemon_maps_unreadable.append(dict(pid=int(p.name), name=name))
                maps = b""
            if any(n in args or n in maps for n in needles):
                users.append(int(p.name))
        except (FileNotFoundError, ProcessLookupError):
            pass
    check(not users, f"active dependency: pid(s) {users}")
    return dict(
        account_links_scanned=len(links),
        tmp_links_scanned=len(tmp_links),
        fuser_returncode=1,
        fuser_stdout="",
        fuser_stderr="",
        other_gpu_pids=[],
        active_same_account_nemo_pids=[],
        os_daemon_maps_unreadable=os_daemon_maps_unreadable,
        checked_aliases=sorted(found),
    )


def metadata(items):
    excluded = {x for r in items for x in (r["alias"], r["blob"])}
    result = {}
    for p in sorted(CACHE.rglob("*")):
        if str(p) in excluded or p.is_dir():
            continue
        if p.is_symlink():
            result[str(p)] = dict(link=os.readlink(p), resolved_exists=p.exists())
        else:
            if p.stat().st_size >= 100 * 2**20:
                result[str(p)] = dict(retained_stat=ident(p))
                continue
            result[str(p)] = dict(sha256=digest(p), bytes=p.stat().st_size)
    return result


def prepare():
    check(not (OUT / "PREPARED.json").exists(), "no duplicate preparation")
    items = local()
    check(
        free() < 50 * 2**30
        and sum(
            sorted([p.stat().st_blocks * 512 for p in SNAP.glob("*.safetensors")], reverse=True)[:2]
        )
        + free()
        < 50 * 2**30,
        "three shards no longer necessary; replan",
    )
    before = stage_status(items)
    origin = upstream(items)
    for r in items:
        check(digest(Path(r["blob"])) == r["oid"], "full local SHA-256")
    check(items == local(), "paths changed")
    write_new(
        "PREPARED.json",
        dict(
            when_utc=now(),
            free_bytes=free(),
            rows=items,
            audit=before,
            upstream=origin,
            other_cache_metadata=metadata(items),
            total_allocated_blob_bytes=sum(r["blob_stat"]["allocated_bytes"] for r in items),
            full_local_shards_verified=3,
            helper_sha256=digest(Path(__file__)),
        ),
    )


def execute(expected):
    prepared = OUT / "PREPARED.json"
    check(digest(prepared) == expected and len(expected) == 64, "prepared ledger pin")
    doc = json.loads(prepared.read_bytes())
    check(digest(Path(__file__)) == doc["helper_sha256"], "prepared helper")
    items = local()
    check(items == doc["rows"] and metadata(items) == doc["other_cache_metadata"], "input changed")
    audit = stage_status(items)
    check(upstream(items) == doc["upstream"], "upstream changed")
    capacity = free()
    check(
        capacity
        + sum(
            sorted([p.stat().st_blocks * 512 for p in SNAP.glob("*.safetensors")], reverse=True)[:2]
        )
        < 50 * 2**30,
        "three shards no longer necessary; replan",
    )
    write_new(
        "STARTED.json",
        dict(when_utc=now(), prepared_sha256=expected, before_bytes=capacity, pre_unlink=audit),
    )
    for r in items:
        alias, blob = Path(r["alias"]), Path(r["blob"])
        check(ident(alias) == r["alias_stat"] and ident(blob) == r["blob_stat"], "identity changed")
        cmd = subprocess.run(["fuser", str(blob)], capture_output=True)
        check((cmd.returncode, cmd.stdout, cmd.stderr) == (1, b"", b""), "open before unlink")
        alias.unlink()
        blob.unlink()
    for directory in (SNAP, CACHE / "blobs"):
        fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    check(
        all(not os.path.lexists(r[k]) for r in items for k in ("blob", "alias")), "postcheck paths"
    )
    check(metadata(items) == doc["other_cache_metadata"], "retained metadata changed")
    after = free()
    write_new(
        "FINISHED.json",
        dict(
            status="THREE_NEMO_CACHE_SHARDS_EVICTED_UPSTREAM_VERIFIED",
            when_utc=now(),
            removed_blobs=3,
            removed_aliases=3,
            before_bytes=capacity,
            after_bytes=after,
            change_bytes=after - capacity,
            prepared_sha256=expected,
            retained_metadata_entries=len(doc["other_cache_metadata"]),
            local_backups_created=0,
            recovery="Re-download three original LFS files at the pinned revision, hash and relink.",
        ),
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["prepare"]:
        prepare()
    elif len(sys.argv) == 3 and sys.argv[1] == "execute":
        execute(sys.argv[2])
    else:
        raise SystemExit("prepare or execute <prepared-sha256>")
