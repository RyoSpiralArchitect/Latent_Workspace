"""Station-02 original snapshot, inference only. Train here means a named rail service."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_fact as fact  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

pilot = fact.pilot
CHECKOUT = FURNACE / "worktrees/latent-v27-station02-train01-20261221"
OP = FURNACE / "latent-v27-station02-train01-20261221-operator"
OUT = FURNACE / "latent-v27-station02-train01-20261221"
PLAN = ROOT / "provenance/engineering/v27_station02_train01_20261221/TRAIN_DELTA.json"
PLAN_SHA = "b6de0bee5e31388b6cadac784096368353b9c70e5153d24c5c8fd77d0e5bbf38"
PROMPTS = "13c686e6698bdff627635dd65b6afd1f600afae808ccd3391d30a75b4dc6aa4d"
PRIOR = "fa63a0a416434e09cbbe3021ba495668a98e1dbc63f02c2367063ca6326b17fe"
STATUS = "V27_STATION02_TRAIN01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
COUNT = 1280
groups = pilot.groups


def lineage():
    raw = PLAN.read_bytes()
    need(sha(raw) == PLAN_SHA, "train-line complement plan")
    p = json.loads(raw)
    prior = fact.lineage()
    need(
        p["prompts"] == PROMPTS
        and PROMPTS not in (fact.PROMPTS, pilot.PROMPTS)
        and p["pending"] == p["old"] == COUNT == fact.COUNT + pilot.COUNT
        and p["total"] == 2 * COUNT
        and p["fact_terminal"] == PRIOR
        and p["pilot_terminal"] == prior["pilot_terminal"]
        and p["planned"]
        == {rt: dict(link=128, direct=256, composed=256) for rt in prior["planned"]},
        "both frozen train-line complements and two prior receipts",
    )
    return dict(
        prior,
        prompts=PROMPTS,
        train_design=PLAN_SHA,
        fact_terminal=PRIOR,
        order_manifest=p["layout_manifest"],
        planned={rt: sum(x.values()) for rt, x in p["planned"].items()},
    )


def parent(folder, tok):
    path = folder / "rows.jsonl"
    need(path.is_file() and path.resolve() == path, "absolute ordinary prompt file")
    data = path.read_bytes()
    need(
        sha(data) == lineage()["prompts"] and tok.get_vocab_size() == pilot.VOCAB,
        "exact train-order prompts and vocabulary",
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
