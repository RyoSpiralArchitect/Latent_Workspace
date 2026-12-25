"""One sealed, no-training write intervention on the original Mistral."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_write_panel as panel  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402
from v27_write_pulse import capture  # noqa: E402

CHECKOUT = FURNACE / "latent-v27-writes01-20261218-source"
OP = FURNACE / "latent-v27-writes01-operator-20261218"
OUT = FURNACE / "latent-v27-writes01-20261218"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    ap.add_argument("--source-commit", required=True)
    a = ap.parse_args()
    execute(a.source_commit, a.mode, panel, CHECKOUT, OP, OUT, capture)
