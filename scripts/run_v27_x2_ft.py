#!/usr/bin/env python3
"""Exclusive V27 X2-FT02: seal → tiny CPU and CUDA → real canaries → gated pair.

No automatic retry, resume, deletion, evaluation generation, or release. The only
persisted restore is the same-route replay from each engineering canary.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from qualification_isolation import isolate_cli_before_imports  # noqa: E402

isolate_cli_before_imports()
import v27_x2_gate as audit  # noqa: E402
import v27_x2_training as ft  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

ENTRY = "scripts/run_v27_x2_ft.py"
OUT = Path("/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v27-x2-ft02-20261226")
SOURCE = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v27-x2-ft02-20261226"
)
LEDGER = Path(
    "/home/ryospiralarchitect/spiralreality/SpiralReality/worktrees/latent-v27-x2-retention02-20261226"
)
RECORD = "provenance/engineering/v27_x2_ft02_20261226"
need = ex.require


def retirement(raw, ckpt, seal, checks):
    """Read only. Require the separately committed and copied operator ledgers."""

    def git(*args):
        return subprocess.check_output(["git", *args], cwd=LEDGER)

    need(not git("status", "--porcelain", "--untracked-files=all").strip(), "Clean ledger")
    paths = [Path(RECORD) / f"CANARY_{s}.json" for s in ("BEFORE", "DELETED")]
    before, after = [ex.read(LEDGER / f) for f in paths]
    prior = after["before_commit"]
    head = git("rev-parse", "HEAD").decode().strip()
    need(
        ft.old._hex(prior, 40)
        and prior != head
        and not git("merge-base", "--is-ancestor", prior, head)
        and git("show", f"{prior}:{paths[0]}") == (LEDGER / paths[0]).read_bytes()
        and git("show", f"{head}:{paths[1]}") == (LEDGER / paths[1]).read_bytes(),
        "Pinned before and after",
    )
    wanted = {str(ckpt / ft.NAMES["canary_" + a]): checks["routes"][a]["checkpoint"] for a in "IW"}
    need(
        before["source_commit"] == seal["source_commit"]
        and before["checks_sha256"] == ex.digest(raw.parent / "checks/FINISHED.json")
        and before["checkpoints"] == wanted
        and before["backups"] == 0
        and before["exact_replays"] == ["inline", "workspace"]
        and after["before_sha256"] == ex.digest(LEDGER / paths[0])
        and after["removed"] == {f: receipt["sha256"] for f, receipt in wanted.items()}
        and after["status"] == "TWO_CANARIES_RETIRED_NO_BACKUP"
        and ckpt.is_dir()
        and not any(ckpt.iterdir()),
        "Only spent engineering files retired",
    )
    return dict(
        before=prior,
        after=head,
        before_sha256=after["before_sha256"],
        after_sha256=ex.digest(LEDGER / paths[1]),
        bodies_removed=2,
    )


def gate(raw, ckpt, seal, plan, qualified):
    start = ex.read(raw / "STARTED.json")
    need(
        start["seal"] == seal
        and start["plan"] == plan
        and start["qualification"] == qualified
        and start["checkpoints"] == str(ckpt)
        and not (raw / "FINISHED.json").exists(),
        "Same sealed trial",
    )
    end = audit.closed(raw.parent / "checks", audit.CHECKED)
    need(
        end["completed_roles"] == list(ft.CHECKS) and end["native_weight_updates"] == 6,
        "Complete checks",
    )
    for role in ft.CHECKS:
        need(
            end["role_manifests"][role] == audit.role_receipt(raw, role, seal, plan),
            "Unchanged checking role",
        )
    ft.common.exact(end["summary"], audit.checks_summary(raw, plan), "Readmission")
    return retirement(raw, ckpt, seal, end["summary"])


def authorized(core, args, plan, seal):
    raw = OUT / "raw"
    role = args.role
    phase = OUT / ("checks" if role in ft.CHECKS else "training")
    start = ex.read(phase / "STARTED.json")
    dispatch = ex.read(raw / f"DISPATCH_{role}.json")
    need(
        args.output == raw / role
        and args.checkpoints == OUT / "checkpoints"
        and args.qualification == OUT / "qualification"
        and dispatch["pid"] == os.getppid()
        and start["seal"] == seal
        and start["plan"] == plan
        and role in start["roles"]
        and not (phase / "FINISHED.json").exists()
        and not (raw / "FINISHED.json").exists(),
        "Dispatcher-owned role",
    )
    parent = Path(f"/proc/{os.getppid()}/status").read_text().splitlines()
    need(f"PPid:\t{start['pid']}" in parent, "Live authorized parent")
    order = start["roles"]
    if role in ft.TRAIN:
        need(start["retirement"]["bodies_removed"] == 2, "Training requires closed replay ledgers")
    for preceding in order[: order.index(role)]:
        need(
            ex.read(raw / preceding / "FINISHED.json")["status"] == ft.STATUS[preceding],
            "Role order",
        )
    return (ft.teacher if role == "teacher" else ft.learner)(core, args, plan, seal)


class Run(ft.old.PhaseBRun):
    def preflight(self, args):
        need(
            ROOT == SOURCE
            and args.seal == OUT / "SEAL.json"
            and OUT.resolve() == OUT
            and args.output.resolve() == args.output,
            "Pinned source, seal and destinations",
        )
        if args.command == "qualify":
            need(args.output == OUT / "qualification" / args.device, "Qualification layout")
        else:
            need(
                args.qualification == OUT / "qualification"
                and args.checkpoints == OUT / "checkpoints"
                and args.checkpoints.resolve() == args.checkpoints
                and args.output
                == (OUT / "raw" / args.role if args.command == "run-role" else OUT / "raw"),
                "Exclusive run layout",
            )
        return super().preflight(args)


RUN = Run(
    root=ROOT,
    entry=ENTRY,
    plan_path=audit.PLAN,
    tiny_pass=audit.TINY,
    roles=ft.ROLES,
    role_status=ft.STATUS,
    validate=audit.validate,
    load=ft.common.load,
    updates_native=True,
)
BODIES = dict.fromkeys(ft.ROLES, authorized)


def phase(args, training):
    source, core, seal, check, plan = RUN.preflight(args)
    qualified = RUN.qualification(args.qualification, seal, plan)
    raw, ckpt = args.output.resolve(), args.checkpoints.resolve()
    ex.require(
        raw.name == "raw" and ckpt.parent == raw.parent and ckpt.name == "checkpoints",
        "Fixed layout",
    )
    ex.require(not raw.is_relative_to(ROOT) and not ckpt.is_relative_to(ROOT), "Outside source")
    phase_dir = raw.parent / ("training" if training else "checks")
    ex.require(not phase_dir.exists(), "Exclusive phase; no retry")
    if training:
        retirement = gate(raw, ckpt, seal, plan, qualified)
    else:
        retirement = None
        ex.require(not raw.exists() and not ckpt.exists(), "Fresh trial only")
        raw.mkdir(parents=True, exist_ok=False)
        ckpt.mkdir(parents=True, exist_ok=False)
        ex.write_new(
            raw / "STARTED.json",
            dict(
                seal=seal,
                plan=plan,
                pid=os.getpid(),
                source_check=check,
                qualification=qualified,
                checkpoints=str(ckpt),
                controller="v27-x2-ft02",
            ),
        )
    roles = ft.TRAIN if training else ft.CHECKS
    ex.require(all(not (raw / r).exists() for r in roles), "No role reuse")
    phase_dir.mkdir(exist_ok=False)
    ex.write_new(
        phase_dir / "STARTED.json",
        dict(seal=seal, plan=plan, roles=list(roles), pid=os.getpid(), retirement=retirement),
    )
    args.output, args.checkpoints = raw, ckpt
    began = time.monotonic()
    result = dict(status=ex.INCOMPLETE, completed_roles=[], **ex.CEILING)
    result["native_weight_updates"] = None
    try:
        result["role_manifests"] = {}
        for role in roles:
            command = RUN.role_command(args, role)
            with (raw / f"{role}.log").open("x") as log:
                child = subprocess.Popen(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
                ex.write_new(raw / f"DISPATCH_{role}.json", dict(pid=child.pid, command=command))
                code = child.wait()
            ex.require(code == 0, f"{role} exited {code}; stop without retry")
            result["role_manifests"][role] = audit.role_receipt(raw, role, seal, plan)
            result["completed_roles"].append(role)
        for r in roles:
            need(result["role_manifests"][r] == ex.manifest(raw / r), "Immutable receipts")
            if r in ft.NAMES:
                ft.state_file(SimpleNamespace(checkpoints=ckpt), raw / r, r)
        need(
            {f.name for f in ckpt.iterdir()} == {ft.NAMES[r] for r in roles if r in ft.NAMES},
            "Exact checkpoint set",
        )
        result["summary"] = (
            audit.summary(raw, plan) if training else audit.checks_summary(raw, plan)
        )
        source.verify(ROOT, seal, ENTRY)
        ex.require(
            core.identity() == seal
            and RUN.qualification(args.qualification, seal, plan) == qualified,
            "Source/qualification unchanged",
        )
        result.update(
            native_weight_updates=sum(ft.UPDATES[r] for r in roles),
            status=audit.TRAINED if training else audit.CHECKED,
        )
    except BaseException as exc:
        result.update(error=f"{type(exc).__name__}: {exc}", traceback=traceback.format_exc())
    result["elapsed_seconds"] = time.monotonic() - began
    result["files"] = ex.manifest(phase_dir)
    ex.write_new(phase_dir / "FINISHED.json", result)
    if training or result["status"] != audit.CHECKED:
        terminal = {k: v for k, v in result.items() if k not in ("files", "role_manifests")}
        if training:
            terminal["completed_roles"] = [*ft.CHECKS, *result["completed_roles"]]
            if result["status"] == audit.TRAINED:
                terminal["native_weight_updates"] = sum(ft.UPDATES.values())
        terminal["files"] = ex.manifest(raw)
        ex.write_new(raw / "FINISHED.json", terminal)
    print(
        ex.canonical({k: v for k, v in result.items() if k not in ("files", "role_manifests")}),
        flush=True,
    )
    return int(result["status"] == ex.INCOMPLETE)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] in ("dispatch-checks", "dispatch-training"):
        parser = argparse.ArgumentParser()
        parser.add_argument("command", choices=("dispatch-checks", "dispatch-training"))
        for field in ("seal", "output", "checkpoints", "qualification"):
            parser.add_argument(f"--{field}", type=Path, required=True)
        args = parser.parse_args(argv)
        return phase(args, args.command == "dispatch-training")
    ex.require(
        argv and argv[0] in ("prepare-seal", "qualify", "run-role"),
        "Use the gated dispatch-checks and dispatch-training",
    )
    return RUN.main(BODIES, audit.summary, argv)


if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(main())
