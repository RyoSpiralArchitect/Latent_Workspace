"""Offline V26 readout closure; explicit pinned terminals and matched evidence, no model.

Missing primary or preservation packages are reported without a winner. Hash mismatch,
malformed output, or contradictory receipts are errors, not missingness.
The preservation exchange format is documented in docs/v26/V27_BRANCHES.md.
"""

import argparse
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v26_readout_decision as rd  # noqa: E402

TRAIN = "169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949"
CAPTURE = (
    ROOT / "provenance/engineering/v26_phase_b_training_terminal_20261203/TERMINAL_RECEIPTS.json.gz"
)
WEIGHTS = {
    "A": "f532bb4a3ebd951c7fdc3d956d70c6c83605cab99a1e0c0857565285b7879841",
    "B": "e712bbb970de625a5451699f91a6bbedcf3a7550ba5e42a2b71e4ba9c3a8e34a",
}


def checked_file(path, expected):
    rd.require(
        re.fullmatch("[0-9a-f]{64}", str(expected)) is not None,
        "Independently pinned digest required",
    )
    data = path.read_bytes()
    rd.require(hashlib.sha256(data).hexdigest() == expected, f"Hash mismatch: {path.name}")
    return data


def bound(root, terminal, name):
    # name is always generated locally; metadata cannot redirect paths.
    meta = terminal["files"][name]
    data = checked_file(root / name, meta["sha256"])
    rd.require(len(data) == meta["bytes"], f"Length: {name}")
    return data


def rows(data):
    return [json.loads(s) for s in data.splitlines()]


def verify_sentinel_task(task, stream, receipt, frozen):
    """A matched Phase A cell is eligible only if its exact key was registered."""
    from v26_passage_readout import QUOTA, SELECTION_SHA256

    from latent_workspace.execution import canonical, plan_hash

    rd.require(
        receipt["file"] == f"sentinel_{task}.jsonl" and receipt["sha256"] == rd.sha(stream),
        f"Sentinel stream receipt {task}",
    )
    index = rd.pe.index(frozen)
    seen = set()
    matched = 0
    for item in rows(stream):
        got = item["actual"]
        key = got["id"], got["route"], got["cut"]
        rd.require(key not in seen and key in index, "Unique sentinel in Phase A")
        seen.add(key)
        ref = canonical(index[key]).encode()
        rd.require(
            rd.sha(ref) == item["reference_sha256"]
            and (canonical(got).encode() == ref) is item["match"],
            "Bitwise sentinel replay from frozen record",
        )
        matched += int(item["match"])
    rd.require(
        len(seen) == QUOTA[task] == receipt["cells"]
        and matched == receipt["matched"]
        and len(seen) - matched == receipt["mismatched"],
        f"Sentinel rows {task}",
    )
    # Match the pre-score producer's canonical key-set order, not JSONL emission order.
    digest = plan_hash(sorted(seen, key=canonical))
    rd.require(
        digest == SELECTION_SHA256[task] == receipt.get("selection_sha256"),
        f"Registered sentinel selection {task}",
    )


def native_preservation(root, pin, primary_pin, training_items):
    """Verify native six-role records and recompute the frozen flag inputs."""
    import v26_preservation_readout as pres

    t = json.loads(checked_file(root / "FINISHED.json", pin))
    roles = [f"{p}_{a}" for p in ("comparison", "mmlu_pro", "audit") for a in rd.CUT]
    rd.require(
        t["status"] == "V26_PRESERVATION_COMPLETE_NOT_VERDICT"
        and t["completed_roles"] == roles
        and t["summary"]["primary_terminal_sha256"] == primary_pin,
        "All secondary roles bound to this primary",
    )
    raw = {}
    for name in roles:
        arm = name[-1]
        role_end = json.loads(bound(root, t, name + "/FINISHED.json"))
        rd.require(role_end["status"] == f"V26_PRESERVATION_{name.upper()}_COMPLETE", name)
        chain = json.loads(bound(root, t, name + "/PRIMARY_CHAIN.json"))
        rd.require(chain["primary_terminal_sha256"] == primary_pin, "Same primary terminal")
        files = (
            ("INPUT_MANIFEST.json", "mmlu.jsonl", "worlds.jsonl", "free.jsonl")
            if name.startswith("comparison")
            else ("INPUT_MANIFEST.json", "direct.jsonl", "reasoning.jsonl")
            if name.startswith("mmlu_pro")
            else ("P_BANK.json", "DDEV_FINAL.json", "DDEV_SOURCE.json", "LAYER_CHANGES.json")
        )
        for filename in files:
            data = bound(root, t, name + "/" + filename)
            rd.require(
                role_end["files"][filename]["sha256"] == rd.sha(data), "Nested secondary receipt"
            )
        if name.startswith("audit"):
            layer = json.loads((root / name / "LAYER_CHANGES.json").read_bytes())
            expected = {f"block_{i:02d}" for i in range(32)} | {
                "model.embed_tokens.weight",
                "model.norm.weight",
                "lm_head.weight",
            }
            rd.require(
                layer["original"] == pres.ORIGINAL
                and layer["final"] == pres.NATIVE[arm]
                and set(layer["groups"]) == expected,
                "Pinned original vs final layer groups",
            )
            archive_ddev = json.loads(training_items[f"raw/arm_{arm}/DDEV_STEP32.json"])
            rd.require(
                json.loads((root / name / "DDEV_FINAL.json").read_bytes()) == archive_ddev,
                "Same final D-dev panel, not a fresh evaluation",
            )
            bank = json.loads((root / name / "P_BANK.json").read_bytes())
            result = pres.preservation_numbers(
                root / f"comparison_{arm}", root / f"mmlu_pro_{arm}", bank
            )
            rd.require(
                result == t["summary"]["preservation"][arm], "Independently replayed preservation"
            )
            raw[arm] = {
                "completed_panels": sorted(rd.REQUIRED_PANELS),
                "numbers": result["numbers"],
            }
    return raw


