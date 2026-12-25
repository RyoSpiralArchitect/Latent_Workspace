"""One fixed original-inline role: only 85 never-entered inputs; no retry or override."""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v27_single_inline as core  # noqa: E402
import v27_card_slot_continuation as panel  # noqa: E402

CHECKOUT = core.FURNACE / "worktrees/latent-v27-card-slot-order-cont01-20261204"
OUTPUT = core.FURNACE / "latent-v27-card-slot-order-cont01-20261204"

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-commit", required=True)
    p.add_argument("mode", choices=["tokenizer-only", "acquire-once"])
    a = p.parse_args()
    core.execute(
        a.source_commit,
        a.mode == "tokenizer-only",
        panel=panel,
        checkout=CHECKOUT,
        output=OUTPUT,
        planned=panel.PLANNED,
        terminal=panel.FINISHED,
    )
