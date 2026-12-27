"""Count bytes at the actual FT03 group boundaries. No weights or allocation."""

import gzip
import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import check_storage as storage  # noqa: E402

ROOT = HERE.parents[2]
need = storage.need


def read(path):
    return json.loads(path.read_bytes())


def live_headers():
    repo = storage.REPO
    index = read(repo / "model.safetensors.index.json")["weight_map"]
    headers, parts = {}, {}
    for name in sorted(set(index.values())):
        with (repo / name).open("rb") as f:
            (n,) = struct.unpack("<Q", f.read(8))
            need(0 < n < (1 << 24))
            raw = f.read(n)
        headers[name] = hashlib.sha256(raw).hexdigest()
        rows = json.loads(raw)
        rows.pop("__metadata__", None)
        need({k for k in index if index[k] == name} == set(rows))
        for key, row in rows.items():
            first, last = row["data_offsets"]
            need(row["dtype"] == "BF16" and last > first)
            parts[key] = last - first
    need(set(parts) == set(storage.names()))
    return dict(headers=headers, parameter_bytes=[parts[k] for k in storage.names()])


def rounded(n):
    return 1 << (n - 1).bit_length()


def bands(sizes, target):
    # Before each drain both the FP32 prefixes and the entire not-yet-returned
    # rounded BF16 suffix are live. Model no other buffers or caching.
    remaining = sum(map(rounded, sizes))
    prefix = logical = physical = start = 0
    groups = []
    for i, n in enumerate(sizes, 1):
        need(type(n) is int and n > 0 and n % 2 == 0)
        logical += n
        physical += rounded(n)
        prefix += 2 * n
        if logical < target and i < len(sizes):
            continue
        groups.append(
            dict(
                start_inclusive=start,
                end_exclusive=i,
                bf16_bytes=logical,
                released_rounded=physical,
                fp32_bytes=prefix,
                before_drain=prefix + remaining,
                after_drain=prefix + remaining - physical,
            )
        )
        remaining -= physical
        start = i
        logical = physical = 0
    need(remaining == 0 and start == len(sizes))
    return groups


def predict():
    layout = read(HERE / "HEADER_SIZES.json")
    plan = read(ROOT / "configs/v27/X2_FT_03.json")
    pin = plan["recovery"]
    archive = ROOT / pin["archive"]
    need(hashlib.sha256(archive.read_bytes()).hexdigest() == pin["archive_sha256"])
    with gzip.open(archive, "rt") as f:
        record = json.load(f)["raw/canary_I/step1.json"]
    need(hashlib.sha256(record.encode()).hexdigest() == pin["reference"]["step1.json"])
    update = json.loads(record)["update"]
    source = read(archive.parent / "HOST_BUDGET.json")["source"]
    sizes = layout["parameter_bytes"]
    need(layout["headers"] == source["header_sha256"])
    need([v["name"] for v in update["changes"]] == list(storage.names()))
    need(len(sizes) == len(update["changes"]) == source["count"])
    need(Counter(map(str, sizes)) == source["bytes_hist"])
    bank = sum(sizes)
    pool = sum(map(rounded, sizes))
    need(bank == source["logical_bytes"] == update["transfer"]["peak_cpu_accumulator_bytes"])
    need(pool == source["rounded_bytes"])
    target = pin["conversion_group_bytes"]
    groups = bands(sizes, target)
    peak = max(g["before_drain"] for g in groups)
    return dict(
        type="PROJECTION_NOT_TELEMETRY",
        source=pin["reference"]["step1.json"],
        group_target=target,
        group_count=len(groups),
        groups=groups,
        pre_consumption_banks=2 * pool,
        conversion_without_intermediate_drain=pool + 2 * bank,
        conversion_with_grouped_drain=peak,
        including_pre_consumption=max(2 * pool, peak),
    )


if __name__ == "__main__":
    need(sys.argv[1:] in ([], ["--headers"]))
    print(json.dumps(live_headers() if sys.argv[1:] else predict(), sort_keys=True, indent=2))
