"""Estimate—not measure—the two pinned banks on the failed inline step.

With no arguments this replays only public receipts. --original verifies the
local model headers on Furnace without reading tensor data or importing torch.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
GIB = 2**30


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def identity(root):
    index = (root / "model.safetensors.index.json").read_bytes()
    inventory = json.loads(index)["weight_map"]
    nbytes = []
    pins = {}
    for name in sorted(set(inventory.values())):
        file = root / name
        need(
            file.resolve(strict=True) == file
            and file.parent == root
            and file.suffix == ".safetensors",
            "Local model shard",
        )
        with file.open("rb") as h:
            size = int.from_bytes(h.read(8), "little")
            need(0 < size < 2**20, "Expected header size")
            header = h.read(size)
        need(len(header) == size, "Complete header")
        pins[name] = digest(header)
        doc = json.loads(header)
        doc.pop("__metadata__", None)
        need(set(doc) == {k for k, v in inventory.items() if v == name}, "Known tensor keys")
        for row in doc.values():
            start, end = row["data_offsets"]
            need(
                end - start == 2 * math.prod(row["shape"]) and row["dtype"] == "BF16", "BF16 length"
            )
            nbytes.append(end - start)
    return dict(
        index_sha256=digest(index),
        header_sha256=pins,
        count=len(nbytes),
        bytes_hist={str(n): qty for n, qty in sorted(Counter(nbytes).items())},
        logical_bytes=sum(nbytes),
        rounded_bytes=sum(1 << (n - 1).bit_length() for n in nbytes),
    )


def estimate(doc):
    stop = json.loads((HERE / "STOP_VERIFICATION.json").read_bytes())
    blob = (HERE / "STOP_RECEIPTS.json.gz").read_bytes()
    need(
        stop["status"] == "INCOMPLETE_NO_RETRY" and digest(blob) == stop["archive_sha256"],
        "Negative receipt",
    )
    receipts = json.loads(gzip.decompress(blob))
    x = json.loads(receipts["raw/canary_I/step1.json"])["update"]["transfer"]
    src = doc["source"]
    sizes = [int(k) for k, v in src["bytes_hist"].items() for _ in range(v)]
    need(
        len(sizes) == src["count"] == x["consumed_parameter_count"] == 291
        and sum(sizes)
        == src["logical_bytes"]
        == x["peak_cpu_accumulator_bytes"]
        == x["peak_cpu_staging_bytes"]
        and 2 * sum(sizes) == x["live_cpu_buffer_bytes"]
        and sum(1 << (n - 1).bit_length() for n in sizes) == src["rounded_bytes"],
        "Tensor sizes vs live receipt",
    )
    last = stop["last_host_guards"][-1]["available_bytes"]
    target = stop["forecast_host_required_bytes"]
    rounded = src["rounded_bytes"]
    return dict(
        before_take_logical=x["live_cpu_buffer_bytes"],
        reserved_if_default_rounding=2 * rounded,
        rounding_extra=2 * rounded - x["live_cpu_buffer_bytes"],
        master_gradients_fp32=2 * sum(sizes),
        last_complete_available=last,
        required_before_save=target,
        shortfall_at_last_sample=target - last,
        one_bank_credit_minus_shortfall=last + rounded - target,
        two_bank_credit_minus_shortfall=last + 2 * rounded - target,
        estimated_gib_if_both_returned=(last + 2 * rounded) / GIB,
        observed_pss_shmem_minus_estimate=doc["operator_pss_shmem_kib"] * 1024 - 2 * rounded,
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--original", type=Path, help="Directory; header verification only")
    args = p.parse_args()
    doc = json.loads((HERE / "HOST_BUDGET.json").read_bytes())
    if args.original is not None:
        need(identity(args.original.resolve()) == doc["source"], "Actual headers")
    result = estimate(doc)
    need(result == doc["arithmetic"], "Recomputed forecast scenarios")
    print(
        json.dumps(
            dict(
                verified="receipt arithmetic only",
                headers=args.original is not None,
                admission=False,
                **result,
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
