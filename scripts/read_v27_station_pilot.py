"""Replay exactly one original Station-02 pilot at its execution commit. No model."""

import argparse
import base64
import json
import sys
import zlib
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_matched_swap as shared  # noqa: E402
import run_v27_binding_calibration as g  # noqa: E402
import score_v27_station as score  # noqa: E402
import v27_station_pilot as pilot  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402


def vector(first):
    """Recover the unmasked first step, including ties; no answer IDs required."""
    import numpy as np

    need(
        set(first) == {"native_dtype", "sha256", "vector", "argmax_id", "top_ties"}
        and first["native_dtype"] in ("torch.float32", "torch.bfloat16")
        and type(first["argmax_id"]) is type(first["top_ties"]) is int,
        "first decision schema",
    )
    reader = zlib.decompressobj()
    raw = reader.decompress(base64.b64decode(first["vector"], validate=True), 4 * pilot.VOCAB + 1)
    need(
        reader.eof
        and not reader.unused_data
        and len(raw) == 4 * pilot.VOCAB
        and sha(raw) == first["sha256"],
        "complete first vector",
    )
    v = np.frombuffer(raw, dtype="<f4")
    i = int(v.argmax())
    need(
        bool(np.isfinite(v).all())
        and i == first["argmax_id"]
        and int((v == v[i]).sum()) == first["top_ties"],
        "first decision replay",
    )
    return v


def answer(r):
    return {k: r[k] for k in ("key", "token_ids", "stop_reason")}


def validate(r, task, num, tok):
    first = r["first"]
    vector(first)
    ids = r["token_ids"]
    need(
        type(ids) is list
        and ids
        and all(type(i) is int and 0 <= i < pilot.VOCAB for i in ids)
        and type(r["index"]) is int
        and first["argmax_id"] == ids[0]
        and r
        == dict(
            index=num,
            key=task["key"],
            route=task["route"],
            first=first,
            **g.output_tokens(tok, r, pilot.POLICY["cap"]),
        ),
        "response, route, literal or native first token",
    )
    return [f"generation:{num}:{j}" for j in range(len(ids))]


def replay(tasks, observations, tok):
    need(len(observations) == len(tasks) == pilot.COUNT, "complete replies only")
    phases = []
    for n, (task, row) in enumerate(zip(tasks, observations, strict=True)):
        phases.extend(validate(row, task, n, tok))
    blob = b"".join(encoded(answer(r)) for r in observations)
    return phases, dict(
        replies_sha256=sha(blob),
        complete_by_route=dict(Counter(r["route"] for r in observations)),
        first_dtypes=dict(Counter(r["first"]["native_dtype"] for r in observations)),
        native_top_ties=dict(Counter(str(r["first"]["top_ties"]) for r in observations)),
    )


def verify(a):
    tok = pilot.form.tokenizer(a.tokenizer)
    need(not g.git("status", "--porcelain", "--untracked-files=all"), "clean source")
    report = shared.audit(
        a.receipts,
        a.prompts,
        tok,
        a.source,
        a.terminal,
        a.admit,
        protocol=pilot,
        replay=replay,
    )
    # Do not load the offline key or write any scores until the receipt chain passes.
    rows = [answer(r) for r in shared.rows(a.receipts / "PULSES.jsonl")]
    blob = b"".join(map(encoded, rows))
    need(sha(blob) == report["replies_sha256"], "replayed tokens")
    labels = score.read_labels(a.labels, True)
    result = score.report(labels, rows, tok, True)
    result.update(answers_sha256=sha(blob), key_sha256=sha(a.labels.read_bytes()), pilot=True)
    need(result["planned"] == result["observed"] == pilot.COUNT, "whole panel")
    files = {
        "REPLIES.jsonl": blob,
        "READBACK.json": encoded(report),
        "SCORES.json": (
            json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n"
        ).encode(),
    }
    if a.verify_only:
        need(all((a.out / k).read_bytes() == b for k, b in files.items()), "analysis drift")
    else:
        a.out.mkdir(mode=0o700, exist_ok=False)
        for name, data in files.items():
            with (a.out / name).open("xb") as f:
                f.write(data)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for key in ("receipts", "prompts", "labels", "admit", "tokenizer", "out"):
        ap.add_argument("--" + key, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    print(json.dumps(verify(ap.parse_args()), sort_keys=True))
