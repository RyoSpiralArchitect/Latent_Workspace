"""Cross-check evidence pins against Git blobs and the loaded frozen recipe."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify_local as replay  # noqa: E402


def test_preparation_links_to_the_execution_commit():
    evidence = replay.read(HERE / "PREFLIGHT.json")
    seal = replay.physical
    root = replay.ROOT
    plan = replay.read(root / replay.gate.PLAN)
    replay.gate.validate(plan)
    assert evidence["execution_commit"] == seal.COMMIT
    assert evidence["seal_sha256"] == seal.SEAL
    assert evidence["plan_sha256"] == seal.PLAN == replay.gate.PIN
    assert not evidence["run_lease"]
    assert evidence["mac"]["cpu_passed"] == plan["qualification_cases"]
    assert (
        subprocess.check_output(
            ["git", "rev-parse", seal.COMMIT + "^"], cwd=root, text=True
        ).strip()
        == evidence["execution_parent"]
    )
    invocation = [
        "git",
        "ls-tree",
        "-r",
        "-z",
        "--name-only",
        seal.COMMIT,
        "--",
        "src",
        "scripts",
        "tests",
        "configs",
        "data/v10",
        "pyproject.toml",
    ]
    names = subprocess.check_output(invocation, cwd=root).decode().split("\x00")[:-1]
    assert len(names) == evidence["sealed_files"] == 1065
    hashes = {name: replay.SHA(root / name) for name in names}
    expected = {"source_commit": seal.COMMIT, "source_hashes": hashes}
    encoded = json.dumps(expected, allow_nan=False, sort_keys=True, indent=2) + "\n"
    assert hashlib.sha256(encoded.encode()).hexdigest() == seal.SEAL
    assert evidence["furnace"]["inputs"]["totals"] == plan["per_arm"]
    assert evidence["furnace"]["inputs"]["group_bytes"] == replay.ft.host.conversion_budget(plan)
    assert not evidence["furnace"]["inputs"]["cuda_initialized"]


def test_original_storage_links_to_both_identity_schemes():
    observed = replay.read(HERE / "ORIGINAL_STORAGE.json")
    evidence = replay.read(HERE / "PREFLIGHT.json")["furnace"]["snapshot"]
    expected = replay.read(replay.ROOT / "configs/v22/FULL_FT_RECOVERY_01.json")["backbone"]
    assert observed["expected"] == observed["predicted_from_storage"] == expected["identity"]
    assert observed["revision"] == evidence["revision"] == expected["revision"]
    assert observed["match"] and not observed["model_loaded"] and not observed["dispatched"]
    assert observed["shards"] == evidence["shards"] and len(observed["shards"]) == 3
    assert sum(x["parameters"] for x in observed["shards"]) == expected["parameters"]
    assert sum(x["tensors"] for x in observed["shards"]) == 291
    assert observed["tokenizer"] == evidence["tokenizer"]
