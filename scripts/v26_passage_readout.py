"""V26 Phase B passage readout kernels; no launch, restore, training or decision.

At the outer sealed role boundary verify both input manifests, model identity,
device/allocator policy, strict inference transition and model immutability.
Here the scoring functions, decoding, cell records and generation guards are
the Phase A implementations. Never read the reserve or substitute fresh golds.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import run_v26_depth_sweep as sweep  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

TASKS = ("boolq", "squad")
CUT = {"A": 4, "B": 8}
CENSUS = {"main": {"boolq": 3270, "squad": 1000}, "replication": {"boolq": 742, "squad": 1000}}
QUOTA = {"boolq": 256, "squad": 64}
ARCHIVE = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
PHASE_A_TERMINAL = "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64"
SALT = "v26-phase-b-base-sentinel-v1"
SELECTION_SHA256 = {
    "boolq": "5a8a14e24636a4bb441b03491d5a0ccddab1170159692ab29b615e8706feb2d4",
    "squad": "8c075e271fa4c2d52349de1dd1c73821955dd30007fd27433351ed1a260f746c",
}
ANCHORS = (("closed", None), ("inline", None), ("latent_empty", None))


def routes(split, task, arm):
    """Filter Phase A's original order, with no cross-cut SQuAD generation."""
    ex.require(task in TASKS and arm in CUT and split in CENSUS, "Unknown passage-cell scope")
    own = CUT[arm]
    if split == "replication":
        return (("right", own), ("wrong", own))
    cuts = (4, 8) if task == "boolq" else (own,)
    return ANCHORS + tuple((route, c) for route in ("right", "wrong") for c in cuts)


def _validate_items(items, n, task):
    ex.require(len(items) == n, f"{task}: item census")
    ids = [row["id"] for row in items]
    ex.require(all(type(i) is str and i for i in ids) and len(set(ids)) == n, "Unique item ids")
    for row in items:
        j = row["wrong"]
        ex.require(type(j) is int and 0 <= j < n, "Partner index")
        ex.require(row["group"] and items[j]["group"] != row["group"], "Cross-group wrong partner")
        ex.require(set(row["prompts"]) == {"closed", "inline", "latent"}, "Prompt routes")
        ex.require(all(row["prompts"].values()) and row["memory_ids"], "Nonempty query and passage")
        if task == "boolq":
            ex.require(type(row["label"]) is int and row["label"] in (0, 1), "BoolQ label")
        else:
            ex.require(row["golds"] and all(type(g) is str for g in row["golds"]), "SQuAD golds")


def _cells(row, items, task):
    roles = ("boolq",) if task == "boolq" else ("squad_right", "squad_wrong")
    return (cell for role in roles for cell in sweep.conditions(row, items, role))


def _score(row, task, cell, graphs, own, tokenizer, plan, device, guard):
    route, cut, prompt, memory = cell
    graph = graphs[own if cut is None else cut]
    if task == "boolq":
        score = sweep.boolq_cell(graph, row, prompt, memory, plan["candidate_tokens"], device)
    else:
        score = sweep.squad_cell(
            graph,
            row,
            prompt,
            memory,
            tokenizer,
            plan["squad_generation"],
            device,
            guard=sweep.every(guard, sweep.GUARD_EVERY),
        )
    return dict(
        id=row["id"],
        route=route,
        cut=cut,
        memory_tokens=len(memory),
        own_memory_tokens=len(row["memory_ids"]),
        query_tokens=len(prompt),
        **({"label": row["label"]} if task == "boolq" else {}),
        **score,
    )


def _policy(base, tokenizer, data, plan, own):
    ex.require(plan == ex.read(ROOT / sweep.PLAN), "Immutable Phase A scoring plan")
    sweep.validate(plan)
    ex.require(base.cut == own and not base.model.training, "Bound read cut and eval-mode host")
    ex.require(not any(p.requires_grad for p in base.model.parameters()), "Inference-only host")
    comparison = ex.read(ROOT / plan["comparison_plan"])
    backbone = ex.read(ROOT / comparison["training_plan"])["backbone"]
    sweep.same_tokenizer(data, tokenizer, backbone)


