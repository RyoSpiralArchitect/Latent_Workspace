#!/usr/bin/env python3
"""Export SQuAD v1.1 validation (rajpurkar/squad, plain_text) as the V26 JSONL.

One row per question, keys sorted: id, title, context, question, and answers as
the config's ``answers.text`` list in order. Run with ``datasets`` on a machine
that may download; the output's SHA-256 is pinned in configs/v26/DEPTH_SWEEP_01.json.
"""

import argparse
import hashlib
import json
from pathlib import Path

REVISION = "7b6d24c440a36b6815f21b70d25016731768db1f"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    from datasets import load_dataset

    rows = load_dataset("rajpurkar/squad", split="validation", revision=REVISION)
    with args.output.open("x") as stream:
        for r in rows:
            record = dict(
                id=r["id"],
                title=r["title"],
                context=r["context"],
                question=r["question"],
                answers=list(r["answers"]["text"]),
            )
            stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    print(len(rows), hashlib.sha256(args.output.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()
