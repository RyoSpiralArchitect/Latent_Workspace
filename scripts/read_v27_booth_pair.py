"""Audit both closed FT03 × Booth-01 traces before scoring either.

Read-only with respect to the acquisition and training bundles. On first
projection, emit only compact labels, decisions, suffix IDs and receipts.
A second invocation without --write must reproduce every output byte.
"""

import argparse
import gzip
import json
import math
import os
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import read_v27_booth_original as original  # noqa: E402
import run_v27_booth_pair as run  # noqa: E402
import score_v27_booth_original as scoring  # noqa: E402
import verify_v27_booth_original as compact  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

SOURCE = "cad2fc7bee3fd043c3d6f0eeaad5caa9bbebe0a9"
TREE = "395eba4f19dae04214c8b888a1f4e71f14aa2904"
SEAL = "d2f1ba1312b24fd3def93b9b034bf4bf8e6ed11a146db7f60d076321e8a1a816"
TRAIN = ROOT / "provenance/engineering/v27_x2_ft03_20261227"
N = run.booth.COUNT
POLICY = run.booth.pilot.POLICY
ARMS = run.ROLES


def ensure(value, expected, what):
    need(encoded(value) == encoded(expected), what)


def lines(path):
    with path.open("rb") as stream:
        for line in stream:
            yield json.loads(line)


def record(folder, arm):
    name = f"arm_{arm}_step32.pt"
    rec = run.read(TRAIN / "TRAINING_VERIFICATION.json")
    need(
        rec["status"] == "VERIFIED"
        and rec["training_sha256"] == run.TERMINAL
        and rec["raw_sha256"] == run.RAW
        and rec["source_commit"] == run.TRAINING,
        "training audit",
    )
    item = rec["bodies"][name].copy()
    check = item.pop("save_receipt_sha256")
    with gzip.open(TRAIN / "TRAINING_RECEIPTS.json.gz") as f:
        archive = json.load(f)
    meta = archive[f"raw/arm_{arm}/CHECKPOINT_{name}.json"]
    need(
        sha(meta.encode()) == check
        and json.loads(meta) == item
        and item["sha256"] == run.BODIES[arm]
        and sha(archive["training/FINISHED.json"].encode()) == run.TERMINAL
        and sha(archive["raw/FINISHED.json"].encode()) == run.RAW,
        "checkpoint lineage",
    )
    state = json.loads(archive[f"raw/arm_{arm}/STATE_{name}.json"])
    need(state["completed_steps"] == 32 and state["native"] == run.NATIVE[arm], "FT03 native state")
    first = run.read(folder / "ORIGINAL.json")
    need(
        run.digest(folder / "ORIGINAL.json") == run.base.p.panel.BODY
        and first["sha256"] == run.booth.ORIGINAL_SHA,
        "original graph",
    )
    ensure(
        run.read(folder / "BODY_BEFORE.json"),
        dict(sha256=run.NATIVE[arm], graph=first["graph"], receipt=item),
        "trained graph",
    )
    ensure(
        run.read(folder / "BODY.json"),
        dict(before=run.NATIVE[arm], after=run.NATIVE[arm], equal=True),
        "immutable trained state",
    )


