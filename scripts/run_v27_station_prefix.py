"""Original-only Station-02: fixed direct queries; number or destination flip, never both."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_train as train  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

pilot = train.pilot
CHECKOUT = FURNACE / "worktrees/latent-v27-station02-prefix01-20261221"
OP = FURNACE / "latent-v27-station02-prefix01-20261221-operator"
OUT = FURNACE / "latent-v27-station02-prefix01-20261221"
PLAN = ROOT / "provenance/engineering/v27_station02_prefix01_20261221/PREFIX_SPLIT.json"
PLAN_SHA = "7bca1eec68800dc597302437aa0772f3914621f6372cf66f9decc8fb270ba2d8"
PROMPTS = "f7810cb7991ee137d03d27699286f1a6a579cf827cddec004087bf51d5936dee"
PRIOR = "47763320112d0b2dfda863fe6414d5187bbc67bbd9cb12e30a4e9269a4cfdc34"
STATUS = "V27_STATION02_PREFIX01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
COUNT = 1024
groups = pilot.groups


def lineage():
    raw = PLAN.read_bytes()
    need(sha(raw) == PLAN_SHA, "frozen split inputs")
    p = json.loads(raw)
    parent = train.lineage()
    need(
        p["new_prompts"] == PROMPTS
        and PROMPTS not in (train.PROMPTS, train.fact.PROMPTS, pilot.PROMPTS)
        and p["parent"] == parent["order_manifest"]
        and p["planned_new"] == p["already_observed"] == COUNT == 2 * p["squares"]
        and p["unique"] == 2 * COUNT
        and p["new_observed"] == p["model_calls"] == p["updates"] == 0
        and p["by_route_site"]
        == {rt + "/" + site: 128 for rt in parent["planned"] for site in ("00", "01", "10", "11")},
        "only the direct-question off-diagonals",
    )
    return dict(
        parent,
        prompts=PROMPTS,
        prefix_design=PLAN_SHA,
        train_terminal=PRIOR,
        planned=dict(inline=512, workspace=512),
    )


def parent(folder, tok):
    path = folder / "rows.jsonl"
    need(path.is_file() and path.resolve() == path, "absolute ordinary prompt file")
    data = path.read_bytes()
    need(
        sha(data) == lineage()["prompts"] and tok.get_vocab_size() == pilot.VOCAB,
        "exact prefix-split prompts and vocabulary",
    )
    rows = list(map(json.loads, data.splitlines()))
    verify(rows)
    return rows


def verify(rows):
    need(Counter(r["route"] for r in rows) == lineage()["planned"], "paired route census")
    keys = []
    for r in rows:
        q, m = r["query_ids"], r["memory_ids"]
        sig = sha(pilot.form.canonical([r["route"], q, m]))
        need(
            set(r) == {"key", "route", "query_ids", "memory_ids"}
            and r["key"] == sig
            and type(q) is type(m) is list
            and q[:2] == [1, 3]
            and q[-1] == 4
            and bool(m) == (r["route"] == "workspace")
            and len(m) <= 128
            and len(q) + len(m) + pilot.POLICY["cap"] <= 256
            and all(type(x) is int and 0 <= x < pilot.VOCAB for x in q + m),
            "opaque prompt or route",
        )
        keys.append(sig)
    need(keys == sorted(set(keys)), "unique frozen order")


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
