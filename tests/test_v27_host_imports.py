"""Exercise X2 orchestration against inert jobs, never a training command."""

import json
import os
import subprocess
import sys
from types import SimpleNamespace

import pytest
import run_v27_x2_ft as app
import v27_x2_supervisor as driver

from latent_workspace import execution as ex


def make_args(tmp_path, training=False):
    args = [driver.STAGES[int(training)]]
    for opt, name in (
        ("output", "raw"),
        ("checkpoints", "checkpoints"),
        ("qualification", "qualification"),
        ("seal", "SEAL.json"),
    ):
        args.extend(["--" + opt, str(tmp_path / name)])
    return args


def admission(tmp_path, monkeypatch, training=False):
    argv = make_args(tmp_path, training)
    args = driver.parse(argv)
    plan = ex.read(app.ROOT / app.audit.PLAN) | dict(output_root=str(tmp_path))
    seal = dict(source_commit="a" * 40)
    ex.write_new(args.seal, seal)
    monkeypatch.setattr(app.RUN, "preflight", lambda a: (None, None, seal, {}, plan))
    monkeypatch.setattr(app.RUN, "qualification", lambda *a: {"qualified": True})
    monkeypatch.setattr(app, "gate", lambda *a: dict(bodies_removed=2))
    return argv, args, app.admission(args, training)


@pytest.mark.parametrize("training", [False, True])
def test_unchanged_role_commands_no_side_effects(tmp_path, monkeypatch, training):
    argv, args, x = admission(tmp_path, monkeypatch, training)
    driver.validate_launch(driver.parse(argv), x)
    assert x["roles"] == list(app.ft.TRAIN if training else app.ft.CHECKS)
    assert not args.output.exists() and not args.checkpoints.exists()
    phase = tmp_path / ("training" if training else "checks")
    phase.mkdir()
    with pytest.raises(ValueError, match="no retry"):
        app.admission(args, training)


@pytest.mark.parametrize(
    "fault", ["order", "extra_arg", "model", "path", "seal", "retirement", "missing"]
)
def test_no_alternate_job_or_source(tmp_path, monkeypatch, fault):
    _, args, x = admission(tmp_path, monkeypatch)
    if fault == "order":
        x["roles"].reverse()
    elif fault == "extra_arg":
        x["commands"][0].append("--other")
    elif fault == "model":
        x["commands"][0][0] = "other"
    elif fault == "path":
        args.output = tmp_path / "other"
    elif fault == "seal":
        x["seal"]["source_commit"] = "f" * 40
    elif fault == "retirement":
        x["retirement"] = {}
    else:
        x["commands"].pop()
    with pytest.raises(ValueError):
        driver.validate_launch(args, x)


@pytest.mark.parametrize("fault", ["none", "code", "entry", "commit", "role", "extra", "eof"])
def test_review_requires_mask_exit_and_binding(tmp_path, monkeypatch, fault):
    argv, args, x = admission(tmp_path, monkeypatch)

    def stub(cmd, **kw):
        assert kw["check"] and kw["env"]["CUDA_VISIBLE_DEVICES"] == ""
        assert cmd[cmd.index("--entry") + 1] == driver.REVIEW
        assert json.loads(kw["input"]) is None
        check = dict(
            schema="pre-import-source-check-v1",
            entry=driver.REVIEW,
            isolated_python=True,
            fresh_bytecode_cache=True,
            source_commit=x["seal"]["source_commit"],
            untracked_check="all",
        )
        payload = dict(source_commit=check["source_commit"], role=None, phase=args.command, body=x)
        if fault == "code":
            raise subprocess.CalledProcessError(1, cmd)
        if fault == "entry":
            check["entry"] = driver.ENTRY
        if fault == "commit":
            check["source_commit"] = payload["source_commit"] = "d" * 40
        if fault == "role":
            payload["role"] = "arm_W"
        data = [check, payload]
        if fault == "extra":
            data.append({})
        if fault == "eof":
            data.pop()
        return SimpleNamespace(stdout="\n".join(map(json.dumps, data)))

    monkeypatch.setattr(driver, "cold", lambda: None)
    monkeypatch.setattr(subprocess, "run", stub)
    if fault == "none":
        assert driver.review(argv) == x
    else:
        with pytest.raises((ValueError, subprocess.CalledProcessError)):
            driver.review(argv)


@pytest.mark.parametrize("stop", ["exit", "review", "none"])
def test_cold_wait_preserves_pid_and_stop(tmp_path, monkeypatch, stop):
    argv, args, x = admission(tmp_path, monkeypatch)
    args.output.mkdir()
    result = x["initial"]
    # Test-only command vectors: run no operator entry or learner.
    src = "import os,sys;print(os.getpid(),os.getppid());sys.exit(int(sys.argv[1]))"
    x["commands"] = [
        [sys.executable, "-I", "-B", "-c", src, str(int(stop == "exit" and i == 1))]
        for i, _ in enumerate(x["roles"])
    ]

    def review(argv, role):
        if stop == "review" and role == x["roles"][1]:
            raise ValueError("bad receipt")
        return {"role": role}

    monkeypatch.setattr(driver, "cold", lambda: None)
    monkeypatch.setattr(driver, "review", review)
    if stop == "none":
        driver.run_roles(argv, x, result)
    else:
        with pytest.raises(ValueError):
            driver.run_roles(argv, x, result)
    assert result["completed_roles"] == (x["roles"] if stop == "none" else ["teacher"])
    for i, role in enumerate(x["roles"]):
        path = args.output / f"DISPATCH_{role}.json"
        if i > 1 and stop != "none":
            assert not path.exists()
            continue
        pid, parent = map(int, (args.output / f"{role}.log").read_text().split())
        assert parent == os.getpid()
        assert ex.read(path) == dict(pid=pid, command=x["commands"][i])
        with pytest.raises(FileExistsError):
            driver.create(path, {})


def test_waiter_is_actually_cold():
    code = """import sys
sys.path.insert(0,"scripts")
import v27_x2_supervisor as parent
parent.cold()
sys.modules["torch"]=object()
try:
    parent.cold()
except ValueError:
    pass
else:
    raise AssertionError("Already loaded runtime")
"""
    subprocess.run([sys.executable, "-I", "-B", "-c", code], cwd=app.ROOT, check=True)