def resources(folder, window, phases, admit_row=None):
    cfg = run.read(run.CONFIG)
    limits = cfg["resources"]
    admission = run.read(folder / "ADMISSION.json")
    first = admission["resources"]
    ensure(
        admission,
        dict(
            resources=first,
            runtime=cfg["expected_runtime"],
            limits=limits,
            snapshot=run.g.REV,
            repository=run.g.REPO,
        ),
        "physical entry",
    )
    pid = run.read(folder / "STARTED.json")["pid"]
    pre = run.read(window)
    check = runpy.run_path(str(run.base.WINDOW))["passing"]
    need(
        type(pid) is int
        and pid > 0
        and first["clients"] == []
        and pre["passed"] is True
        and len(pre["samples"]) == 5
        and pre["samples"][0]["gpu_uuid"] == first["uuid"]
        and check(pre["samples"]),
        "physical window",
    )
    if admit_row is not None:
        precheck = admit_row["just_before"]
        need(
            admit_row["passed"] is True
            and check([*pre["samples"], precheck])
            and 0 <= precheck["mono"] - pre["samples"][-1]["mono"] <= 60,
            "fresh admission",
        )
    last = 0
    mins = {k: first[k] for k in ("free", "disk", "available")}
    run.g.check_floors(first, limits, first["uuid"], 0, admission=True)
    expected = [
        "before_body_hash",
        "before_restore",
        "after_restore",
        *phases,
        "after_pulses",
        "complete",
    ]
    for row, phase in zip(lines(folder / "RESOURCES.jsonl"), expected, strict=True):
        elapsed = row["elapsed"]
        need(
            row["phase"] == phase
            and row["total"] == first["total"]
            and set(row["clients"]) <= {pid}
            and math.isfinite(elapsed)
            and last <= elapsed,
            "guard identity and order",
        )
        if phase == "before_restore":
            need(row["available"] >= 56 * run.g.GIB, "snapshot floor")
        run.g.check_floors(dict(row, clients=[]), limits, first["uuid"], elapsed)
        for k in mins:
            mins[k] = min(mins[k], row[k])
        last = elapsed
    peak = 0
    for row, phase in zip(lines(folder / "ALLOCATOR.jsonl"), phases, strict=True):
        need(
            row["phase"] == phase
            and 0
            < row["allocated_before"]
            == row["allocated_after"]
            <= row["reserved_after"]
            <= row["reserved_before"]
            <= limits["allocator_cap_gib"] * run.g.GIB,
            "generation allocator",
        )
        peak = max(peak, row["reserved_before"])
    return dict(
        elapsed=last, min_bytes=mins, peak_sampled_reserved_bytes=peak, guards=len(expected)
    )


def check_trajectory(folder, arm, admit, tasks, tok, terminal, admit_row):
    end = folder / "FINISHED.json"
    need(run.digest(end) == terminal, "role terminal")
    ensure(run.read(end), run.end_record(folder, arm, SOURCE, TREE), "terminal census")
    start = run.read(folder / "STARTED.json")
    ensure(
        start,
        dict(
            pid=start["pid"],
            source=SOURCE,
            tree=TREE,
            window=run.digest(admit),
            cut=4,
            policy=POLICY,
            no_retry=True,
            **run.identity(arm),
        ),
        "role start",
    )
    record(folder, arm)
    phases, report = original.replay(tasks, list(lines(folder / "PULSES.jsonl")), tok)
    need(
        report["complete_by_route"] == run.booth.lineage()["planned"]
        and report["first_dtypes"] == {"torch.bfloat16": N},
        "whole pair and precision",
    )
    sample = resources(folder, admit, phases, admit_row)
    return dict(
        **report, **sample, arm=arm, native=run.NATIVE[arm], terminal=terminal, forwards=len(phases)
    )


