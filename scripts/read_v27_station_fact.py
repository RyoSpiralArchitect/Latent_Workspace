"""Native evidence only. No model, labels or cross-session score handling."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_pilot as replay  # noqa: E402
import run_v27_station_fact as fact  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402


def verify(a):
    g = replay.g
    tok = fact.pilot.form.tokenizer(a.tokenizer)
    need(not g.git("status", "--porcelain", "--untracked-files=all"), "clean source")
    report = replay.shared.audit(
        a.receipts,
        a.prompts,
        tok,
        a.source,
        a.terminal,
        a.admit,
        protocol=fact,
        replay=replay.replay,
    )
    need(
        report["first_dtypes"] == {"torch.bfloat16": 640}
        and report["complete_by_route"] == fact.lineage()["planned"],
        "same native precision and census",
    )
    observed = replay.shared.rows(a.receipts / "PULSES.jsonl")
    blob = b"".join(encoded(replay.answer(r)) for r in observed)
    need(sha(blob) == report["replies_sha256"], "exact tokens")
    files = {"REPLIES.jsonl": blob, "READBACK.json": encoded(report)}
    if a.verify_only:
        need(all((a.out / k).read_bytes() == v for k, v in files.items()), "offline replay drift")
    else:
        a.out.mkdir(mode=0o700, exist_ok=False)
        for k, v in files.items():
            with (a.out / k).open("xb") as f:
                f.write(v)
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for name in ("receipts", "prompts", "admit", "tokenizer", "out"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    print(json.dumps(verify(ap.parse_args()), sort_keys=True))
