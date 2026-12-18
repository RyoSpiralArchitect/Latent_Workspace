"""One sealed, no-update, last-prompt-position experiment on the existing base."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_x2_path_panel as protocol  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402
from v27_x2_path_pulse import capture  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-x2-path01-20261219"
OP = FURNACE / "latent-v27-x2-path01-operator-20261219"
OUT = FURNACE / "latent-v27-x2-path01-20261219"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    ap.add_argument("--source-commit", required=True)
    args = ap.parse_args()
    execute(args.source_commit, args.mode, protocol, CHECKOUT, OP, OUT, capture)
