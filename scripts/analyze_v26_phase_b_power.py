#!/usr/bin/env python3
"""V26 Phase B power pre-check from Phase A's sealed records alone (no model).

Reads Phase A's terminal receipt for branch B, its per-item cells and its input
bundle, and writes the frozen-host analogue half-widths that the frozen rule's
UNDERPOWERED flag uses (``depth_decision.power`` through
``phase_b_evidence.phase_a_power``). It records the hashes of everything read.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from latent_workspace import execution as ex  # noqa: E402
from latent_workspace import phase_b_evidence as pe  # noqa: E402

CRITERION = "configs/v26/PHASE_B_CRITERION_01.json"
ROLES = dict(boolq=["boolq"], squad=["squad_right", "squad_wrong"])


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cells(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--phase-a", required=True, type=Path, help="Phase A raw/ directory")
    p.add_argument("--inputs", required=True, type=Path, help="Phase A INPUTS.json.gz")
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    criterion = ex.read(ROOT / CRITERION)
    finished = ex.read(args.phase_a / "FINISHED.json")
    plan = ex.read(ROOT / "configs/v26/DEPTH_SWEEP_01.json")
    ex.require(finished["status"] == plan["pass_status"], f"Phase A status {finished['status']}")
    b = finished["summary"]["branch"]["branch_b"]
    read = {str(args.phase_a / "FINISHED.json"): sha(args.phase_a / "FINISHED.json")}
    result = dict(
        schema="ltws-v26-phase-b-power-01",
        criterion=dict(path=CRITERION, sha256=sha(ROOT / CRITERION)),
        branch_b=b,
    )
    if b is None:
        result.update(power=None, reason="Phase A named no branch B; Phase B does not run")
    else:
        bundle = json.loads(gzip.decompress(args.inputs.read_bytes()))
        read[str(args.inputs)] = sha(args.inputs)
        records = {}
        for task, roles in ROLES.items():
            records[task] = []
            for role in roles:
                path = args.phase_a / role / "cells.jsonl"
                read[str(path)] = sha(path)
                records[task] += cells(path)
        items = dict(boolq=bundle["boolq"], squad=bundle["squad"])
        result["power"] = pe.phase_a_power(records, items, b, criterion)
    result["read"] = read
    ex.write_new(args.output, result)
    print(json.dumps({k: v for k, v in result.items() if k != "read"}, indent=2))


if __name__ == "__main__":
    main()
