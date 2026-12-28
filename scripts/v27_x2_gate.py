"""X2-FT03 admission and receipt replay. This module never starts a job or deletes a file."""

from __future__ import annotations

import math
import statistics

import v27_x2_training as ft

from latent_workspace import execution as ex

need = ex.require
exact = ft.common.exact
ROOT = ft.old.ROOT
PLAN = "configs/v27/X2_FT_03.json"
PIN = "204e8659881e5b4bb7b6951da1f5cf29fbc3c461be9657c737d310f7c4adb30a"
BOOTH = ROOT / "provenance/engineering/v27_booth01_original_20261226"
PRIOR = ROOT / "provenance/inventory/v27_x2_prior_weights_20261226/DELETED.json"
TINY = "V27_X2_FT03_TINY_PASS_NOT_7B"
CHECKED = "V27_X2_FT03_TWO_EXACT_REPLAYS_NOT_TRAINING"
TRAINED = "V27_X2_FT03_TWO_FULL_UPDATES_32_EACH_NOT_QUALITY"


def validate(plan):
    need(ex.digest(ROOT / PLAN) == PIN, "Unmodified execution plan")
    exact(plan, ex.read(ROOT / PLAN), "committed plan")
    prior = ROOT / "configs/v27/X2_FT_01.json"
    recovery = plan["recovery"]
    need(ex.digest(prior) == recovery["prior_plan_sha256"], "Original FT01 recipe")
    first = ex.read(prior)
    trial_fields = {
        "schema",
        "worktree",
        "output_root",
        "qualification_test_files",
        "qualification_cases",
    }
    frozen = {k: v for k, v in first.items() if k not in trial_fields}
    exact({k: plan[k] for k in frozen}, frozen, "Frozen FT01 numerical and exposure fields")
    for name in ("ft02_plan", "ft02_archive", "ft02_result", "ft03_protocol"):
        path = ROOT / recovery[name]
        need(not path.is_symlink() and ex.digest(path) == recovery[name + "_sha256"], name)
    second = ex.read(ROOT / recovery["ft02_plan"])
    exact(
        {k: recovery[k] for k in second["recovery"]},
        second["recovery"],
        "Preserve FT02 recovery pins",
    )
    exact(
        {k: v for k, v in plan.items() if k not in trial_fields and k != "recovery"},
        {k: v for k, v in second.items() if k not in trial_fields and k != "recovery"},
        "Preserve FT02 scientific fields",
    )
    need(
        plan["schema"] == "ltws-v27-x2-ft-03"
        and ft.host.conversion_budget(plan) == 1 << 30
        and all(plan[k] not in (first[k], second[k]) for k in ("output_root", "worktree")),
        "Independent FT03 with explicit 1 GiB conversion budget",
    )
    need(
        set(plan) == set(first) | {"recovery"}
        and second["qualification_test_files"]
        == first["qualification_test_files"] + ["tests/test_v27_x2_host.py"]
        and second["qualification_cases"] == first["qualification_cases"] + 19
        and plan["qualification_test_files"]
        == second["qualification_test_files"]
        + [
            "tests/test_v27_host_imports.py",
            "tests/test_native_audit.py",
            "tests/test_v27_x2_efficiency.py",
        ]
        and plan["qualification_cases"] == second["qualification_cases"] + 55,
        "Retain FT01 and FT02 suites and include all controller and conversion cases",
    )
    for path, key in (
        (recovery["protocol"], "protocol_sha256"),
        (recovery["archive"], "archive_sha256"),
    ):
        need(ex.digest(ROOT / path) == recovery[key], "Pinned recovery record")
    deps = plan["prerequisites"]
    for path, field in (
        (BOOTH / "EVIDENCE.json", "booth_evidence_sha256"),
        (BOOTH / "FINISHED.json", "booth_terminal_sha256"),
        (BOOTH / "REPLIES.jsonl", "booth_replies_sha256"),
        (BOOTH / "STRATUM.jsonl", "booth_control_stratum_sha256"),
        (BOOTH / "POSITION.json", "booth_ordinal_sha256"),
        (BOOTH / "ORDINALS.jsonl", "booth_ordinal_cells_sha256"),
        (PRIOR, "prior_retirement_sha256"),
        (ROOT / "configs/v27/FT_READINESS_01.json", "readiness_sha256"),
        (ROOT / ft.old.PLAN, "legacy_sha256"),
    ):
        need(not path.is_symlink() and ex.digest(path) == deps[field], f"Pinned input: {field}")
    need(ex.digest(ROOT / plan["hypotheses"]) == plan["hypotheses_sha256"], "Frozen predictions")
    legacy = ft.recipe(plan)
    need(
        plan["resources"] == legacy["resources"]
        and plan["checkpoint_max_bytes"] == legacy["checkpoint_max_bytes"]
        and plan["write_reserve_bytes"] == ft.old.snapshots.WRITE_RESERVE
        and plan["qualification_test_files"][: len(legacy["qualification_test_files"])]
        == legacy["qualification_test_files"],
        "Retain historical floors and all prior tests",
    )
    need(
        ft.meter.LEDGER == plan["x2_ledger_sha256"]
        and ft.meter.schedule()["total"] == plan["per_arm"],
        "Immutable exposure",
    )
    need(
        tuple(plan["checks_order"]) == ft.CHECKS and tuple(plan["training_order"]) == ft.TRAIN,
        "No order selection",
    )


