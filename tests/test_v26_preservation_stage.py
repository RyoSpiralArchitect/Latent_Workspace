"""Offline guards on the separately staged V26 preservation follow-up."""

import copy
import gzip
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v26_preservation_stage as stage  # noqa: E402


def test_fixed_sequential_plan():
    p = stage.ex.read(ROOT / stage.PLAN)
    stage.validate(p)
    assert stage.ROLES == (
        "comparison_A",
        "comparison_B",
        "mmlu_pro_A",
        "mmlu_pro_B",
        "audit_A",
        "audit_B",
    )
    assert sum(stage.COUNTS.values()) == 488


@pytest.mark.parametrize(
    "field,value",
    [
        ("primary_source_commit", "c" * 40),
        ("planned_sequences", {}),
        ("roles", ["audit_A"]),
        ("no_retry", False),
        ("primary_plan_sha256", "d" * 64),
    ],
)
def test_refuse_plan_drift(field, value):
    p = stage.ex.read(ROOT / stage.PLAN)
    p[field] = value
    with pytest.raises(ValueError):
        stage.validate(p)


def test_primary_chain_rechecks_status_and_inner_manifests(tmp_path, monkeypatch):
    rel = "provenance/engineering/v26_phase_b_training_terminal_20261203/TERMINAL_RECEIPTS.json.gz"
    with gzip.open(ROOT / rel) as f:
        sources = json.loads(json.load(f)["SOURCE_SEAL.json"])["source_hashes"]
    seal = dict(source_commit=stage.PRIMARY_SOURCE, source_hashes=sources)
    primary = stage.ex.read(ROOT / stage.primary.PLAN)
    plan = stage.ex.read(ROOT / stage.PLAN)
    base = tmp_path / "fixture"
    raw = base / "raw"
    raw.mkdir(parents=True)
    write = stage.ex.write_new
    write(base / "SOURCE_SEAL.json", seal)
    monkeypatch.setattr(stage, "PRIMARY_SEAL", stage.ex.digest(base / "SOURCE_SEAL.json"))
    plan["primary_seal_sha256"] = stage.PRIMARY_SEAL
    write(raw / "STARTED.json", dict(seal=seal, plan=primary))
    for r in stage.primary.ROLES:
        d = raw / r
        d.mkdir()
        write(d / "STARTED.json", dict(plan=primary, seal=seal))
        if r == "base_sentinel":
            write(d / "SENTINEL.json", {"match": False})
        count = primary["planned_sequences"][r]
        write(
            d / "FINISHED.json",
            dict(
                status=stage.primary.STATUS[r],
                new_sequences=count,
                outcome=dict(new_sequences=count),
                files=stage.ex.manifest(d),
            ),
        )
    end = dict(
        status=primary["pass_status"],
        completed_roles=list(stage.primary.ROLES),
        summary=stage.primary.summary(raw, primary),
        files=stage.ex.manifest(raw),
    )
    write(raw / "FINISHED.json", end)
    monkeypatch.setattr(stage, "PRIMARY", base)
    monkeypatch.setattr(stage.primary, "bound_training", lambda: {})
    verified = stage.bound_primary(plan)
    assert verified["primary_terminal_sha256"] == stage.ex.digest(raw / "FINISHED.json")
    changed = copy.deepcopy(end)
    changed["completed_roles"] = ["base_sentinel", "arm_A"]
    (raw / "FINISHED.json").write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="closed canonical"):
        stage.bound_primary(plan)
    (raw / "FINISHED.json").write_text(json.dumps(end))
    (raw / "base_sentinel" / "SENTINEL.json").write_text('{"match":true}')
    with pytest.raises(ValueError, match="manifest"):
        stage.bound_primary(plan)