def check_pair(bundle, terminal, tokenizer):
    need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "offline replay hides GPU")
    root = bundle / "furnace"
    need(
        set(p.name for p in root.iterdir()) == {"I", "W", "STARTED.json", "FINISHED.json"},
        "pair closure",
    )
    need(run.digest(root / "FINISHED.json") == terminal, "terminal pin")
    pre = bundle / "PREFLIGHT.json"
    seal = bundle / "PREIMPORT.json"
    need(run.digest(seal) == SEAL and run.read(seal)["source_commit"] == SOURCE, "execution seal")
    for name, value in run.read(seal)["source_hashes"].items():
        need(run.digest(ROOT / name) == value, "execution input changed: " + name)
    need(run.read(bundle / "exit.json")["exit"] == 0, "dispatcher")
    checks = [
        json.loads(line)
        for line in (bundle / "dispatch.log").read_text().splitlines()
        if line.startswith('{"passed":')
    ]
    need(len(checks) == 2, "admission receipts")
    ensure(
        run.read(pre),
        dict(
            bodies=run.BODIES,
            native=run.NATIVE,
            reference=run.REFERENCE,
            source=SOURCE,
            hf_round_trips=N,
            policy=POLICY,
            forwards=0,
            runtime=run.read(run.CONFIG)["expected_runtime"],
        ),
        "preflight",
    )
    start = dict(
        source=SOURCE,
        order=list(ARMS),
        planned=N * 2,
        no_retry=True,
        reference=run.REFERENCE,
        preflight=run.digest(pre),
        seal=SEAL,
    )
    ends = {a: run.digest(root / a / "FINISHED.json") for a in ARMS}
    ensure(run.read(root / "STARTED.json"), start, "one matched pair")
    ensure(run.read(root / "FINISHED.json"), run.pair_end(start, ends), "closed pair")
    tok = run.booth.pilot.form.tokenizer(tokenizer)
    tasks = run.booth.parent(bundle / "inputs/prompts", tok)
    return {
        arm: check_trajectory(
            root / arm, arm, bundle / f"admit_{arm}.json", tasks, tok, ends[arm], check
        )
        for arm, check in zip(ARMS, checks, strict=True)
    }


def project(folder, arm, tokenizer, report):
    tok = scoring.panel.tokenizer(tokenizer)
    tasks, labels = scoring.panel.material(tokenizer)
    ensure(
        scoring.panel.audit(tasks, labels),
        run.read(run.booth.LOCK)["development"]["views"],
        "label seals",
    )
    native = {x["key"]: i for i, x in tasks.items()}
    scored = {}
    replies = bytearray()
    for row in lines(folder / "PULSES.jsonl"):
        idx = native[row["key"]]
        need(idx not in scored, "unique decision")
        outcome = scoring.project(tok, idx, labels, row)
        ensure(
            compact.verify_row(tok, labels, idx, outcome),
            original.pilot.answer(row),
            "literal projection",
        )
        scored[idx] = outcome
        replies.extend(encoded(original.pilot.answer(row)))
    need(scored.keys() == labels.keys() and sha(replies) == report["replies_sha256"], "all replies")
    ensure(
        run.read(folder / "FINISHED.json"),
        run.end_record(folder, arm, SOURCE, TREE),
        "unchanged inputs",
    )
    need(run.digest(folder / "FINISHED.json") == report["terminal"], "unchanged terminal")
    return {
        "REPLIES.jsonl": bytes(replies),
        "DECISIONS.jsonl": b"".join(map(encoded, scored.values())),
    }


def results(bundle, terminal, tokenizer):
    reports = check_pair(bundle, terminal, tokenizer)
    compact.verify(tokenizer)
    data = {}
    for arm in ARMS:
        folder = bundle / "furnace" / arm
        files = project(folder, arm, tokenizer, reports[arm])
        for name, blob in files.items():
            data[f"{arm}_{name}"] = blob
        for name in ("FINISHED.json", "BODY_BEFORE.json", "BODY.json", "STARTED.json"):
            data[f"{arm}_{name}"] = (folder / name).read_bytes()
    data["FINISHED.json"] = (bundle / "furnace/FINISHED.json").read_bytes()
    need(sha(data["FINISHED.json"]) == terminal, "pair terminal unchanged")
    data["READBACK.json"] = encoded(
        dict(
            source=SOURCE,
            tree=TREE,
            terminal=terminal,
            reports=reports,
            original=run.REFERENCE,
            files={k: sha(v) for k, v in data.items()},
        )
    )
    return data


def write_or_compare(data, out, write):
    if write:
        out.mkdir(mode=0o700, exist_ok=False)
        for k, blob in data.items():
            with (out / k).open("xb") as f:
                f.write(blob)
    need(all((out / k).read_bytes() == v for k, v in data.items()), "projection drift")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("bundle", "out", "tokenizer"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--terminal", required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    products = results(args.bundle, args.terminal, args.tokenizer)
    write_or_compare(products, args.out, args.write)
    print(json.dumps(json.loads(products["READBACK.json"]), sort_keys=True))
