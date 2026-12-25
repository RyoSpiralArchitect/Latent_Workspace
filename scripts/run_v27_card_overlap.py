"""Original body only: paired generation on fresh controls, one exclusive directory per arm."""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import read_v27_card_overlap as read  # noqa: E402
import run_v27_card_name_content as inline  # noqa: E402
import run_v27_card_workspace as workspace  # noqa: E402
import v27_card_overlap as p  # noqa: E402
from run_v27_binding_calibration import need  # noqa: E402

CHECKOUT = inline.FURNACE / "latent-v27-card-overlap01-20261217-source"
OUTPUT = inline.FURNACE / "latent-v27-card-overlap01-20261217"
OP = inline.FURNACE / "latent-v27-card-overlap-operator01-20261217"
WINDOW = ROOT / "provenance/engineering/v27_card_name_content_workspace01_20261204/window.py"


def admit(route):
    need(route in read.ROUTES, "route")
    path = OP / f"{route}.window.json"
    need(path.resolve(strict=True) == path, "physical window")
    subprocess.run([sys.executable, "-I", "-B", str(WINDOW), "admit", str(path)], check=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("tokenizer-only", "inline", "workspace"))
    ap.add_argument("--source-commit", required=True)
    ap.add_argument("--inline-sha")
    args = ap.parse_args(argv)
    need(
        (args.mode == "workspace") == bool(args.inline_sha),
        "external inline terminal pin only for Workspace",
    )
    need(sys.flags.isolated and sys.dont_write_bytecode, "isolated sealed launcher")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
    )
    inline.source(args.source_commit, CHECKOUT)
    common = dict(checkout=CHECKOUT, planned=p.PLANNED)
    if args.mode == "tokenizer-only":
        # The existing inline attestation also enumerates all HF Workspace queries and memories.
        inline.execute(
            args.source_commit, True, panel=p.role(False), terminal=p.TERMINALS[0], **common
        )
        return
    first = OUTPUT / "inline"
    second = OUTPUT / "workspace"
    need(OUTPUT.resolve() == OUTPUT and OP.resolve() == OP, "external exclusive roots")
    if args.mode == "inline":
        need(not OUTPUT.exists(), "prior attempt; do not retry")
        admit("inline")
        OUTPUT.mkdir(mode=0o700, exist_ok=False)
        first.mkdir(mode=0o700)
        inline.execute(
            args.source_commit,
            False,
            panel=p.role(False),
            terminal=p.TERMINALS[0],
            output=first / "furnace",
            **common,
        )
    else:
        need(not second.exists() and first.resolve() == first, "no substitution or retry")
        _, tok, _ = inline.tokenizer_check(p.role(False))
        read.audit(first / "furnace", tok, args.source_commit, args.inline_sha)
        role = p.role(True, first, args.inline_sha)
        admit("workspace")
        second.mkdir(mode=0o700)
        workspace.execute(
            args.source_commit,
            False,
            panel=role,
            terminal=p.TERMINALS[1],
            output=second / "furnace",
            **common,
        )


if __name__ == "__main__":
    main()
