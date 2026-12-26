"""Memory-bounded X2 parent: only the controller waits for learner subprocesses.

Run this file as a sealed script to *read* preconditions or a closed role.
There is no standalone writer/launcher CLI. Only the normal sealed X2 entry
uses supervise(). The controller never accepts a job description from disk.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = ("dispatch-checks", "dispatch-training")
ENTRY = "scripts/run_v27_x2_ft.py"
REVIEW = "scripts/v27_x2_supervisor.py"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def parse(argv):
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("command", choices=STAGES)
    for field in ("seal", "output", "checkpoints", "qualification"):
        parser.add_argument("--" + field, type=Path, required=True)
    return parser.parse_args(argv)


def cold():
    require(
        "torch" not in sys.modules and "transformers" not in sys.modules,
        "Heavy imports in waiting controller",
    )


def review(argv, role=None):
    """Synchronous, masked, read-only child. Both the seal header and exit matter."""
    cold()
    args = parse(argv)
    cmd = [
        sys.executable,
        "-I",
        str(ROOT / "scripts/run_source_sealed.py"),
        "--seal",
        str(args.seal),
        "--entry",
        REVIEW,
        "--",
        *argv,
    ]
    result = subprocess.run(
        cmd,
        cwd=ROOT,
        check=True,
        input=json.dumps(role),
        stdout=subprocess.PIPE,
        text=True,
        env=dict(os.environ, CUDA_VISIBLE_DEVICES=""),
    )
    header, reply = map(json.loads, result.stdout.splitlines())
    require(
        header["schema"] == "pre-import-source-check-v1"
        and header["entry"] == REVIEW
        and header["untracked_check"] == "all"
        and header["isolated_python"] is True
        and header["fresh_bytecode_cache"] is True
        and header["source_commit"]
        == reply["source_commit"]
        == json.loads(args.seal.read_bytes())["source_commit"]
        and reply["role"] == role
        and reply["phase"] == args.command,
        "Mismatched or partial review",
    )
    return reply["body"]


def inspect_only(argv):
    require(
        os.environ.get("CUDA_VISIBLE_DEVICES") == "" and sys.flags.isolated and sys.pycache_prefix,
        "Use sealed CPU-only review",
    )
    args = parse(argv)
    role = json.load(sys.stdin)
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_v27_x2_ft as runner

    if role is None:
        body = runner.admission(args, args.command == STAGES[1])
        seal = body["seal"]
    else:
        _, _, seal, _, plan = runner.RUN.preflight(args)
        roles = runner.ft.TRAIN if args.command == STAGES[1] else runner.ft.CHECKS
        require(role in roles, "Expected role in phase")
        body = runner.audit.role_receipt(args.output, role, seal, plan)
    torch = sys.modules.get("torch")
    require(torch is None or not torch.cuda.is_initialized(), "Review used CUDA")
    print(
        json.dumps(
            dict(source_commit=seal["source_commit"], role=role, phase=args.command, body=body),
            allow_nan=False,
        )
    )


def create(path, record):
    """Same exclusive, fsynced JSON format as execution.write_new; no engine import."""
    with path.open("x") as stream:
        json.dump(record, stream, sort_keys=True, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())


def validate_launch(args, context):
    """An admission receipt is not permission to run an arbitrary command."""
    training = args.command == STAGES[1]
    key = "training_order" if training else "checks_order"
    roles = context["roles"]
    plan = context["plan"]
    root = Path(plan["output_root"])
    require(
        context["seal"] == json.loads(args.seal.read_bytes())
        and roles == plan[key]
        and roles
        and len(set(roles)) == len(roles) == len(context["commands"])
        and args.output == root / "raw"
        and args.checkpoints == root / "checkpoints"
        and args.qualification == root / "qualification"
        and args.seal == root / "SEAL.json"
        and training == (context["retirement"] is not None),
        "Sealed phase layout and order",
    )
    for role, command in zip(roles, context["commands"], strict=True):
        require(
            command
            == [
                sys.executable,
                "-I",
                str(ROOT / "scripts/run_source_sealed.py"),
                "--seal",
                str(args.seal),
                "--entry",
                ENTRY,
                "--",
                "run-role",
                "--role",
                role,
                "--seal",
                str(args.seal),
                "--output",
                str(args.output / role),
                "--checkpoints",
                str(args.checkpoints),
                "--qualification",
                str(args.qualification),
            ],
            "Unexpected role command",
        )


def run_roles(argv, context, result):
    args = parse(argv)
    for role, command in zip(context["roles"], context["commands"], strict=True):
        cold()
        with (args.output / f"{role}.log").open("x") as log:
            with subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT) as child:
                create(args.output / f"DISPATCH_{role}.json", dict(pid=child.pid, command=command))
                code = child.wait()
        require(code == 0, f"{role} exited {code}; stop without retry")
        result["role_manifests"][role] = review(argv, role)
        result["completed_roles"].append(role)


def supervise(argv):
    args = parse(argv)
    require(
        sys.flags.isolated and sys.pycache_prefix and Path.cwd() == ROOT,
        "Expected sealed controller",
    )
    training = args.command == STAGES[1]
    context = review(argv)
    validate_launch(args, context)
    roles = context["roles"]
    raw, ckpt = args.output, args.checkpoints
    phase = raw.parent / ("training" if training else "checks")
    start = dict(seal=context["seal"], plan=context["plan"], pid=os.getpid())
    if not training:
        raw.mkdir(parents=True, exist_ok=False)
        ckpt.mkdir(parents=True, exist_ok=False)
        create(
            raw / "STARTED.json",
            start
            | dict(
                source_check=context["check"],
                qualification=context["qualified"],
                checkpoints=str(ckpt),
                controller=context["controller"],
            ),
        )
    phase.mkdir(exist_ok=False)
    create(phase / "STARTED.json", start | dict(roles=roles, retirement=context["retirement"]))
    began = time.monotonic()
    result = context["initial"]
    try:
        run_roles(argv, context, result)
    except BaseException as exc:
        result.update(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())

    # No worker remains. Reuse the original closure, including all physical checks.
    import run_v27_x2_ft as runner

    return runner.finish_phase(args, training, context, result, began)


if __name__ == "__main__":
    inspect_only(sys.argv[1:])
