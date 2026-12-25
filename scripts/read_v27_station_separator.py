"""Offline full audit of the assigned-separator experiment; never loads the model."""

import argparse
import json
import math
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_matched_swap as audit  # noqa: E402
import read_v27_station_pilot as pilot  # noqa: E402
import read_v27_station_relay as relay  # noqa: E402
import run_v27_station_separator as run  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens  # noqa: E402


def check(x, key, forced, index, tok):
    need(
        set(x)
        == {"index", "key", "route", "forced", "first", "token_ids", "text", "stop_reason", "tail"}
        and (x["index"], x["key"], x["route"], x["forced"])
        == (index, key, "workspace", list(forced))
        and x["tail"]
        and x["token_ids"] == list(forced) + [z["top"] for z in x["tail"]]
        and output_tokens(tok, x, 24)["text"] == x["text"],
        "conditional path",
    )
    for z in x["tail"]:
        relay.decision(z)
    vec = pilot.vector(x["first"]).astype(float)
    z = x["tail"][0]
    mx = float(vec.max())
    need(
        z["sha256"] == x["first"]["sha256"]
        and (z["top"], z["ties"], z["max"]) == (x["first"]["argmax_id"], x["first"]["top_ties"], mx)
        and abs(z["z"] - (mx + math.log(float(np.exp(vec - mx).sum())))) < 1e-10
        and all(z["logits"][s] == vec[i] for s, i in run.tail.probe.IDS.items()),
        "unrestricted next vector",
    )


def replay(raw, observations, tok):
    order = [(x["key"], k) for _, pair in run.groups(raw) for x, k in run.cells(pair)]
    need(len(set(order)) == len(order) == len(observations) == run.COUNT, "full support")
    phases = []
    for i, ((key, forced), x) in enumerate(zip(order, observations, strict=True)):
        check(x, key, forced, i, tok)
        phases.extend(f"generation:{i}:{j}" for j in range(2, len(x["token_ids"])))
    return phases, dict(
        stops=Counter(x["stop_reason"] for x in observations),
        first_dtypes=Counter(x["first"]["native_dtype"] for x in observations),
        next_tied=sum(x["first"]["top_ties"] > 1 for x in observations),
        conditional_pairs=len(order) // 2,
        updates=0,
        missing=0,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("folder", "parent", "tokenizer", "window", "report"):
        ap.add_argument("--" + k, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    need(not audit.g.git("status", "--porcelain", "--untracked-files=all"), "clean checkout")
    result = audit.audit(
        args.folder,
        args.parent,
        run.pilot.form.tokenizer(args.tokenizer),
        args.source,
        args.terminal,
        args.window,
        protocol=run,
        replay=replay,
    )
    blob = encoded(result)
    if not args.verify_only:
        with args.report.open("xb") as out:
            out.write(blob)
    need(args.report.read_bytes() == blob, "exact audit")
    print(json.dumps(result, sort_keys=True))