def _write_arm_task(path, split, task, arm, items, score, guard):
    expected = routes(split, task, arm)
    seen = tokens = 0
    with path.open("x") as fp:
        for index, row in enumerate(items):
            guard(f"{split}:{task}:{index}")
            cells = [c for c in _cells(row, items, task) if c[:2] in expected]
            ex.require(tuple(c[:2] for c in cells) == expected, "Complete ordered route matrix")
            for cell in cells:
                record = score(row, task, cell)
                ex.require(
                    (record["id"], record["route"], record["cut"]) == (row["id"], *cell[:2]),
                    "Scored cell identity",
                )
                sweep.previous.append(fp, record)
                seen += 1
                tokens += record["generated_tokens"] if task == "squad" else 0
    ex.require(seen == len(items) * len(expected), "Complete item-cell census")
    with path.open() as fp:
        table = sweep.tables((json.loads(line) for line in fp), task)
    return dict(
        file=path.name,
        sha256=ex.digest(path),
        bytes=path.stat().st_size,
        items=len(items),
        cells=seen,
        new_sequences=seen if task == "squad" else 0,
        generated_tokens=tokens,
        table=table,
    )


def run_arm(base, tokenizer, guard, data, panel, phase_a_plan, output, *, arm):
    """Write four exclusive, ID-bound cell streams + PASSAGE.json; return summary."""
    import torch

    ex.require(arm in CUT, "Phase B arm")
    own = CUT[arm]
    _policy(base, tokenizer, data, phase_a_plan, own)
    inputs = {"main": data, "replication": panel}
    for task in TASKS:
        for split, bundle in inputs.items():
            _validate_items(bundle[task], CENSUS[split][task], task)
        ex.require(
            not {r["id"] for r in data[task]}.intersection(r["id"] for r in panel[task]),
            "Replication is disjoint from Phase A",
        )
    graphs = sweep.graphs(base, cuts=[4, 8])
    device, files = next(base.parameters()).device, {}
    output = Path(output)

    def score(row, task, cell):
        return _score(row, task, cell, graphs, own, tokenizer, phase_a_plan, device, guard)

    with torch.no_grad():
        for split, bundle in inputs.items():
            for task in TASKS:
                name = f"{split}_{task}"
                files[name] = _write_arm_task(
                    output / f"{name}.jsonl", split, task, arm, bundle[task], score, guard
                )
    summary = dict(
        schema="v26-passage-readout-1",
        arm=arm,
        own_cut=own,
        files=files,
        status="PASSAGE_CELLS_COMPLETE_NOT_G0_OR_QUALITY",
    )
    ex.write_new(output / "PASSAGE.json", summary)
    return summary


def sentinel_keys(task, ids, count=None):
    """Pre-score balanced round-robin across all 17 Phase A routes/depths.

    Within each stratum rank by SHA-256 of (salt, task, route, cut, id); do
    not read a frozen score, label or length to choose a sentinel.
    """
    ex.require(task in TASKS, "Sentinel dataset")
    strata = ANCHORS + tuple((r, c) for r in ("right", "wrong") for c in sweep.CUTS)
    count = QUOTA[task] if count is None else count
    ex.require(0 < count <= len(ids) * len(strata) and len(ids) == len(set(ids)), "Sample census")
    selected = set()
    for i, (route, cut) in enumerate(strata):
        n = count // len(strata) + int(i < count % len(strata))

        def rank(item, route=route, cut=cut):
            return hashlib.sha256(ex.canonical([SALT, task, route, cut, item]).encode()).digest()

        for item in sorted(ids, key=lambda item: (rank(item), item))[:n]:
            selected.add((item, route, cut))
    ex.require(len(selected) == count, "Unique sentinel cells")
    return selected


