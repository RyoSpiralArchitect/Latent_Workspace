import copy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v27_diagnostic as d  # noqa: E402
import sequence_v26_v27_readouts as q  # noqa: E402


def test_known_plan():
    p = d.ex.read(ROOT / d.PLAN)
    d.validate(p)
    assert sum(p["planned_sequences"].values()) == 824
    assert sum(p["planned_mechanism_forwards"].values()) == 1728


@pytest.mark.parametrize(
    "k,v",
    [
        ("no_retry", False),
        ("roles", ["arm_A"]),
        ("probe_inputs", {}),
        ("planned_mechanism_forwards", {}),
        ("planned_sequences", {}),
        ("resources", {}),
    ],
)
def test_no_scope_or_resource_relaxation(k, v):
    p = d.ex.read(ROOT / d.PLAN)
    p[k] = v
    with pytest.raises(ValueError):
        d.validate(p)


def test_hook_identity_and_removal():
    import torch

    m = torch.nn.Sequential(torch.nn.Linear(4, 4))
    old = d.hook_state(m)
    h = m[0].register_forward_hook(lambda *a: None)
    assert d.hook_state(m) != old
    h.remove()
    assert d.hook_state(m) == old


def test_reject_success_without_base_replay(tmp_path):
    p = tmp_path / "raw/base_sentinel"
    p.mkdir(parents=True)
    d.ex.write_new(
        tmp_path / "raw/FINISHED.json",
        dict(
            status="V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT",
            completed_roles=["base_sentinel", "arm_A", "arm_B"],
            new_sequences=14064,
            summary={"sentinel_match": True},
        ),
    )
    d.ex.write_new(
        p / "SENTINEL.json",
        dict(
            match=True,
            tasks={"boolq": {"cells": 256, "matched": 255}, "squad": {"cells": 64, "matched": 64}},
        ),
    )
    with pytest.raises(ValueError, match="baseline mismatch"):
        q.original_complete(tmp_path)


def test_separate_predecessor_complete_and_integrity(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    seal = {"identity": "here"}
    monkeypatch.setattr(d, "PRES", tmp_path)
    monkeypatch.setattr(d.primary.common, "load", lambda _: SimpleNamespace(identity=lambda: seal))
    monkeypatch.setattr(d.prior, "bound_primary", lambda _: {"primary_terminal_sha256": "binding"})
    d.ex.write_new(tmp_path / "SOURCE_SEAL.json", seal)
    d.ex.write_new(raw / "STARTED.json", dict(seal=seal, plan=d.ex.read(ROOT / d.prior.PLAN)))
    (raw / "rows").write_bytes(b"results")
    ok = dict(
        status=d.prior.PASS,
        completed_roles=list(d.prior.ROLES),
        new_sequences=488,
        summary=dict(primary_terminal_sha256="binding"),
        files=d.ex.manifest(raw),
    )
    path = raw / "FINISHED.json"
    d.ex.write_new(path, ok)
    assert d.predecessors({})["preservation_terminal_sha256"] == d.ex.digest(path)
    bad = copy.deepcopy(ok)
    bad["status"] = "INCOMPLETE_NO_RETRY"
    path.write_text(d.ex.canonical(bad))
    with pytest.raises(ValueError, match="ended successfully"):
        d.predecessors({})
    path.write_text(d.ex.canonical(ok))
    (raw / "rows").write_bytes(b"tamper")
    with pytest.raises(ValueError, match="full manifest"):
        d.predecessors({})
