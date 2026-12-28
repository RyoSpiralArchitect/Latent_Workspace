"""Recompute FT01 costs and validate the matched small-probe observations offline."""

from __future__ import annotations

import gzip
import hashlib
import json
import math
import statistics
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FT01 = HERE.parent / "v27_x2_ft01_20261226"
GIB = 1 << 30
MIB = 1 << 20
BASE = "d3fe0506d0eec110420b8a086c67284c00cc9cd8"
FIRST = "066beb69516b6e637cbb82be7c9cc316984d5c01"
CONTROL = "37374a82b6efe57be9626308c594c80ae01e8abe"
BOUND = "258491afd535f1b234d159caecb8d19c4fee7c66"
EARLY = "625e12a30a034870fbff26ef8bdcb3f6c1e46b7c"
DEVICE = "1c4dea4d386db75515be60d501d15c55cc3a102a"
INTEGRATED = "025af028e0bba379d1f163f90fdd5801f36a0dee"
FINAL_CHECKS = "a8c170e9f448c7e011fd4099179c1811a9daf724"


def require(ok, name):
    if not ok:
        raise ValueError(name)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def budget():
    archive = FT01 / "STOP_RECEIPTS.json.gz"
    plan = json.loads((ROOT / "configs/v27/X2_FT_02.json").read_text())
    require(sha(archive) == plan["recovery"]["archive_sha256"], "Historical receipts changed")
    with gzip.open(archive, "rt") as stream:
        ledger = json.load(stream)
    ts = json.loads(ledger["raw/canary_I/TIMING_1.json"])
    step = json.loads(ledger["raw/canary_I/step1.json"])
    require(len(step["rows"]) == len(ts["rows"]) == 69, "FT01 row count")
    transfer = step["update"]["transfer"]
    source = json.loads((FT01 / "HOST_BUDGET.json").read_text())["source"]
    sizes = [int(k) for k, v in source["bytes_hist"].items() for _ in range(v)]
    rounded = [1 << (n - 1).bit_length() for n in sizes]

    bank = sum(sizes)
    require(
        len(sizes) == source["count"] == transfer["consumed_parameter_count"] == 291, "Parameters"
    )
    require(
        bank
        == source["logical_bytes"]
        == transfer["peak_cpu_accumulator_bytes"]
        == transfer["peak_cpu_staging_bytes"],
        "FT01 transfer and header accounting",
    )
    require(sum(rounded) == source["rounded_bytes"], "Rounding")
    require(69 * bank == transfer["cumulative_current_gradient_bytes"], "Window bytes")
    require(all(7 * r <= 8 * s for r, s in zip(rounded, sizes, strict=True)), "Rounding ratio")
    # y = unconverted bytes AFTER this group, g = group (max one tensor over).
    # 2*(bank-y) + 8/7*(y+g) <= 2*bank + 8/7*(target+max_tensor)
    bound = 2 * bank + (8 * (GIB + max(sizes)) + 6) // 7
    t = plan["timing"]
    row_s = [r["row_seconds"] for r in ts["rows"]]
    legacy = statistics.fmean(row_s[:-8])
    binding = statistics.fmean(row_s[-8:])
    headroom = (
        t["limit_seconds"]
        - t["overhead_seconds"]
        - (t["legacy_rows"] * legacy + t["binding_rows"] * binding)
    )
    return dict(
        first_window_only_not_admission=dict(
            mean_legacy_s=legacy,
            mean_binding_s=binding,
            conditional_update_budget_s=headroom / t["updates"],
            required_warm_window_2="MISSING",
        ),
        header_ledger_sha256=sha(FT01 / "HOST_BUDGET.json"),
        raw_sha256=sha(archive),
        original_rows=len(ts["rows"]),
        row_seconds=sum(r["row_seconds"] for r in ts["rows"]),
        check_only_sha_seconds=sum(r["hash_seconds"] for r in ts["rows"]),
        step_seconds_including_fingerprint=ts["step_seconds"],
        bytes_not_copied_to_python_during_row_checks=bank * 69,
        largest_bf16_bytes=max(sizes),
        logical_bf16_bytes=bank,
        fp32_bytes=2 * bank,
        if_rounded_to_powers_of_two=dict(
            two_pinned_banks=2 * sum(rounded),
            classic_conversion=sum(rounded) + 2 * bank,
            grouped_conversion_bound=bound,
            grouped_including_pre_take_bound=max(bound, 2 * sum(rounded)),
        ),
    )


def read(name):
    return json.loads((HERE / f"{name}.json").read_text())


def matched(rec, fast, rows):
    samples = rec["samples"]
    summary = rec["median"]
    for mode, columns in summary.items():
        selected = [x for x in samples[rec["warmups"] :] if x["mode"] == mode]
        require(len(selected) == rows, "Balanced samples")
        for column, value in columns.items():
            numbers = [x[column] for x in selected]
            require(
                all(math.isfinite(x) and x >= 0 for x in numbers)
                and statistics.median(numbers) == value,
                "Probe median",
            )
    return summary[fast]


