#!/usr/bin/env python3
"""Offline V26 passage contrasts. Descriptive CLI; the formal rule requires verified G0.

The CLI accepts original Phase-A cells/receipts and, optionally, two *finished*
passage-role directories. It does not treat passage completion as full readout.
No GPU, model, generation, weight update or reserve split is involved.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from latent_workspace import phase_b_evidence as pe  # noqa: E402

TASKS = ("boolq", "squad")
MAIN = {"boolq": 3270, "squad": 1000}
PANEL = {"boolq": 742, "squad": 1000}
CUT = {"A": 4, "B": 8}
METRICS = {"boolq": ("accuracy",), "squad": ("f1", "exact", "contains")}
PHASE_A = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
CRITERION = ROOT / "configs/v26/PHASE_B_CRITERION_01.json"
TERMINAL_SHA = "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64"
CRITERION_SHA = "6db9dd93a7738ddcf6fbae45ebbd1bd367a1f8d68fd3ff9480db45c9648f4202"
REQUIRED_PANELS = {
    "mmlu570",
    "mmlu_pro280",
    "world",
    "free_generation",
    "p_bank_kl",
    "d_dev_kl",
    "layer_change",
}


def require(flag, reason):
    if not flag:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_phase_a(root):
    terminal = (root / "FINISHED.json").read_bytes()
    require(sha(terminal) == TERMINAL_SHA, "Wrong Phase A terminal")
    manifest = json.loads(terminal)["files"]
    out = {task: [] for task in TASKS}
    for role in ("boolq", "squad_right", "squad_wrong"):
        name = f"{role}/cells.jsonl"
        path = root / name
        data = (
            path.read_bytes()
            if path.is_file()
            else gzip.decompress(Path(f"{path}.gz").read_bytes())
        )
        expected = manifest[name]
        require(
            len(data) == expected["bytes"] and sha(data) == expected["sha256"], f"Phase A {role}"
        )
        task = "boolq" if role == "boolq" else "squad"
        out[task].extend(json.loads(line) for line in data.splitlines())
    return out


def populations(items):
    return {t: [x["id"] for x in items[t]] for t in TASKS}


def score(row, metric):
    v = row[pe.METRIC_FIELDS[metric]]
    if metric == "accuracy":
        require(type(v) is bool, "Expected bool correctness")
        require(type(row["predicted"]) is int and row["predicted"] in (0, 1), "BoolQ prediction")
        require(type(row["label"]) is int and row["label"] in (0, 1), "BoolQ label")
        require(v == (row["label"] == row["predicted"]), "BoolQ correctness and label disagree")
    else:
        require(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1, f"{metric} score")
        require(metric == "f1" or v in (0, 1), "Binary exact and containment")
    return float(v)


def schema(task, own_cut, panel=False):
    cuts = [own_cut] if task == "squad" or panel else sorted(CUT.values())
    routes = [(r, c) for c in cuts for r in ("right", "wrong")]
    return routes if panel else [(r, None) for r in pe.ANCHORS] + routes


def check_matrix(records, ids, task, cut, *, panel=False):
    cells = pe.index(records)
    require(len(ids) == len(set(ids)) and len(ids) > 0, "Unique nonempty ids")
    keys = {(i, r, c) for i in ids for r, c in schema(task, cut, panel)}
    require(
        set(cells) == keys,
        f"{task} missing or extra cell(s): {len(keys - set(cells))}/{len(set(cells) - keys)}",
    )
    for row in records:
        for metric in METRICS[task]:
            score(row, metric)
    return cells


def diag(records, ids, task, cut):
    cells = pe.index(records)
    all_metrics = {}
    for metric in METRICS[task]:
        values = {
            r: [score(cells[i, r, c], metric) for i in ids]
            for r, c in [("right", cut), ("wrong", cut), *[(r, None) for r in pe.ANCHORS]]
        }
        means = {r: fmean(v) for r, v in values.items()}
        contrasts = {
            r: means["right"] - means[r] for r in ("wrong", "latent_empty", "closed", "inline")
        }
        out = dict(means=means, right_minus=contrasts)
        if metric in ("accuracy", "exact"):
            out["right_vs_other_counts"] = {}
            for r in ("wrong", "latent_empty", "closed", "inline"):
                pairs = Counter(zip(values["right"], values[r], strict=True))
                out["right_vs_other_counts"][r] = {
                    "right_only": pairs[1, 0],
                    "other_only": pairs[0, 1],
                    "both": pairs[1, 1],
                    "neither": pairs[0, 0],
                }
        all_metrics[metric] = out
    right = [cells[i, "right", cut] for i in ids]
    if task == "boolq":
        outputs = {
            label: sum(cells[i, route, c]["predicted"] for i in ids)
            for label, route, c in (
                ("right_yes", "right", cut),
                ("wrong_yes", "wrong", cut),
                ("empty_yes", "latent_empty", None),
                ("closed_yes", "closed", None),
            )
        }
    else:
        outputs = {
            "mean_answer_words": fmean(r["answer_words"] for r in right),
            "contains_but_not_exact": sum(r["contains"] == 1 and r["exact"] == 0 for r in right),
            "empty_answers": sum(not r["answer"].strip() for r in right),
        }
    return dict(n=len(ids), metrics=all_metrics, outputs=outputs)


def compile_cells(*, main_items, panel_items, frozen, main, panel):
    """Compile exact Phase-A rows to aligned frozen-rule blocks. Does not assert G0."""
    ids, pids = populations(main_items), populations(panel_items)
    out = dict(
        ids=ids,
        clusters={},
        frozen={},
        arms={x: {"scores": {}, "outputs": {}} for x in CUT},
        replication={},
    )
    for task in TASKS:
        out["clusters"][task] = pe.clusters(main_items[task])
        require(not set(ids[task]) & set(pids[task]), "Panel overlaps validation IDs")
        reps = dict(ids=pids[task], clusters=pe.clusters(panel_items[task]), arms={})
        out["replication"][task] = reps
        out["frozen"][task] = {
            m: pe.frozen_block(frozen[task], ids[task], m, tuple(CUT.values()))
            for m in METRICS[task]
        }
        for arm, cut in CUT.items():
            rows = main[arm][task]
            check_matrix(rows, ids[task], task, cut)
            panel_cells = check_matrix(panel[arm][task], pids[task], task, cut, panel=True)
            a = out["arms"][arm]
            a["scores"][task] = {m: pe.arm_block(rows, ids[task], m, cut) for m in METRICS[task]}
            a["outputs"][task] = pe.outputs(rows, ids[task], task, cut)
            reps["arms"][arm] = {
                m: {
                    "ids": pids[task],
                    **{
                        r: [score(panel_cells[i, r, cut], m) for i in pids[task]]
                        for r in ("right", "wrong")
                    },
                }
                for m in METRICS[task]
            }
    return out


def sentinel_match(receipt):
    """A missing/short replay is missing; a *complete* disagreeing replay is False."""
    if receipt is None:
        return None
    require(
        receipt["schema"] == "v26-phase-a-replay-sentinel-1"
        and receipt["phase_a_finished_sha256"] == TERMINAL_SHA
        and set(receipt["tasks"]) == set(TASKS),
        "Sentinel identity",
    )
    for t, n in (("boolq", 256), ("squad", 64)):
        q = receipt["tasks"][t]
        require(
            all(type(q[k]) is int and q[k] >= 0 for k in ("cells", "matched", "mismatched"))
            and q["cells"] == n == q["matched"] + q["mismatched"],
            "Full sentinel census",
        )
    match = all(receipt["tasks"][t]["mismatched"] == 0 for t in TASKS)
    require(receipt["match"] is match, "Sentinel mismatch accounting")
    return match


def frozen_rule_after_g0(blocks, *, verified_training, verified_preservation, sentinel):
    """Downstream of a SHA-pinned run verifier; no CLI accepts a free-form attestation.

    The caller must authenticate the *whole* training/readout/replication/preservation
    receipts first. Never use this function to infer completion from a directory name,
    an output file's presence, a tiny/sample panel, or zeros for unknown values.
    In particular, absent arm/preservation evidence is not a win for the other arm.
    """
    from latent_workspace import depth_decision as dd

    missing = []
    if verified_training is None:
        missing.append("training")
    if blocks is None:
        missing.append("main_or_replication_cells")
    match = sentinel_match(sentinel)
    if match is None:
        missing.append("base_sentinel")
    for arm in CUT:
        p = (verified_preservation or {}).get(arm, {})
        if not REQUIRED_PANELS <= set(p.get("completed_panels", [])) or not set(
            dd.PRESERVATION_KEYS
        ) <= set(p.get("numbers", {})):
            missing.append(f"{arm}_preservation")
    if missing:
        return dict(status="INCOMPLETE_READOUT", winner=None, missing=missing)
    require(
        verified_training["status"] == "V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY"
        and verified_training["completed_roles"] == ["arm_A", "arm_B"]
        and verified_training["native_weight_updates"] == 64,
        "Unverified training terminal",
    )
    raw = CRITERION.read_bytes()
    require(sha(raw) == CRITERION_SHA, "Frozen criterion")
    audit = json.loads((ROOT / "configs/v26/phase_b_rows_20261202/MANIFEST.json").read_bytes())[
        "audit"
    ]["panel"]
    require(
        all(
            len(blocks["replication"][task]["ids"]) == audit[task]["items"]
            and len(set(blocks["replication"][task]["clusters"])) == audit[task]["groups"]
            for task in TASKS
        ),
        "Frozen replication census",
    )
    shares = verified_training["summary"]["world_gradient_share"]
    evidence = dict(
        blocks,
        sentinel_match=match,
        arms={
            x: {
                **blocks["arms"][x],
                "complete": True,
                "preservation": verified_preservation[x]["numbers"],
                "world_gradient_share": shares[x],
            }
            for x in CUT
        },
    )
    return dd.phase_b_decision(evidence, json.loads(raw), CUT["B"])


def load_arm(folder, arm, ids):
    """Verify every passage stream (not only the metrics selected for display)."""
    receipt = (folder / "PASSAGE.json").read_bytes()
    d = json.loads(receipt)
    require(
        d["schema"] == "v26-passage-readout-1"
        and d["status"] == "PASSAGE_CELLS_COMPLETE_NOT_G0_OR_QUALITY"
        and d["arm"] == arm
        and d["own_cut"] == CUT[arm],
        "Passage receipt identity",
    )
    require(
        set(d["files"]) == {f"{split}_{t}" for t in TASKS for split in ("main", "replication")},
        "Registered passage files",
    )
    result = {}
    for task in TASKS:
        for split, census in (("main", MAIN), ("replication", PANEL)):
            key = f"{split}_{task}"
            meta = d["files"][key]
            require(
                meta["file"] == key + ".jsonl" and meta["items"] == census[task],
                "Passage file and item census",
            )
            data = (folder / (key + ".jsonl")).read_bytes()
            require(
                len(data) == meta["bytes"] and sha(data) == meta["sha256"], "Passage stream hash"
            )
            rows = [json.loads(s) for s in data.splitlines()]
            require(meta["cells"] == len(rows), "Passage cell census")
            population = ids[task] if split == "main" else sorted({r["id"] for r in rows})
            require(len(population) == census[task], "Population size")
            if split == "replication":
                require(not set(population) & set(ids[task]), "Validation overlap")
            check_matrix(rows, population, task, CUT[arm], panel=split == "replication")
            if split == "main":
                result[task] = rows
    return result, sha(receipt)


def reference_report(root=PHASE_A, *, arm_dirs=None):
    frozen = load_phase_a(root)
    ids = {task: [r["id"] for r in frozen[task] if r["route"] == "closed"] for task in TASKS}
    require(all(len(ids[t]) == len(set(ids[t])) == MAIN[t] for t in TASKS), "Frozen census")
    out = dict(
        scope="FROZEN_HOST_DESCRIPTIVE_NOT_TRAINED_READOUT",
        phase_a_finished_sha256=TERMINAL_SHA,
        winner=None,
        own_cut_reference={
            arm: {t: diag(frozen[t], ids[t], t, c) for t in TASKS} for arm, c in CUT.items()
        },
    )
    desc = {}
    for arm, folder in (arm_dirs or {}).items():
        rows, digest = load_arm(folder, arm, ids)
        out["scope"] = "PASSAGE_DESCRIPTIVE_ONLY_NOT_G0"
        stats = {t: diag(rows[t], ids[t], t, CUT[arm]) for t in TASKS}
        deltas = {}
        for task in TASKS:
            metric = METRICS[task][0]
            fr = out["own_cut_reference"][arm][task]["metrics"][metric]["means"]
            tr = stats[task]["metrics"][metric]["means"]
            # A rising right-minus-wrong could be entirely due to wrong deteriorating.
            delta = {r: tr[r] - fr[r] for r in tr}
            deltas[task] = dict(
                route_deltas=delta,
                content_gain=delta["right"] - delta["wrong"],
                net_of_empty=delta["right"] - delta["latent_empty"],
            )
        desc[arm] = dict(receipt_sha256=digest, statistics=stats, own_cut_changes=deltas)
    out["trained"] = desc
    out["missing_trained_arms"] = sorted(set(CUT) - set(desc))
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase-a", type=Path, default=PHASE_A)
    parser.add_argument("--arm-a", type=Path, help="Finished cut-4 passage role directory")
    parser.add_argument("--arm-b", type=Path, help="Finished cut-8 passage role directory")
    args = parser.parse_args()
    dirs = {x: d for x, d in (("A", args.arm_a), ("B", args.arm_b)) if d is not None}
    print(
        json.dumps(
            reference_report(args.phase_a, arm_dirs=dirs), sort_keys=True, indent=2, allow_nan=False
        )
    )
