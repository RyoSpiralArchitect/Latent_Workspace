"""Temporary, inert Git fixture: real seal transport, synthetic no-model jobs."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
# The fixture deliberately has no loader, real configuration, role name, or GPU path.
FIXTURE = """
import json, os, sys
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).parent))
import v27_x2_supervisor as parent
import execution

ft=SimpleNamespace(CHECKS=["one","two","three"],TRAIN=["four","five"])
def require_mask():
    assert os.environ["CUDA_VISIBLE_DEVICES"]==""
    assert sys.flags.isolated and sys.pycache_prefix

def inspect(args):
    require_mask()
    plan=json.loads((args.seal.parent/"fixture.json").read_text())
    return None,None,json.loads(args.seal.read_text()),{},plan

RUN=SimpleNamespace(preflight=inspect)
def admission(args,training):
    _,_,seal,check,plan=inspect(args)
    roles=ft.TRAIN if training else ft.CHECKS
    owner=SimpleNamespace(root=parent.ROOT,entry=parent.ENTRY)
    return dict(roles=roles,controller="fixture",seal=seal,check=check,plan=plan,
        qualified={}, retirement={"mock":True} if training else None,
        commands=[execution.SealedRun.role_command(owner,args,r) for r in roles],
        initial=dict(completed_roles=[],role_manifests={}))

def receipt(raw,role,seal,plan):
    require_mask()
    record=json.loads((raw/role/"seen.json").read_text())
    assert record["role"]==role
    return record
audit=SimpleNamespace(role_receipt=receipt)

def finish_phase(args,training,context,result,began):
    parent.cold()
    parent.create(args.output.parent/("train-end" if training else "check-end"),result)
    return int("error" in result)

if __name__=="__main__":
    if sys.argv[1] in parent.STAGES:
        raise SystemExit(parent.supervise(sys.argv[1:]))
    assert sys.argv[1]=="run-role" and sys.flags.isolated
    role=sys.argv[sys.argv.index("--role")+1]
    output=Path(sys.argv[sys.argv.index("--output")+1])
    output.mkdir()
    parent.create(output/"seen.json",dict(role=role,pid=os.getpid(),launcher=os.getppid()))
    raise SystemExit(9 if role==os.environ.get("FIXTURE_STOP") else 0)
"""


@pytest.mark.parametrize("fail", [False, True])
def test_isolated_controller(tmp_path, fail):
    repo = tmp_path / "repo"
    scripts = repo / "scripts"
    scripts.mkdir(parents=True)
    for file in ["run_source_sealed.py", "v27_x2_supervisor.py"]:
        shutil.copyfile(ROOT / "scripts" / file, scripts / file)
    shutil.copyfile(ROOT / "src/latent_workspace/execution.py", scripts / "execution.py")
    (scripts / "run_v27_x2_ft.py").write_text(FIXTURE)

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()

    git("init", "-q")
    git("add", "scripts")
    git(
        "-c",
        "user.email=fixture@example.invalid",
        "-c",
        "user.name=Fixture",
        "-c",
        "commit.gpgSign=false",
        "commit",
        "-qm",
        "Inert process fixture",
    )
    out = tmp_path / "out"
    out.mkdir()
    seal = out / "SEAL.json"
    hashes = {
        f.relative_to(repo).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in scripts.iterdir()
    }
    seal.write_text(json.dumps(dict(source_commit=git("rev-parse", "HEAD"), source_hashes=hashes)))
    (out / "fixture.json").write_text(
        json.dumps(
            dict(
                output_root=str(out),
                checks_order=["one", "two", "three"],
                training_order=["four", "five"],
            )
        )
    )

    def launch(stage):
        cmd = [
            sys.executable,
            "-I",
            str(scripts / "run_source_sealed.py"),
            "--entry",
            "scripts/run_v27_x2_ft.py",
            "--seal",
            str(seal),
            "--",
            "dispatch-" + stage,
            "--seal",
            str(seal),
            "--output",
            str(out / "raw"),
            "--checkpoints",
            str(out / "checkpoints"),
            "--qualification",
            str(out / "qualification"),
        ]
        result = subprocess.run(
            cmd,
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=30,
            env=dict(os.environ, CUDA_VISIBLE_DEVICES="", FIXTURE_STOP="two" if fail else ""),
        )
        assert result.returncode == int(fail), result.stderr

    launch("checks")
    closed = json.loads((out / "check-end").read_bytes())
    if fail:
        assert "exited 9" in closed["error"]
        assert closed["completed_roles"] == ["one"]
        assert not (out / "raw" / "three.log").exists()
        return
    assert closed["completed_roles"] == ["one", "two", "three"]
    for key, record in closed["role_manifests"].items():
        dispatch = json.loads((out / "raw" / f"DISPATCH_{key}.json").read_bytes())
        assert dispatch["pid"] == record["launcher"]
    launch("training")
    assert json.loads((out / "train-end").read_bytes())["completed_roles"] == ["four", "five"]
    assert not git("status", "--porcelain")