def cpu(name, source):
    rec = json.loads((HERE / f"CPU_{name}.json").read_text())
    require(
        rec["threads"] == 2 and rec["native_mib"] == [32, 28, 8, 2, 28, 8, 2, 28, 32],
        "Matched tensors",
    )
    require(rec.get("source", source) == source, "CPU revision")
    files = {
        "scripts/run_native_7b_canary.py",
        "src/latent_workspace/native_audit.py",
        "src/latent_workspace/optimizer_state.py",
        str((HERE / "measure_cpu.py").relative_to(ROOT)),
    }
    require(set(rec["inputs"]) == files, "CPU sources")
    for path, digest in rec["inputs"].items():
        body = subprocess.check_output(["git", "show", source + ":" + path], cwd=ROOT)
        require(hashlib.sha256(body).hexdigest() == digest, "CPU comparison source changed")
    out = {}
    for k in ("spill", "per_master", "fingerprint", "finite"):
        row = rec["results"][k]
        med = {}
        for method in ("reference", "candidate"):
            values = row["seconds"][method]
            require(
                len(values) == 6 and all(math.isfinite(x) and x > 0 for x in values), "CPU sample"
            )
            med[method] = statistics.median(values)
        require(med == row["median_seconds"], "CPU medians")
        require(row["ratio"] == med["reference"] / med["candidate"], "CPU ratio")
        require(len(row["exact"]) == 64, "CPU equality marker")
        out[k] = dict(speedup=row["ratio"], **med)
    return out


def owner(name, count, source):
    rec = read(name)
    require(
        rec["reference"] == BASE and rec["source"] == source and rec["warmups"] == 2,
        "Paired source",
    )
    samples = rec["samples"]
    require(len(samples) == 2 * count + 2, "Pair count")
    for i, row in enumerate(samples):
        require(
            row["parameters"] == 19_143_168 and row["proof"] == samples[0]["proof"],
            "Owner state, RNG, update, payload or rows differ",
        )
        require(
            row["mode"] == ("reference", "candidate", "candidate", "reference")[i % 4], "Pair order"
        )
        for phase in ("checks", "training_shape"):
            result = row["proof"][phase]
            require(
                set(result) == {"rows", "step", "payload", "state"}
                and all(len(x) == 64 for x in result.values()),
                "Owner digests",
            )
            times = row["seconds"][phase]
            require(
                all(math.isfinite(t) and t > 0 for t in times.values())
                and math.isclose(
                    sum(times[k] for k in ("rows", "update", "fingerprint")),
                    times["total"],
                    abs_tol=1e-8,
                ),
                "Owner timing",
            )
        if rec["device"] == "cuda":
            require(0 < row["peak_reserved"] <= 4 * GIB, "Owner device cap")
            require(
                all(n == 2 if row["mode"] == "reference" else n > 2 for n in row["drains"]),
                "Owner releases",
            )
        else:
            require(row["peak_reserved"] is None and row["drains"] == [0, 0], "CPU isolation")

    for mode in ("reference", "candidate"):
        matched_rows = [s for s in samples[2:] if s["mode"] == mode]
        require(len(matched_rows) == count, "Owner sample count")
        for phase in ("checks", "training_shape"):
            for k, v in rec["median"][mode][phase].items():
                require(
                    statistics.median(s["seconds"][phase][k] for s in matched_rows) == v,
                    "Owner paired median",
                )
    return rec["median"]


def transfer(rec, conditions):
    require(
        rec["peak_gpu_reserved"] <= rec["cap_bytes"] == 4 * GIB
        and rec["sentinel_unchanged"]
        and rec["warmups"] == conditions,
        "Transport isolation",
    )
    bank = sum(rec["native_mib"]) * MIB
    samples = rec["samples"]
    require(len(samples) == (21 if conditions == 3 else 10), "Balanced transport")
    for row in samples:
        t = row["transfer"]
        require(
            row["grad_sha256"] == samples[0]["grad_sha256"]
            and t == samples[0]["transfer"]
            and t["peak_cpu_accumulator_bytes"] == t["peak_cpu_staging_bytes"] == bank
            and t["cumulative_current_gradient_bytes"] == 3 * bank,
            "Transport identity",
        )
        events = row["events"]
        require(
            events[0]["phase"] == "after_take" and events[-1]["phase"] == "after_conversion",
            "Ownership phases",
        )
        parts = []
        band = []
        returned = []
        for i, e in enumerate(events):
            b, a = e["before"], e["after"]
            reserve = e["expansion_bytes"]
            ceiling = e["host_floor_bytes"]
            require(
                ceiling == 24 * GIB
                and b["available"] >= ceiling
                and a["available"] >= ceiling + reserve
                and b["gpu_live"] == a["gpu_live"],
                "Resource floor",
            )

            live = b["pinned"]["allocated_bytes.current"]
            freed = live - a["pinned"]["allocated_bytes.current"]
            returned.append(freed)
            band.append(live - row["unrelated_pinned"] + 2 * bank - reserve)
            if not i:
                require(
                    reserve == 2 * bank and a["pinned"]["active_bytes.current"] >= bank,
                    "Full reservation",
                )
            elif row["mode"] == "classic":
                require(i == 1 and reserve == 0, "Classic conversion")
            else:
                group = e["bf16_bytes"]
                parts.extend(group)
                require(
                    e["group_index"] == i - 1
                    and e["target_bytes"] == rec["target_bytes"]
                    and sum(group[:-1]) < rec["target_bytes"]
                    and (not reserve or sum(group) >= rec["target_bytes"])
                    and freed >= sum(group)
                    and reserve == 2 * (bank - sum(parts)),
                    "Group boundaries",
                )
        if parts:
            require(parts == [n * MIB for n in rec["native_mib"]], "Tensor coverage")
        require(
            max(band) == row["pinned_allocated_plus_logical_fp32"]
            and returned[0] >= bank
            and sum(returned[1:]) >= bank
            and events[-1]["after"]["pinned"]["allocated_bytes.current"] == row["unrelated_pinned"],
            "Host band or released bank",
        )
    matched(rec, "grouped", 6 if conditions == 3 else 4)
    return samples[0]["grad_sha256"]


