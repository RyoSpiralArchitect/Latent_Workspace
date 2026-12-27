"""Descriptive timing profile for verified FT03 receipts; no model, dispatch or gate."""

import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27_x2_ft01_20261226" / "STOP_RECEIPTS.json.gz"
GIB = 2**30


def require(ok, label):
    if not ok:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_bytes())


def rows(record):
    return [(v["key"], v["role"]) for v in record["rows"]]


def parts(step, timing, checked):
    """Timer spans: row includes spill; step includes update and fingerprint, not save."""
    require(step["update"]["completed_steps"] == timing["step"], "window")
    require(rows(step) == rows(timing) and len(rows(step)) > 8, "timed row order")
    data = timing["rows"]
    require(
        all(v["role"] == "binding" for v in data[-8:])
        and all(v["role"] in ("ce", "distillation") for v in data[:-8]),
        "trailer",
    )
    for v in data:
        for k in ("hash_seconds", "row_seconds"):
            x = v[k]
            require(
                math.isfinite(x) and x >= 0 and (x > 0 or k == "hash_seconds" and not checked), k
            )
    s = timing["step_seconds"]
    require(math.isfinite(s) and s > 0, "step timer")
    row = math.fsum(v["row_seconds"] for v in data)
    trailer = math.fsum(v["row_seconds"] for v in data[-8:])
    interval = math.fsum(v["hash_seconds"] for v in data)
    return dict(
        n=len(data),
        rows_s=row,
        legacy_s=row - trailer,
        x_s=trailer,
        hash_interval_s=interval,
        update_s=s,
        timed_s=row + interval + s,
        excluding_hash_interval_s=row + s,
    )


def window(data, role, number, checked):
    root = "raw/" + role + "/"
    return parts(
        json.loads(data[root + f"step{number}.json"]),
        json.loads(data[root + f"TIMING_{number}.json"]),
        checked,
    )


def participant(data, role, indices, replay):
    checked = not role.startswith("arm_")
    info = replay["resources"][role]
    periods = [window(data, role, i, checked) for i in indices]
    timers = (
        "rows_s",
        "legacy_s",
        "x_s",
        "hash_interval_s",
        "update_s",
        "timed_s",
        "excluding_hash_interval_s",
    )
    totals = {k: math.fsum(x[k] for x in periods) for k in timers}
    return dict(
        updates=len(periods),
        row_count=sum(x["n"] for x in periods),
        timers=totals,
        measured_elapsed_s=info["elapsed_seconds"],
        outside_timers_s=info["elapsed_seconds"] - totals["timed_s"],
        return_s_inside_update=info["pinned_host"]["total_seconds"],
        snapshot_separate_journal_gib={k: v / GIB for k, v in info["snapshot_available"].items()},
        windows=periods,
    )


def compare(stage):
    """Run after verify_local, on the same portable receipts only."""
    with gzip.open(OLD) as f:
        old = json.load(f)
    with gzip.open(HERE / "CHECKS_RECEIPTS.json.gz") as f:
        checks = json.load(f)
    replay = read(HERE / "CHECKS_REPLAY.json")
    key = "raw/canary_I/step1.json"
    require(
        old[key] == checks[key]
        and hashlib.sha256(checks[key].encode()).hexdigest()
        == replay["inline_memory"]["identical_files"]["step1.json"],
        "matched reference",
    )
    before = window(old, "canary_I", 1, True)
    now = window(checks, "canary_I", 1, True)

    paired_keys = ("timed_s", "rows_s", "hash_interval_s", "update_s", "excluding_hash_interval_s")
    out = dict(
        boundary="Descriptive wall time only. Neither an admission gate nor a causal estimate.",
        reference=dict(
            FT01=before, FT03=now, FT03_minus_FT01_s={k: now[k] - before[k] for k in paired_keys}
        ),
        notes=[
            "Identical first inline step bytes. RAM, cache and load can differ.",
            "Row time includes spill and bookkeeping, excluding the hash interval.",
            "Only checks hash each gradient. In science this interval times the clock calls.",
            "Update includes state fingerprinting. Checkpoint IO is outside these timers.",
            "Return time is part of update. Snapshot samples are separate journal reads.",
        ],
        checks={},
    )
    for arm in "IW":
        for prefix, steps in (("canary_", (1, 2)), ("replay_", (2,))):
            role = prefix + arm
            out["checks"][role] = participant(checks, role, steps, replay)
    if stage == "training":
        with gzip.open(HERE / "TRAINING_RECEIPTS.json.gz") as f:
            data = json.load(f)
        summary = read(HERE / "TRAINING_REPLAY.json")
        out["training"] = {
            role: participant(data, role, range(1, 33), summary) for role in ("arm_I", "arm_W")
        }
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("checks", "training"))
    print(json.dumps(compare(parser.parse_args().stage), allow_nan=False, indent=2))
