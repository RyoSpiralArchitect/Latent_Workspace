"""Original-only Station-02: one extra LF in two matched positions, direct questions only."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_prefix as previous  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

pilot = previous.pilot
CHECKOUT = FURNACE / "worktrees/latent-v27-station02-boundary01-20261221"
OP = FURNACE / "latent-v27-station02-boundary01-20261221-operator"
OUT = FURNACE / "latent-v27-station02-boundary01-20261221"
PLAN = ROOT / "provenance/engineering/v27_station02_boundary01_20261221/BOUNDARY_SPLIT.json"
PLAN_SHA = "8856fcbf98e8d955dd02f725b7a34e0909502b8c31f1aab4214997a285b4c4fb"
PROMPTS = "cb98b2e1558084269320de67bf128e13ff3022a858a0c3b5eb36848ef3e1f9b8"
PRIOR = "f38003e43a8e2065355d110025c7b14732c4d77f7affd89d2d6a754f00b2c318"
STATUS = "V27_STATION02_BOUNDARY01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
COUNT = 4096
groups = pilot.groups


def lineage():
    raw = PLAN.read_bytes()
    need(sha(raw) == PLAN_SHA, "unchanged two-gap design")
    plan = json.loads(raw)
    base = previous.lineage()
    bits = ("00", "01", "10", "11")
    need(
        plan["prompts"] == PROMPTS
        and plan["parent"] == base["prefix_design"]
        and plan["lf"] == 781
        and plan["new_keys"] == COUNT == 2 * plan["pairs"]
        and plan["model_calls"] == plan["observed"] == plan["anchor_reissued"] == 0
        and plan["by_route_site_nd_gap"]
        == {
            "/".join((rt, site, nd, gap)): 64
            for rt in base["planned"]
            for site in bits
            for nd in bits
            for gap in ("between_trains", "before_facts")
        },
        "complete balanced design, no old prompts",
    )
    return dict(
        base,
        prompts=PROMPTS,
        boundary_design=PLAN_SHA,
        prefix_terminal=PRIOR,
        planned=dict(inline=2048, workspace=2048),
    )


def parent(folder, tok):
    path = folder / "rows.jsonl"
    need(path.is_file() and path.resolve() == path, "absolute ordinary prompt file")
    data = path.read_bytes()
    need(
        sha(data) == lineage()["prompts"] and tok.get_vocab_size() == pilot.VOCAB,
        "exact matched-gap prompts and vocabulary",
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
            and (len(q), len(m)) == ((29, 41) if m else (72, 0))
            and (m or q).count(781) == (4 if m else 8)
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