def smoke(rec, n):
    for dev in ("cpu", "cuda"):
        output = rec["smoke"][dev]
        stats = json.loads(output.splitlines()[-1])
        require(
            f"{n} passed in" in output
            and stats["exit_code"] == 0
            and stats["device"] == dev
            and stats["cuda_initialized"] is (dev == "cuda"),
            "Smoke count or device",
        )
        if dev == "cuda":
            require(
                0 < stats["peak_reserved_bytes"] <= 4 * GIB
                and stats["admission"]["before_free_mib"] >= 31744,
                "Smoke GPU guard",
            )


def verify():
    checks = read("CHECKS")
    smoke(checks, 74)
    plan = json.loads((ROOT / "configs/v27/X2_FT_02.json").read_text())
    additions = [
        "tests/test_v27_host_imports.py",
        "tests/test_native_audit.py",
        "tests/test_v27_x2_efficiency.py",
    ]
    require(
        checks["source"] == FINAL_CHECKS
        and checks["engine"] == INTEGRATED
        and checks["mac"]["files"] == plan["qualification_test_files"] + additions
        and checks["mac"]["exit_code"] == 0
        and checks["mac"]["result"].startswith("1466 passed in "),
        "Final synthetic checks",
    )
    require(
        not subprocess.check_output(
            ["git", "diff", "--name-only", INTEGRATED, FINAL_CHECKS, "--", "src", "scripts"],
            cwd=ROOT,
        ),
        "Final checks must use the measured engine",
    )
    first = read("SMOKE_01_STOP")
    require(
        first["source"] == FIRST
        and first["cuda_status"] == "PRE_TEST_ADMISSION_STOP"
        and "Idle CUDA only" in first["cuda"],
        "Preserve first stop",
    )
    for item, rev, n in (
        ("CUDA_FURNACE", CONTROL, 64),
        ("TRANSFER", BOUND, 70),
        ("GRADIENTS", DEVICE, 72),
        ("OWNER_FINAL_CUDA", INTEGRATED, 72),
    ):
        record = read(item)
        require(record["source"] == rev, "Probe source")
        smoke(record, n)
    left = read("CUDA_FURNACE")["first_controlled_pair"]
    right = read("TRANSFER")
    require(transfer(left, 2) == transfer(right, 3), "Gradients across both experiments")
    device = read("GRADIENTS")
    require(
        device["bad_controls"] == 9
        and device["count"] == 291
        and len(device["samples"]) == 21
        and device["warmups"] == 3,
        "CUDA fixture",
    )
    matched(device, "bounded", 6)
    require(max(x["peak_reserved"] for x in device["samples"]) <= 4 * GIB, "CUDA limit")

    cpu_readers = {
        name: cpu(name, source)
        for name, source in (
            ("MAC", FIRST),
            ("FURNACE", CONTROL),
            ("MAC_BOUNDED", BOUND),
            ("FURNACE_BOUNDED", BOUND),
        )
    }
    owners = {
        key: owner(key, n, rev)
        for key, n, rev in [
            ("OWNER_MAC", 1, EARLY),
            ("OWNER_CPU", 1, EARLY),
            ("OWNER_CUDA", 6, EARLY),
            ("OWNER_FINAL_CPU", 1, INTEGRATED),
            ("OWNER_FINAL_CUDA", 6, INTEGRATED),
        ]
    }
    for suffix in ("CPU", "CUDA"):
        require(
            read("OWNER_" + suffix)["samples"][0]["proof"]
            == read("OWNER_FINAL_" + suffix)["samples"][0]["proof"],
            "Within-host replay",
        )
    return dict(
        scope="Synthetic engineering observations only. No 7B admission or quality claim.",
        ft01=budget(),
        cpu=cpu_readers,
        grouped_only=left["median"],
        transfer=right["median"],
        gradients=device["median"],
        owner=owners,
    )


if __name__ == "__main__":
    summary = verify()
    require(summary == read("SUMMARY"), "Stored and recomputed summaries differ")
    print(json.dumps(summary, indent=2, sort_keys=True))