def _frozen(task, selected, terminal):
    """Verify uncompressed bytes and size against the pre-existing Phase A run."""
    roles = ("boolq",) if task == "boolq" else ("squad_right", "squad_wrong")
    records, evidence = {}, {}
    for role in roles:
        name = f"{role}/cells.jsonl"
        path = ARCHIVE / (name + ".gz")
        h, size = hashlib.sha256(), 0
        with gzip.open(path, "rb") as fp:
            for line in fp:
                h.update(line)
                size += len(line)
                v = json.loads(line)
                key = (v["id"], v["route"], v["cut"])
                if key in selected:
                    ex.require(key not in records, "Duplicate Phase A sentinel cell")
                    records[key] = v
        evidence[name] = dict(bytes=size, sha256=h.hexdigest())
        ex.require(evidence[name] == terminal["files"][name], "Bound Phase A cell stream")
    ex.require(set(records) == selected, "All selected Phase A records present")
    return records, evidence


def _sentinel_task(path, task, items, selected, frozen, score, guard):
    """Canonical-byte compare includes the BoolQ logit hash or all SQuAD token IDs."""
    matched = mismatched = tokens = 0
    ids = {key[0] for key in selected}
    with path.open("x") as stream:
        for n, row in enumerate(items):
            if row["id"] not in ids:
                continue
            guard(f"sentinel:{task}:{n}")
            for cell in _cells(row, items, task):
                key = (row["id"], *cell[:2])
                if key not in selected:
                    continue
                actual = score(row, task, cell)
                ref = ex.canonical(frozen[key]).encode()
                equal = ref == ex.canonical(actual).encode()
                sweep.previous.append(
                    stream,
                    dict(
                        actual=actual, match=equal, reference_sha256=hashlib.sha256(ref).hexdigest()
                    ),
                )
                matched += int(equal)
                mismatched += int(not equal)
                tokens += actual["generated_tokens"] if task == "squad" else 0
    ex.require(matched + mismatched == len(selected), "Sentinel coverage")
    keys = sorted(selected, key=ex.canonical)
    return dict(
        file=path.name,
        sha256=ex.digest(path),
        cells=len(selected),
        matched=matched,
        mismatched=mismatched,
        new_sequences=len(selected) if task == "squad" else 0,
        generated_tokens=tokens,
        selection_sha256=ex.plan_hash(keys),
    )


def run_sentinel(base, tokenizer, guard, data, phase_a_plan, output):
    """Fresh original host only; mismatches disable gain, never trigger a retry."""
    import torch

    _policy(base, tokenizer, data, phase_a_plan, 4)
    path = ARCHIVE / "FINISHED.json"
    ex.require(ex.digest(path) == PHASE_A_TERMINAL, "Reference Phase A terminal")
    terminal = ex.read(path)
    ex.require(
        terminal["status"] == phase_a_plan["pass_status"]
        and terminal["summary"]["branch"]["branch_b"] == 8,
        "Phase A branch",
    )
    graphs = sweep.graphs(base)
    device = next(base.parameters()).device
    output = Path(output)
    tasks = {}

    def score(row, task, cell):
        return _score(row, task, cell, graphs, 4, tokenizer, phase_a_plan, device, guard)

    with torch.no_grad():
        for task in TASKS:
            items = data[task]
            _validate_items(items, CENSUS["main"][task], task)
            selected = sentinel_keys(task, [r["id"] for r in items])
            ex.require(
                ex.plan_hash(sorted(selected, key=ex.canonical)) == SELECTION_SHA256[task],
                "Pre-scoring fixed sentinel selection",
            )
            ref, evidence = _frozen(task, selected, terminal)
            tasks[task] = _sentinel_task(
                output / f"sentinel_{task}.jsonl", task, items, selected, ref, score, guard
            )
            tasks[task]["reference_files"] = evidence
    out = dict(
        schema="v26-phase-a-replay-sentinel-1",
        match=all(t["mismatched"] == 0 for t in tasks.values()),
        tasks=tasks,
        selection_salt=SALT,
        phase_a_finished_sha256=PHASE_A_TERMINAL,
    )
    ex.write_new(output / "SENTINEL.json", out)
    return out
