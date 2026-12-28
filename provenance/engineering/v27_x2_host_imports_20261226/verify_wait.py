"""Recompute the descriptive difference without importing torch or contacting Furnace."""

import hashlib
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PAST = HERE.parent / "v27_x2_ft02_20261226"


def analyze(doc):
    if doc["schema"] != "ltws.v27.matched-wait-imports.v1":
        raise ValueError("Unknown sample schema")
    for name, sha in doc["inputs"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
            raise ValueError(f"Different file: {name}")
    rows = doc["ordered_samples"]
    if [r["mode"] for r in rows] != ["separate", "same", "same", "separate", "separate", "same"]:
        raise ValueError("All six observations in original order")
    if len({x["context_sha256"] for x in rows}) != 1:
        raise ValueError("Unlike metadata")
    if any(x["torch_loaded"] is not (x["mode"] == "same") for x in rows):
        raise ValueError("Unexpected torch residency")
    groups = {
        k: [r["wait_kib"]["Pss_Anon"] for r in rows if r["mode"] == k] for k in ("same", "separate")
    }
    before, after = [statistics.median(groups[k]) / 1024 for k in ("same", "separate")]
    stop = json.loads((PAST / "STOP_VERIFICATION.json").read_bytes())
    shortfall = (stop["host_required_bytes"] - stop["role_admission"]["available_bytes"]) / 2**20
    if stop["shortfall_bytes"] != shortfall * 2**20 or stop["status"] != "INCOMPLETE_NO_RETRY":
        raise ValueError("Unbound historical comparison")
    return dict(
        same_mib=before,
        separate_mib=after,
        median_difference_mib=before - after,
        ft02_deficit_mib=shortfall,
        difference_minus_deficit_mib=before - after - shortfall,
        conservative_sample_difference_mib=(min(groups["same"]) - max(groups["separate"])) / 1024,
        metric="Pss_Anon of one fresh parent after validation, not system MemAvailable",
        seven_b_admission="UNTESTED",
        extra_dispatches=0,
    )


if __name__ == "__main__":
    print(json.dumps(analyze(json.loads((HERE / "WAIT_SAMPLES.json").read_bytes())), indent=2))
