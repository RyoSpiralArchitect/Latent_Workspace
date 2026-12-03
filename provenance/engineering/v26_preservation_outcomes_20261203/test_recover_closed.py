"""Synthetic custody tests: both endpoints are temporary local directories; no model or SSH."""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import recover_closed as c


def write(path, value):
    path.write_bytes(c.pretty(value))


def manifest(root, names):
    return {name: c.metadata(root / name) for name in names}


@pytest.fixture
def endpoints(tmp_path, monkeypatch):
    root = tmp_path.resolve()
    server = root / "synthetic"
    raw = server / "raw"
    raw.mkdir(parents=True)
    ck = server / "no-checkpoint-writes"
    ck.mkdir()
    # No dependency on historical Git objects in a shallow checkout.
    seal = dict(source_commit=c.SOURCE, source_hashes={"synthetic.py": "a" * 64})
    write(server / "SOURCE_SEAL.json", seal)
    monkeypatch.setattr(c, "REMOTE", str(server))
    monkeypatch.setattr(c, "SEAL", hashlib.sha256(c.pretty(seal)).hexdigest())
    ctx = SimpleNamespace(raw=raw, out=root / "custody", pulls=[], after_pull=lambda: None)

    def probe(argv):
        assert argv[:7] == ["spiral", "run", "--", "python3", "-I", "-B", "-c"]
        assert argv[7:9] == [c.PROBE, str(server)]
        # Run the *actual* stat/path/terminal probe on the temporary server tree.
        return subprocess.check_output([sys.executable, *argv[4:]], stderr=subprocess.PIPE)

    def pull(argv, check):
        assert check and argv[:2] == ["spiral", "pull"]
        sources = [Path(n) for n in argv[2:-1]]
        assert all(p.is_relative_to(raw) for p in sources)
        ctx.pulls.append([p.relative_to(raw).as_posix() for p in sources])
        for p in sources:
            shutil.copyfile(p, Path(argv[-1]) / p.name)
        ctx.after_pull()

    monkeypatch.setattr(c, "subprocess", SimpleNamespace(check_output=probe, run=pull))
    start = dict(seal=seal, plan=c.load(c.ROOT / c.PLAN), checkpoints=str(ck))
    zeros = dict(native_weight_updates=0, weight_deletions=0, judge_calls=0)
    for r in c.ROLES:
        d = raw / r
        d.mkdir()
        arm = r[-1]
        for n in c.FILES[r]:
            write(d / n, {})
        write(d / "STARTED.json", dict(**start, output=str(d), role=r))
        write(d / "PRIMARY_CHAIN.json", c.CHAIN)
        write(
            d / "WEIGHT_IDENTITY.json", dict(before=c.NATIVE[arm], after=c.NATIVE[arm], equal=True)
        )
        write(
            d / "RESTORE.json",
            dict(
                arm="arm_" + arm,
                cut={"A": 4, "B": 8}[arm],
                exact=True,
                checkpoint=dict(completed_steps=32, sha256=c.WEIGHTS[arm]),
            ),
        )
        count = start["plan"]["planned_sequences"][r]
        write(
            d / c.END,
            dict(
                **zeros,
                status=f"V26_PRESERVATION_{r.upper()}_COMPLETE",
                role=r,
                new_sequences=count,
                outcome=dict(new_sequences=count, native_weight_updates=0, checkpoint_saves=0),
                files=manifest(d, c.FILES[r]),
            ),
        )
    for n in c.TOP:
        write(raw / n, start if n == "STARTED.json" else {})
    summary = dict(
        **c.CHAIN,
        new_sequences=488,
        native_weight_updates=0,
        checkpoint_saves=0,
        completed_roles=list(c.ROLES),
    )
    write(
        raw / c.END,
        dict(
            **zeros,
            completed_roles=list(c.ROLES),
            summary=summary,
            new_sequences=488,
            status="V26_PRESERVATION_COMPLETE_NOT_VERDICT",
            files=manifest(raw, c.FILES["terminal"]),
        ),
    )
    return ctx


def test_closed_roles_then_only_dispatcher_files(endpoints):
    e = endpoints
    for r in c.ROLES:
        pin = c.metadata(e.raw / r / c.END)["sha256"]
        c.collect(r, e.out, pin)
        custody = c.load(e.out / "receipts" / (r + ".json"))
        assert custody["remote_before_sha256"] == custody["remote_after_sha256"] == pin
        with pytest.raises(ValueError, match="previous attempt"):
            c.collect(r, e.out, pin)
    c.collect("terminal", e.out, c.metadata(e.raw / c.END)["sha256"])
    names = c.FILES["terminal"] | {c.END}
    assert len(e.pulls) == 7 and set(e.pulls[-1]) == c.TOP | {c.END}
    assert manifest(e.out / "raw", names) == manifest(e.raw, names)


@pytest.mark.parametrize(
    "case", ["unclosed", "extra", "traversal", "symlink", "saved", "wrong-pin"]
)
def test_reject_before_transfer(endpoints, case):
    e = endpoints
    d = e.raw / "comparison_A"
    pin = None
    if case == "unclosed":
        (d / c.END).unlink()
    elif case == "extra":
        (d / "weights.bin").touch()
    elif case == "symlink":
        (d / "free.jsonl").unlink()
        (d / "free.jsonl").symlink_to(d / "mmlu.jsonl")
    elif case == "wrong-pin":
        pin = "0" * 64
    else:
        end = c.load(d / c.END)
        if case == "traversal":
            end["files"]["../outside"] = end["files"]["free.jsonl"]
        else:
            end["outcome"]["checkpoint_saves"] = 1
        write(d / c.END, end)
    with pytest.raises((ValueError, subprocess.CalledProcessError)):
        c.collect(d.name, e.out, pin)
    assert not e.pulls and not e.out.exists()


@pytest.mark.parametrize("case", ["changed-terminal", "wrong-content", "wrong-primary"])
def test_unverified_transfer_is_quarantined(endpoints, case):
    e = endpoints
    d = e.raw / "comparison_A"
    if case == "changed-terminal":
        e.after_pull = lambda: write(d / c.END, {**c.load(d / c.END), "elapsed_seconds": 999})
    elif case == "wrong-content":
        p = d / "free.jsonl"
        p.write_bytes(b" " * p.stat().st_size)  # different hash, same byte count
    else:
        p = d / "PRIMARY_CHAIN.json"
        write(p, {**c.CHAIN, "primary_terminal_sha256": "0" * 64})
        end = c.load(d / c.END)
        end["files"][p.name] = c.metadata(p)
        write(d / c.END, end)
    with pytest.raises(ValueError):
        c.collect(d.name, e.out, None)
    assert not (e.out / "raw" / d.name).exists()
    assert (e.out / "receipts" / (d.name + ".pending")).is_dir()
    with pytest.raises(ValueError, match="previous attempt"):
        c.collect(d.name, e.out, None)
    assert len(e.pulls) == 1


def test_terminal_requires_six_previously_verified_local_roles(endpoints):
    e = endpoints
    with pytest.raises(ValueError, match="six local role directories"):
        c.collect("terminal", e.out, None)
    assert not e.pulls
    for r in c.ROLES:
        c.collect(r, e.out, None)
    p = e.out / "raw/comparison_A/free.jsonl"
    p.write_bytes(b" " * p.stat().st_size)
    with pytest.raises(ValueError, match="reused role differs"):
        c.collect("terminal", e.out, None)
    assert not (e.out / "raw" / c.END).exists()
