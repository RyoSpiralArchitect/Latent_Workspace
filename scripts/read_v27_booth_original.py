"""Verify the closed Booth acquisition before joining any labels. No forward calls."""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_pilot as pilot  # noqa: E402
import run_v27_booth_original as run  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402


def validate(task, row, n, tok):
    """First vector is replayable. Later vectors are attested at source, not reconstructed."""
    core = {k: x for k, x in row.items() if k != "path"}
    phases = pilot.validate(core, task, n, tok)
    first = pilot.vector(row["first"])
    suffix = row["token_ids"]
    need(
        row["first"]["native_dtype"] == "torch.bfloat16"
        and type(row.get("path")) is list
        and len(row["path"]) == len(phases),
        "native precision or path length",
    )
    for j, step in enumerate(row["path"]):
        q = task["query_ids"] + suffix[:j]
        prefix = sha(run.pilot.form.canonical([task["route"], q, task["memory_ids"]]))
        need(
            set(step) == {"prefix", "vector_sha256", "chosen", "ties", "peak", "eos"}
            and step["prefix"] == prefix
            and type(step["chosen"]) is int
            and step["chosen"] == suffix[j]
            and type(step["ties"]) is int
            and 1 <= step["ties"] <= 32768
            and re.fullmatch("[0-9a-f]{64}", step["vector_sha256"])
            and all(type(step[k]) is float and math.isfinite(step[k]) for k in ("peak", "eos"))
            and step["peak"] >= step["eos"]
            and (step["chosen"] != 2 or step["eos"] == step["peak"])
            and (
                step["chosen"] == 2
                or step["peak"] > step["eos"]
                or (step["ties"] > 1 and step["chosen"] < 2)
            ),
            "native trajectory",
        )
    s = row["path"][0]
    need(
        s["vector_sha256"] == row["first"]["sha256"]
        and s["ties"] == row["first"]["top_ties"]
        and s["peak"] == float(first.max())
        and s["eos"] == float(first[2]),
        "first path witness",
    )
    return phases


def replay(tasks, observations, tok):
    need(len(tasks) == len(observations) == run.COUNT, "complete cohort only")
    phases = []
    for n, (task, row) in enumerate(zip(tasks, observations, strict=True)):
        phases.extend(validate(task, row, n, tok))
    replies = b"".join(encoded(pilot.answer(r)) for r in observations)
    return phases, dict(
        replies_sha256=sha(replies),
        complete_by_route=dict(Counter(r["route"] for r in observations)),
        first_dtypes=dict(Counter(r["first"]["native_dtype"] for r in observations)),
        native_top_ties=dict(Counter(str(r["first"]["top_ties"]) for r in observations)),
        stops=dict(Counter(r["stop_reason"] for r in observations)),
        steps_with_ties=sum(s["ties"] > 1 for r in observations for s in r["path"]),
        invalid=0,
        missing=0,
        updates=0,
        forced=0,
    )


def verify(a):
    need(not pilot.g.git("status", "--porcelain", "--untracked-files=all"), "clean source")
    report = pilot.shared.audit(
        a.receipts,
        a.prompts,
        run.pilot.form.tokenizer(a.tokenizer),
        a.source,
        a.terminal,
        a.admit,
        protocol=run,
        replay=replay,
    )
    need(report["complete_by_route"] == run.lineage()["planned"], "two whole routes")
    with (a.receipts / "PULSES.jsonl").open("rb") as f:
        blob = b"".join(encoded(pilot.answer(json.loads(line))) for line in f)
    need(sha(blob) == report["replies_sha256"], "closed suffixes")
    files = {"READBACK.json": encoded(report), "REPLIES.jsonl": blob}
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
        for name, data in files.items():
            with (a.out / name).open("xb") as f:
                f.write(data)
    need(all((a.out / k).read_bytes() == data for k, data in files.items()), "readback drift")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("receipts", "prompts", "admit", "tokenizer", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    print(json.dumps(verify(ap.parse_args()), sort_keys=True))
