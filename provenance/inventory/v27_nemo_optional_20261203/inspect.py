"""Unprivileged, read-only smallest remaining Nemo shard inspection. No delete mode."""

import datetime
import hashlib
import json
import os
import socket
import stat
import subprocess
import urllib.request
from pathlib import Path

HOME_DIR = Path("/home/ryospiralarchitect")
CACHE = HOME_DIR / ".cache/huggingface/hub/models--mistralai--Mistral-Nemo-Instruct-2407"
REV = "04d8a90549d23fc6bd7f642064003592df51e9b3"
SNAP = CACHE / "snapshots" / REV
NAMES = {
    4: "02a05716064ca298c767b7accf9aed9153f9e090eff4605b871de005ce7ce3a9",
    5: "f41f0dd6989345ad1f29d6ab341cbf965bec0954bd90884913ff4cb1b8cc8402",
}


def require(flag, message):
    if not flag:
        raise ValueError(message)


def state(path):
    s = path.lstat()
    return dict(
        dev=s.st_dev,
        ino=s.st_ino,
        bytes=s.st_size,
        allocated_bytes=s.st_blocks * 512,
        mode=s.st_mode,
        mtime_ns=s.st_mtime_ns,
        ctime_ns=s.st_ctime_ns,
        nlink=s.st_nlink,
        uid=s.st_uid,
    )


def inspect():
    require(
        socket.gethostname() == "spiralreality" and SNAP.resolve(strict=True) == SNAP,
        "Furnace and cache",
    )
    names = [f"model-{i:05d}-of-00005.safetensors" for i in NAMES]
    require(
        sorted(p.name for p in SNAP.glob("*.safetensors")) == names, "remaining snapshot bodies"
    )
    rows = []
    for n, oid in zip(names, NAMES.values(), strict=True):
        alias = SNAP / n
        blob = CACHE / "blobs" / oid
        a, b = state(alias), state(blob)
        require(
            stat.S_ISLNK(a["mode"])
            and stat.S_ISREG(b["mode"])
            and b["uid"] == a["uid"] == os.getuid()
            and b["nlink"] == a["nlink"] == 1
            and alias.resolve(strict=True) == blob == blob.resolve(strict=True)
            and os.readlink(alias) == "../../blobs/" + oid,
            "stable literal blob and alias",
        )
        rows.append(
            dict(name=n, alias=str(alias), oid=oid, blob=str(blob), alias_state=a, blob_state=b)
        )
    candidate = min(rows, key=lambda r: r["blob_state"]["allocated_bytes"])
    require(
        candidate["oid"] == NAMES[5]
        and rows[1]["blob_state"]["bytes"] < rows[0]["blob_state"]["bytes"],
        "smaller of two",
    )
    blob, alias = Path(candidate["blob"]), Path(candidate["alias"])
    repo = "mistralai/Mistral-Nemo-Instruct-2407"
    api = f"https://huggingface.co/api/models/{repo}/revision/{REV}?blobs=true"
    with urllib.request.urlopen(api, timeout=30) as fp:
        metadata = json.load(fp)
    require(
        metadata["sha"] == REV and metadata["private"] is False and metadata["gated"] is False,
        "pinned public revision",
    )
    records = {s["rfilename"]: s for s in metadata["siblings"]}
    for r in rows:
        upstream = records[r["name"]]
        require(
            upstream["size"] == upstream["lfs"]["size"] == r["blob_state"]["bytes"]
            and upstream["lfs"]["sha256"] == r["oid"],
            "pinned LFS",
        )
    size = candidate["blob_state"]["bytes"]
    url = f"https://huggingface.co/{repo}/resolve/{REV}/{alias.name}"
    req = urllib.request.Request(url, headers={"Range": "bytes=0-0"})
    with urllib.request.urlopen(req, timeout=30) as fp, blob.open("rb") as file:
        span = fp.headers["Content-Range"]
        require(
            fp.status == 206 and span == f"bytes 0-0/{size}" and fp.read(2) == file.read(1),
            "anonymous first byte",
        )
    with blob.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    require(digest == candidate["oid"], "full local body")
    # A symlink to a target ancestor would expose an additional path as well.
    targets = {
        str(x) for x in (blob, SNAP, CACHE / "blobs", CACHE / "snapshots", CACHE, CACHE.parent)
    }
    roots = [HOME_DIR] + [p for p in Path("/tmp").iterdir() if p.lstat().st_uid == os.getuid()]
    found, seen = set(), 0
    for root in roots:
        for link in subprocess.check_output(
            ["find", str(root), "-xdev", "-type", "l", "-print0"]
        ).split(b"\0")[:-1]:
            seen += 1
            path = os.fsdecode(link)
            if os.path.realpath(path) in targets:
                found.add(path)
    require(found == {str(alias)}, "extra/missing alias: " + str(found))
    proc = subprocess.run(["fuser", str(blob)], capture_output=True)
    require(
        (proc.returncode, proc.stdout, proc.stderr) == (1, b"", b""), "open body or fuser error"
    )
    own = set()
    pid = os.getpid()
    while pid > 1:
        own.add(pid)
        pid = int(Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[1])
    excepted = []
    needles = [x.lower().encode() for x in (repo, str(CACHE), REV, *NAMES.values())]
    for p in Path("/proc").iterdir():
        if not p.name.isdigit() or int(p.name) in own:
            continue
        try:
            if p.stat().st_uid != os.getuid():
                continue
            args = (p / "cmdline").read_bytes().lower()
            require(not any(s in args for s in needles), "Nemo command consumer")
            try:
                maps = (p / "maps").read_bytes().lower()
                require(not any(s in maps for s in needles), "Nemo mapped consumer")
            except PermissionError:
                name = (p / "comm").read_text().strip()
                require(name in ("systemd", "(sd-pam)", "sshd-session"), "unreadable maps")
                excepted.append(dict(pid=int(p.name), comm=name))
        except (FileNotFoundError, ProcessLookupError):
            continue
    for r in rows:
        require(
            state(Path(r["blob"])) == r["blob_state"]
            and state(Path(r["alias"])) == r["alias_state"],
            "changed under inspection",
        )
    v = os.statvfs(CACHE)
    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-compute-apps=pid", "--format=csv,noheader,nounits"], text=True
    )
    return dict(
        status="READ_ONLY_CANDIDATE_NOT_RETIREMENT",
        timestamp_utc=datetime.datetime.now(datetime.UTC).isoformat(),
        candidates=rows,
        smallest=candidate["name"],
        bytes_available=v.f_bavail * v.f_frsize,
        upstream_api=api,
        selected_url=url,
        anonymous_http_status=206,
        content_range=span,
        full_selected_local_sha256=digest,
        selected_aliases=sorted(found),
        account_and_tmp_links_scanned=seen,
        fuser_returncode=1,
        same_account_command_and_maps_consumers=[],
        protected_os_daemon_mappings=excepted,
        gpu_pids_observed=[int(p) for p in gpu.split()],
        files_deleted=0,
        backup=(
            "No new backup; original pinned LFS bytes retrievable at observation; "
            "future upstream availability unknown"
        ),
    )


if __name__ == "__main__":
    print(json.dumps(inspect(), sort_keys=True, indent=2))