def projection(times, windows, timing):
    """Same warm-window estimator as V26, stratified for the new trailer."""
    need(len(times) == len(windows) == 2, "Two measured updates")
    for i, (ts, w) in enumerate(zip(times, windows, strict=True), 1):
        nr = w["old_rows"]
        rows = ts["rows"]
        need(
            ts["step"] == w["step"] == i
            and len(rows) == w["rows"] == nr + 8
            and len({x["key"] for x in rows}) == len(rows)
            and all(x["role"] in ("ce", "distillation") for x in rows[:nr])
            and all(x["role"] == "binding" for x in rows[nr:]),
            "Warm row coverage",
        )
        need(
            all(
                type(v) in (float, int) and math.isfinite(v) and v > 0
                for v in [
                    ts["step_seconds"],
                    *(r[k] for r in rows for k in ("row_seconds", "hash_seconds")),
                ]
            ),
            "Missing or invalid timing",
        )
    rows = times[1]["rows"]
    old = statistics.fmean(r["row_seconds"] for r in rows[:-8])
    x = statistics.fmean(r["row_seconds"] for r in rows[-8:])
    step = max(t["step_seconds"] for t in times)
    seconds = (
        timing["legacy_rows"] * old
        + timing["binding_rows"] * x
        + timing["updates"] * step
        + timing["overhead_seconds"]
    )
    need(seconds <= timing["limit_seconds"], f"Time admission: {seconds}")
    return dict(
        legacy_row_s=old,
        binding_row_s=x,
        step_s=step,
        forecast_seconds=seconds,
        limit_seconds=timing["limit_seconds"],
    )


def closed(folder, expected):
    end = ex.read(folder / "FINISHED.json")
    files = ex.manifest(folder)
    files.pop("FINISHED.json")
    need(end["status"] == expected and files == end["files"], "Closed manifest: " + folder.name)
    return end


def role_receipt(raw, role, seal, plan):
    folder = raw / role
    start = ex.read(folder / "STARTED.json")
    end = closed(folder, ft.STATUS[role])
    n = ft.UPDATES[role]
    need(
        start["seal"] == seal
        and start["role"] == role == end["role"]
        and start["plan"] == plan
        and start["output"] == str(raw / role)
        and start["checkpoints"] == str(raw.parent / "checkpoints")
        and end["outcome"]["native_weight_updates"] == n
        and all(end[k] == v for k, v in (ex.CEILING | dict(native_weight_updates=n)).items()),
        "Exact role and ceilings: " + role,
    )
    return ex.manifest(folder)


def expected_counts(ledger, stop):
    return {x: sum(w[x] for w in ledger[:stop]) for x in "CPDX"}


def reviewed(raw, role, plan):
    folder = raw / role
    end = ex.read(folder / "FINISHED.json")
    outcome = end["outcome"]
    peak = outcome["peak_cuda_reserved_bytes"]
    need(
        end["status"] == ft.STATUS[role]
        and end["native_weight_updates"] == outcome["native_weight_updates"] == ft.UPDATES[role]
        and type(peak) is int
        and 0 < peak <= plan["resources"]["allocator_cap_gib"] * ex.GIB
        and 0 < end["elapsed_seconds"] <= plan["resources"]["max_elapsed_seconds"],
        "Role resources",
    )
    return outcome