def inputs(path, folder):
    meta = json.loads((ROOT / "configs/v26" / folder / "MANIFEST.json").read_bytes())["files"][
        "INPUTS.json.gz"
    ]
    return json.loads(gzip.decompress(checked_file(path, meta["sha256"])))


def assemble(raw, raw_pin, preserve, preserve_pin, main_path, panel_path):
    if (raw is None) != (raw_pin is None) or (preserve is None) != (preserve_pin is None):
        raise ValueError("An evidence path must have a separately verified terminal hash")
    absent = [
        k
        for k, x in (
            ("passage_terminal", raw),
            ("preservation_terminal", preserve),
            ("phase_a_inputs", main_path),
            ("phase_b_panel", panel_path),
        )
        if x is None
    ]
    if absent:
        return dict(status="INCOMPLETE_READOUT", winner=None, missing=absent)
    terminal = json.loads(checked_file(raw / "FINISHED.json", raw_pin))
    names = ["base_sentinel", "arm_A", "arm_B"]
    rd.require(
        terminal["status"] == "V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT"
        and terminal["completed_roles"] == names,
        "All primary passage roles",
    )
    source_plan = json.loads(bound(raw, terminal, "STARTED.json"))["plan"]
    rd.require(
        source_plan["checkpoint_sha256"] == {"arm_" + x: v for x, v in WEIGHTS.items()}
        and source_plan["training_terminals"]["training/FINISHED.json"] == TRAIN,
        "Primary bound weights",
    )
    main_data = inputs(main_path, "depth_sweep_20261201")
    panel_data = inputs(panel_path, "phase_b_rows_20261202")["panel"]
    main, panel = {}, {}
    frozen = rd.load_phase_a(rd.PHASE_A)
    for role in names:
        end = json.loads(bound(raw, terminal, role + "/FINISHED.json"))
        rd.require(end["status"] == f"V26_PASSAGE_{role.upper()}_COMPLETE", "Primary role terminal")
        if role == "base_sentinel":
            sentinel = json.loads(bound(raw, terminal, role + "/SENTINEL.json"))
            for task in rd.TASKS:
                verify_sentinel_task(
                    task,
                    bound(raw, terminal, role + f"/sentinel_{task}.jsonl"),
                    sentinel["tasks"][task],
                    frozen[task],
                )
        else:
            arm = role[-1]
            summary = json.loads(bound(raw, terminal, role + "/PASSAGE.json"))
            rd.require(
                summary["arm"] == arm
                and summary["own_cut"] == rd.CUT[arm]
                and summary["status"] == "PASSAGE_CELLS_COMPLETE_NOT_G0_OR_QUALITY",
                "Passage role",
            )
            for split, group in (("main", main), ("replication", panel)):
                group[arm] = {}
                for task in rd.TASKS:
                    key = split + "_" + task
                    data = bound(raw, terminal, f"{role}/{key}.jsonl")
                    meta = summary["files"][key]
                    rd.require(
                        len(data) == meta["bytes"] and rd.sha(data) == meta["sha256"],
                        "Inner cell receipt",
                    )
                    group[arm][task] = rows(data)
    training_items = json.loads(gzip.decompress(CAPTURE.read_bytes()))
    packed = training_items["training/FINISHED.json"].encode()
    rd.require(rd.sha(packed) == TRAIN, "Training terminal")
    blocks = rd.compile_cells(
        main_items=main_data,
        panel_items=panel_data,
        frozen=frozen,
        main=main,
        panel=panel,
    )
    return rd.frozen_rule_after_g0(
        blocks,
        verified_training=json.loads(packed),
        sentinel=sentinel,
        verified_preservation=native_preservation(preserve, preserve_pin, raw_pin, training_items),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("passage_raw", "preservation", "phase_a_inputs", "phase_b_inputs"):
        p.add_argument("--" + n.replace("_", "-"), type=Path)
    p.add_argument("--passage-terminal-sha256")
    p.add_argument("--preservation-terminal-sha256")
    a = p.parse_args()
    print(
        json.dumps(
            assemble(
                a.passage_raw,
                a.passage_terminal_sha256,
                a.preservation,
                a.preservation_terminal_sha256,
                a.phase_a_inputs,
                a.phase_b_inputs,
            ),
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
    )
