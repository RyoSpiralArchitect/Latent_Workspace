"""One bounded evaluation of the original, with no access to the offline key."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_station_pilot as pilot  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-station02-pilot01-20261219"
OP = FURNACE / "latent-v27-station02-pilot01-20261219-operator"
OUT = FURNACE / "latent-v27-station02-pilot01-20261219"


def verify_inputs(protocol):
    return protocol.attest(OP)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    ap.add_argument("--source-commit", required=True)
    args = ap.parse_args()
    execute(
        args.source_commit,
        args.mode,
        pilot,
        CHECKOUT,
        OP,
        OUT,
        pilot.capture,
        verify_inputs=verify_inputs,
    )