def matched(start, repeat, *, checking):
    """Exact step-two after file load; full fresh starts omit only the optional spill hash."""
    for a, b in zip(start["rows"], repeat["rows"], strict=True):
        digest = a["accumulated_gradient_sha256"]
        need(type(digest) is str and len(digest) == 64 and int(digest, 16) >= 0, "Spill digest")
        if not checking:
            need("accumulated_gradient_sha256" not in b, "No debug hash in science")
    expected = (
        start
        if checking
        else start
        | dict(
            rows=[
                {k: v for k, v in r.items() if k != "accumulated_gradient_sha256"}
                for r in start["rows"]
            ]
        )
    )
    exact(expected, repeat, "step replay incl. all rows, losses, optimizer, RNG, updates, witness")


def check_learner(raw, role, plan, ledger):
    o = reviewed(raw, role, plan)
    stop = 32 if role in ft.TRAIN else 2
    replay = role.startswith("replay_")
    route = plan["arms"][role[-1]]
    need(
        o["cut"] == plan["cut"]
        and o["route"] == route
        and o["exact_replay"] is replay
        and o["counts"] == expected_counts(ledger, stop)
        and o["backward_rows"] == sum(w["rows"] for w in ledger[int(replay) : stop])
        and o["checkpoints"] == int(not replay),
        "Exact role, route and positions",
    )
    folder = raw / role
    if role == "canary_I":
        ft.host.reference(folder, plan["recovery"]["reference"])
    for i in range(1 + int(replay), stop + 1):
        step = ex.read(folder / f"step{i}.json")
        ft.host.inspect(
            folder,
            i,
            step["update"],
            plan["resources"]["host_abort_available_gib"] * ex.GIB,
            group_bytes=ft.host.conversion_budget(plan),
        )
        meta = ledger[i - 1]
        rows = step["rows"]
        cursor = step["cursors"]
        order = [(x["key"], x["tokens"]) for x in rows]
        need(
            len(rows) == meta["rows"]
            and ex.plan_hash(order) == meta["order"]
            and ex.plan_hash(order[:-8]) == meta["old_order"]
            and cursor["steps"]
            == step["state"]["completed_steps"]
            == step["update"]["completed_steps"]
            == i
            and cursor["counts"] == expected_counts(ledger, i)
            and cursor["route"] == route
            and step["witness"]["step"] == i
            and step["witness"]["route"] == route
            and cursor["history_sha256"] == ex.plan_hash(step["state"]["history"]),
            "Scheduled step",
        )
        for j, row in enumerate(rows):
            need(
                row == ex.read(folder / f"step{i}_row{j}.json")
                and (row["role"] == "binding") == (j >= len(rows) - 8)
                and (
                    row["ce_denominator"],
                    row["preservation_denominator"],
                    row["distillation_denominator"],
                )
                == (meta["C"], meta["P"], meta["D"]),
                "Bound row receipt",
            )
        if i <= 2 and (replay or role in ft.TRAIN):
            matched(ex.read(raw / ("canary_" + role[-1]) / f"step{i}.json"), step, checking=replay)
    return o


def checkpoint(raw, role):
    name = ft.NAMES[role]
    path = raw / role
    receipt = ex.read(path / f"CHECKPOINT_{name}.json")
    step = 32 if role in ft.TRAIN else 1
    record = ex.read(path / f"step{step}.json")
    need(
        receipt["path"] == name
        and receipt["completed_steps"] == step
        and 0 < receipt["bytes"] <= 28 * ex.GIB
        and len(receipt["sha256"]) == len(receipt["state_sha256"]) == 64
        and ex.read(path / f"STATE_{name}.json") == record["state"]
        and ex.read(path / f"CURSORS_{name}.json") == record["cursors"],
        "Exact snapshot receipt",
    )
    return receipt


