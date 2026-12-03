"""V26 passage runner: frozen real receipts and a real tiny-v3 cut 4/8 restore."""

import gzip
import json
import random
import sys
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v26_passage_eval as run  # noqa: E402
from test_distillation_owner import setup, update  # noqa: E402

from latent_workspace.optimizer_state import rng_state, tree_hash  # noqa: E402


def test_live_final_receipts_match_new_readout_bindings(tmp_path, monkeypatch):
    folder = ROOT / "provenance/engineering/v26_phase_b_training_terminal_20261203"
    archive = json.loads(gzip.decompress((folder / "TERMINAL_RECEIPTS.json.gz").read_bytes()))
    for name in run.HASHES:
        target = tmp_path / name
        target.parent.mkdir(parents=True)
        target.write_bytes(archive[name].encode())
    monkeypatch.setattr(run, "TRAIN", tmp_path)
    result = run.bound_training()
    for arm, cut in (("arm_A", 4), ("arm_B", 8)):
        name = f"CHECKPOINT_{arm}_step32.pt.json"
        path = tmp_path / "raw" / arm
        path.mkdir(parents=True)
        (path / name).write_bytes(archive[f"raw/{arm}/{name}"].encode())
        saved = run.bound_receipt(path, name, result["role_manifests"][arm])
        assert (saved["completed_steps"], saved["sha256"]) == (32, run.WEIGHTS[arm])
        performed = json.loads(archive[f"raw/{arm}/FINISHED.json"])["outcome"]
        assert performed["cut"] == cut and performed["native_weight_updates"] == 32
    with (tmp_path / "training/FINISHED.json").open("ab") as stream:
        stream.write(b" ")
    with pytest.raises(ValueError, match="Original training receipt"):
        run.bound_training()


@pytest.mark.parametrize("damage", ("bytes", "symlink"))
def test_bound_receipt_rejects_altered_or_aliased_file(tmp_path, damage):
    path = tmp_path / "record.json"
    path.write_bytes(b'{"ready":1}')
    manifest = run.ex.manifest(tmp_path)
    if damage == "bytes":
        path.write_bytes(b'{"ready":2}')
    else:
        path.rename(tmp_path / "other")
        path.symlink_to(tmp_path / "other")
    with pytest.raises(ValueError, match="Bound training file"):
        run.bound_receipt(tmp_path, "record.json", manifest)


@pytest.mark.parametrize("arm,cut", (("arm_A", 4), ("arm_B", 8)))
def test_real_v3_checkpoint_is_restored_at_training_cut_before_inference(
    tmp_path, monkeypatch, arm, cut
):
    prev_threads = torch.get_num_threads()
    torch.set_num_threads(2)
    try:
        _integrated_restore(tmp_path, monkeypatch, arm, cut)
    finally:
        torch.set_num_threads(prev_threads)


def _integrated_restore(tmp_path, monkeypatch, arm, cut):
    # Same reader helper as the real arms. Only external data/host providers
    # and big-model identities/denominators are replaced by tiny fixtures.
    trained = setup(tmp_path / "data", layers=9, cut=cut)
    owner = trained.owner
    update(owner)
    destination = tmp_path / "trial"
    ckpts = destination / "checkpoints"
    folder = destination / "raw" / arm
    ckpts.mkdir(parents=True)
    folder.mkdir(parents=True)
    name = f"{arm}_step1.pt"
    saved = owner.save(ckpts / name)
    state = run.common.fingerprint(owner)
    p, d = run.train.cursors(owner)

    def write(key, data):
        run.ex.write_new(folder / key, data)

    write(f"CHECKPOINT_{name}.json", saved)
    write(f"STATE_{name}.json", state)
    write(f"PRESERVATION_{name}.json", p)
    write(f"DISTILLATION_{name}.json", d)
    write("CONTEXT.json", dict(optimizer=asdict(owner.config), contract=trained.contract))
    write(
        "FINISHED.json",
        dict(
            outcome=dict(
                training_tokens_seen=owner.tokens_seen,
                preservation_tokens_seen=p["tokens_seen"],
                distillation_tokens_seen=d["tokens_seen"],
            )
        ),
    )
    manifests = {arm: run.ex.manifest(folder)}
    monkeypatch.setattr(run, "bound_training", lambda: {"role_manifests": manifests})
    monkeypatch.setattr(run, "TRAIN", destination)
    monkeypatch.setattr(run, "SOURCE", trained.contract["source_commit"])
    monkeypatch.setattr(run, "WEIGHTS", {arm: saved["sha256"]})
    monkeypatch.setattr(run.train, "load_v22", lambda _: ([], [], None, None))
    monkeypatch.setattr(run.train, "banks", lambda *_: (trained.P, trained.D))
    opened = []
    host = SimpleNamespace(
        legacy=SimpleNamespace(
            backward=SimpleNamespace(
                host_available=lambda: opened.append("snapshot_guard") or 128 * run.ex.GIB
            )
        )
    )
    monkeypatch.setattr(run.common, "load", lambda _: host)
    args = SimpleNamespace(output=tmp_path / "results")
    args.output.mkdir()
    plan = dict(
        arms={arm[-1]: dict(checkpoint=name, cut=cut)},
        reference_plan=run.train.REFERENCE_PLAN,
        training_updates_per_arm=1,
        training_ce_tokens_per_arm=owner.tokens_seen,
        training_preservation_tokens=p["tokens_seen"],
        prepared=dict(training_distillation_positions=d["tokens_seen"]),
    )
    # A fresh V22-style original host is constructed at cut 4 for *both*
    # roles. The new reader must set cut 8 before strict owner reconstruction.
    fresh = setup(tmp_path / "data", layers=9, cut=4)
    random.seed(972)
    torch.manual_seed(116)
    run.restore_at(fresh.owner.graph, args, arm, plan, {}, {"source_commit": run.SOURCE})
    restored = run.ex.read(args.output / "RESTORE.json")
    assert restored["exact"] and restored["cut"] == fresh.owner.graph.cut == cut
    # The transition to eval belongs to previous.prepare, not restore_at.
    assert fresh.owner.graph.training
    assert run.ex.canonical(restored["fingerprint"]) == run.ex.canonical(state)
    assert restored["checkpoint"] == saved
    assert opened == ["snapshot_guard"]
    assert tree_hash(fresh.owner.graph.model.state_dict()) == state["native"]
    assert tree_hash(rng_state()) == state["rng"]


def test_plan_and_collection_do_not_silently_skip_cuda_or_7b():
    plan = run.ex.read(ROOT / run.PLAN)
    run.validate(plan)
    assert plan["qualification_devices"] == ["cpu", "cuda"]
    assert plan["qualification_cpu_mkldnn_enabled"] is False
    assert plan["qualification_gpu_limit_gib"] == 4 and plan["qualification_wall_seconds"] == 900
    assert "tests/test_v26_passage_runner.py" in plan["qualification_test_files"]
    assert "tests/test_v26_passage_readout.py" in plan["qualification_test_files"]
    assert plan["resources"]["disk_free_gib"] == 50
    assert not run.RUN.updates_native and run.RUN.roles == ("base_sentinel", "arm_A", "arm_B")
    with pytest.raises(ValueError):
        run.validate(dict(plan, roles=["arm_A", "arm_B"]))
