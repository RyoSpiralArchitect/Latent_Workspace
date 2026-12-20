"""Station-02, original snapshot only: exactly the frozen 640 fact reversals."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_station_pilot as pilot  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-station02-fact01-20261220"
OP = FURNACE / "latent-v27-station02-fact01-20261220-operator"
OUT = FURNACE / "latent-v27-station02-fact01-20261220"
PLAN = ROOT / "provenance/engineering/v27_station02_fact01_20261220/FACT_DELTA.json"
PLAN_SHA = "56a55b19e569678a5d82955ba59f4ef06462394da4fc512917811ea1a4d7ff93"
PROMPTS = "fba5532f48c0d99e850554c214768e953de6672cbbee7c6ed0623293cd412d09"
PRIOR = "18b00e93f4470bd56dea0f231da07e95ddbf46505ff60269c397bd97dd0b7d87"
STATUS = "V27_STATION02_FACT01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
COUNT = 640
groups = pilot.groups


def lineage():
    raw = PLAN.read_bytes()
    need(sha(raw) == PLAN_SHA, "fact-only plan")
    p = json.loads(raw)
    need(
        p["fresh_prompts"] == PROMPTS != pilot.PROMPTS
        and p["pending"] == p["pilot"] == COUNT == pilot.COUNT
        and p["source_terminal"] == PRIOR,
        "facts, prior and budget",
    )
    return dict(pilot.lineage(), prompts=PROMPTS, fact_design=PLAN_SHA, pilot_terminal=PRIOR)


def parent(folder, tok):
    path = folder / "rows.jsonl"
    need(path.is_file() and path.resolve() == path, "absolute ordinary fact file")
    data = path.read_bytes()
    need(
        sha(data) == lineage()["prompts"] and tok.get_vocab_size() == pilot.VOCAB,
        "exact fact-only prompts and vocabulary",
    )
    rows = list(map(json.loads, data.splitlines()))
    pilot.verify(rows)
    return rows


def verify_inputs(protocol):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    g = pilot.g
    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    need(snap.name == g.REV, "original snapshot")
    tok = pilot.form.tokenizer(snap / "tokenizer.json")
    rows = protocol.parent(OP, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    pilot.hf_check(rows, tok, hf)
    return snap, tok, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    ap.add_argument("--source-commit", required=True)
    args = ap.parse_args()
    execute(
        args.source_commit,
        args.mode,
        sys.modules[__name__],
        CHECKOUT,
        OP,
        OUT,
        pilot.capture,
        verify_inputs=verify_inputs,
    )