def checks_summary(raw, plan):
    cfg = ft.recipe(plan)
    ledger = ft.meter.schedule()["ledger"]
    teacher = reviewed(raw, "teacher", plan)
    need(teacher["original"] == ft.old.original_sha256(cfg), "Same original P/D host")
    for label, rows, positions in (
        ("P", cfg["teacher_rows"], cfg["teacher_positions"]),
        ("D", cfg["prepared"]["distillation_rows"], cfg["prepared"]["distillation_positions"]),
    ):
        info = teacher["banks"][label]
        need(
            info["rows"] == rows == info["sentinels"]
            and info["positions"] == positions
            and info["archive_match"] is True,
            "Teacher identity, rows, positions and sentinels",
        )
    results = {r: check_learner(raw, r, plan, ledger) for r in ft.CHECKS[1:]}
    data = {}
    for arm, route in plan["arms"].items():
        canary = "canary_" + arm
        replay = "replay_" + arm
        c, r = raw / canary, raw / replay
        restore = ex.read(r / "RESTORE.json")
        proof = ex.read(r / "REPLAY.json")
        file = checkpoint(raw, canary)
        payload = ex.read(c / "STEP2_PAYLOAD.json")
        need(
            restore == dict(exact=True, reference=canary, checkpoint=file)
            and proof == dict(exact=True, route=route, **payload)
            and payload == ex.read(r / "STEP2_PAYLOAD.json")
            and ex.read(c / "STARTED.json")["pid"] != ex.read(r / "STARTED.json")["pid"]
            and ex.read(c / "CONTEXT.json")["contract"] == ex.read(r / "CONTEXT.json")["contract"],
            "Independent same-route restore",
        )
        times = [ex.read(c / f"TIMING_{n}.json") for n in (1, 2)]
        for i, t in enumerate(times, 1):
            need(
                [(v["key"], v["role"]) for v in t["rows"]]
                == [(v["key"], v["role"]) for v in ex.read(c / f"step{i}.json")["rows"]],
                "Timing covers same rows",
            )
        data[arm] = dict(
            route=route,
            checkpoint=file,
            proof=proof,
            timing=projection(times, ledger[:2], plan["timing"]),
        )
    for name in ("INITIAL.json", "EXECUTION.json"):
        exact(*(ex.read(raw / ("canary_" + a) / name) for a in "IW"), "Same start")
    exact(
        *(ex.read(raw / ("canary_" + a) / "step1.json")["rows"][:-8] for a in "IW"),
        "Same old rows including pre-X accumulated gradients",
    )
    return dict(
        routes=data,
        original=teacher["original"],
        banks=teacher["banks"],
        peaks={r: v["peak_cuda_reserved_bytes"] for r, v in results.items()},
        engineering_updates=sum(ft.UPDATES[r] for r in ft.CHECKS),
        legacy_first_prefix_equal=True,
    )


def summary(raw, plan):
    """Observed complete training; no quality threshold."""
    ledger = ft.meter.schedule()["ledger"]
    outcomes = {r: check_learner(raw, r, plan, ledger) for r in ft.TRAIN}
    for key in ("INITIAL.json", "EXECUTION.json", "DEV_BASE.json", "DDEV_BASE.json"):
        exact(*(ex.read(raw / r / key) for r in ft.TRAIN), "Identical start " + key)
    for key in ("INITIAL.json", "EXECUTION.json"):
        exact(
            ex.read(raw / "arm_I" / key), ex.read(raw / "canary_I" / key), "Fresh scientific start"
        )
    data = {}
    for role in ft.TRAIN:
        end = outcomes[role]
        folder = raw / role
        receipt = checkpoint(raw, role)
        dev = {}
        for tag in ("BASE", "STEP32"):
            nll = ex.read(folder / f"DEV_{tag}.json")
            kl = ex.read(folder / f"DDEV_{tag}.json")
            need(
                len(nll["rows"]) == 40
                and len(kl["rows"]) == 256
                and nll["new_sequences"] == kl["new_sequences"] == 0,
                "Fixed NLL and KL coverage",
            )
            dev[tag] = dict(
                mean_nll_by_bucket=nll["mean_nll_by_bucket"],
                mean_kl_by_kind_position=kl["mean_kl_by_kind_position"],
            )
        data[role] = dict(
            checkpoint=receipt,
            counts=end["counts"],
            rows=end["backward_rows"],
            peak_cuda_reserved_bytes=end["peak_cuda_reserved_bytes"],
            dev=dev,
        )
    return dict(
        arms=data,
        scientific_updates=64,
        engineering_updates=6,
        interpretation="TRAINING_AND_FIXED_DEV_NOT_FREE_ANSWERS",
    )
