"""Offline replay of the selected training evidence and paired diagnostic panels."""

import argparse
import gzip
import hashlib
import json
import math
import sys
import tempfile
from collections import Counter
from pathlib import Path

from recover import names

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ROLES = ("arm_A", "arm_B")
TERMINAL = "V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY"


def require(condition, label):
    if not condition:
        raise ValueError(label)


def verify():
    capture = HERE / "TERMINAL_RECEIPTS.json.gz"
    m = json.loads(gzip.decompress(capture.read_bytes()))
    require(sorted(m) == names(), "paths")
    obs = json.loads((HERE / "FURNACE_VERIFICATION.json").read_bytes())

    def sha(name):
        return hashlib.sha256(m[name].encode("utf8")).hexdigest()

    def read(name):
        return json.loads(m[name])

    raw = read("raw/FINISHED.json")
    training = read("training/FINISHED.json")
    for name, key in (
        ("raw/FINISHED.json", "raw_finished_sha256"),
        ("training/FINISHED.json", "training_finished_sha256"),
        ("checks/FINISHED.json", "checks_finished_sha256"),
        ("SOURCE_SEAL.json", "source_seal_sha256"),
    ):
        require(sha(name) == obs[key], name)
    require(raw["status"] == training["status"] == TERMINAL, "pass")
    plan = read("training/STARTED.json")["plan"]
    seal = read("SOURCE_SEAL.json")
    for name, digest in seal["source_hashes"].items():
        require(hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, f"source: {name}")
    for n in ("raw/STARTED.json", "training/STARTED.json", "checks/STARTED.json"):
        require(seal == read(n)["seal"] and plan == read(n)["plan"], n)
    for n in names():
        folder, sep, name = n.partition("/")
        if sep and name != "FINISHED.json":
            expected = read(folder + "/FINISHED.json")["files"][name]
            require(sha(n) == expected["sha256"] and len(m[n].encode()) == expected["bytes"], n)
    require(
        sha("CANARY_RETIREMENT.json") == read("training/STARTED.json")["retirement"]["sha256"],
        "retirement binding",
    )
    sys.path.insert(0, str(ROOT / "scripts"))
    import run_v26_phase_b as sealed

    with tempfile.TemporaryDirectory(prefix="ltws-v26-offline-") as folder:
        temp = Path(folder)
        for name in names():
            if name.startswith("raw/"):
                dest = temp / name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(m[name].encode("utf8"))
        require(
            sealed.summary(temp / "raw", plan) == raw["summary"] == training["summary"],
            "sealed summary replay",
        )
    results = {}
    all_windows = []
    paired_keys = []
    for role in ROLES:

        def get(n):
            return read("raw/" + role + "/" + n + ".json")

        body = obs["bodies"][role]
        save = get("CHECKPOINT_" + role + "_step32.pt")
        final_state = get("STATE_" + role + "_step32.pt")
        require(
            save["sha256"] == body["sha256"]
            and save["bytes"] == body["bytes"]
            and save["state_sha256"] == body["state_sha256"],
            role + ": checkpoint",
        )
        windows = []
        tokens = Counter()
        step_rows = 0
        for i in range(1, 33):
            d = get(f"step{i}")
            rows, after = d["rows"], d["update"]
            windows.append([[r["key"], r["tokens"]] for r in rows])
            require(d["state"]["history"] == windows, f"{role}: history {i}")
            step_rows += len(rows)
            for k in ("world", "preservation", "distillation"):
                tokens[k] += sum(r["tokens"] for r in rows if sealed.gradient_role(r) == k)
            require(
                after["completed_steps"] == i
                and after["distillation_tokens_seen"] == tokens["distillation"]
                and after["preservation_tokens_seen"] == tokens["preservation"]
                and after["tokens_seen"] == tokens["world"] + tokens["preservation"],
                f"{role}: cursors {i}",
            )
            if i == 32:
                require(d["state"] == final_state, f"{role}: final state")
        require(
            step_rows == 2259
            and len(windows) == 32
            and tokens == {"world": 4097, "preservation": 16763, "distillation": 5755},
            role,
        )
        all_windows.append(windows)
        snapshots = {}
        arm_panel_keys = []
        for n in ("BASE", "STEP32"):
            dd, dev = get("DDEV_" + n), get("DEV_" + n)
            summaries = {}
            keys = []
            for panel, label in ((dd, "distillation_KL"), (dev, "development_NLL")):
                sums, counts = Counter(), Counter()
                for row in panel["rows"]:
                    if label == "distillation_KL":
                        for pos, val in zip(row["position_types"], row["kl_terms"], strict=True):
                            kind = f"{row['kind']}/{pos}"
                            counts[kind] += 1
                            sums[kind] += val
                    else:
                        counts[row["bucket"]] += row["supervised_tokens"]
                        sums[row["bucket"]] += row["loss_sum"]
                reference = (
                    panel["mean_kl_by_kind_position"]
                    if label == "distillation_KL"
                    else panel["mean_nll_by_bucket"]
                )
                expected_counts = (
                    panel["positions_by_kind_position"]
                    if label == "distillation_KL"
                    else panel["tokens_by_bucket"]
                )
                require(
                    dict(counts) == expected_counts
                    and set(counts) == set(reference)
                    and all(
                        math.isclose(
                            sums[k] / counts[k], reference[k], rel_tol=1e-12, abs_tol=1e-12
                        )
                        for k in reference
                    ),
                    role + label,
                )
                keys.append([r["key"] for r in panel["rows"]])
                require(len(keys[-1]) == len(set(keys[-1])), "unique panel keys")
                summaries[label] = dict(
                    mean=reference, counts=dict(counts), rows=len(panel["rows"])
                )
            snapshots[n] = summaries
            arm_panel_keys.append(keys)
        require(arm_panel_keys[0] == arm_panel_keys[1], "same pre/post panel")
        paired_keys.append(arm_panel_keys[0])
        results[role] = dict(
            steps=32,
            backward_rows=step_rows,
            tokens=tokens,
            cut=dd["cut"],
            panels=snapshots,
            peak_cuda_reserved_bytes=get("FINISHED")["outcome"]["peak_cuda_reserved_bytes"],
            elapsed_seconds=get("FINISHED")["elapsed_seconds"],
            checkpoint=body,
        )
    require(
        all_windows[0] == all_windows[1] and paired_keys[0] == paired_keys[1],
        "matched exposure and dev keys",
    )
    shares = raw["summary"]["world_gradient_share"]
    return dict(
        status=TERMINAL,
        source_commit=obs["source_commit"],
        sealed_source_count=len(seal["source_hashes"]),
        compact_receipts=len(m),
        raw_manifest_entries=obs["canonical_raw_manifest_entries"],
        archive_sha256=hashlib.sha256(capture.read_bytes()).hexdigest(),
        raw_terminal_sha256=obs["raw_finished_sha256"],
        training_terminal_sha256=obs["training_finished_sha256"],
        elapsed_seconds=training["elapsed_seconds"],
        training_updates=64,
        engineering_updates=4,
        replay_updates=1,
        all_updates=69,
        arms=results,
        gradient_shares=raw["summary"]["gradient_shares"],
        world_gradient_share_B_over_A=shares["B"] / shares["A"],
        world_dominance_condition_met=shares["B"] > 2 * shares["A"],
        diagnostic_only=True,
        old_expression_gate=raw["old_expression_gate"],
        winner=raw["winner"],
        non_regression=raw["non_regression"],
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser()
    cli.add_argument("--write-new", action="store_true")
    args = cli.parse_args()
    report = verify()
    path = HERE / "TERMINAL_BINDING.json"
    if args.write_new:
        with path.open("x") as f:
            json.dump(report, f, sort_keys=True, indent=2)
            f.write("\n")
    else:
        require(json.loads(path.read_bytes()) == report, "report replay")
    print(
        report["status"],
        report["compact_receipts"],
        report["training_updates"],
        report["world_gradient_share_B_over_A"],
    )
