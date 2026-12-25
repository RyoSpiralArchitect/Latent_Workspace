"""Single sealed Workspace-only transport probe. No training or cache reuse."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_boundary as base  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402
from v27_station_relay_probe import DEPTHS, capture, operations  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-station02-relay01-20261221"
OP = FURNACE / "latent-v27-station02-relay01-20261221-operator"
OUT = FURNACE / "latent-v27-station02-relay01-20261221"
PLAN = ROOT / "provenance/engineering/v27_station02_relay01_20261221/PLAN.md"
DESIGN = "68a259d7b10aa4777c4e06d7779f3fdc9de97a088f7e07c17f93461e1f260376"
TERMINAL = "4b1f9f3c06ceb080442090483a7c3a40c2ebbdda7e965197731248d16a634c1e"
PANEL = "d9abe69a6d7a87ace9e21be8c532af26a902b73354411db2ea6af6ce0bc0f468"
SELECTION = "7fc7c675323e58f76582c2d747874afc7940a0ae9e9651fd3bf12a1b2a60cd7d"
COUNT = 12480
STATUS = "V27_STATION02_RELAY01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"


def lineage():
    need(sha(PLAN.read_bytes()) == DESIGN and len(list(operations())) * 80 == COUNT, "locked probe")
    return dict(
        plan=DESIGN,
        parent_terminal=TERMINAL,
        prompts=PANEL,
        groups_hash=SELECTION,
        tokenizer=base.lineage()["tokenizer"],
        planned=COUNT,
        workspace_inputs=320,
        depths=list(DEPTHS),
        intervention="first_decision_only_no_cache",
    )


def groups(raw):
    need(len(raw) == 320, "80 blocks")
    for i in range(0, len(raw), 4):
        yield "workspace", [dict(x, id=x["key"]) for x in raw[i : i + 4]]


def validate(block):
    q = [x["query_ids"] for x in block]
    m = [x["memory_ids"] for x in block]
    need(
        len(block) == 4 and q[:2] == q[2:] and m[0] == m[1] and m[2] == m[3],
        "two questions by two gaps",
    )
    need(
        q[0][22] == 1675 and q[1][22] == 2444 and q[0][:22] + q[0][23:] == q[1][:22] + q[1][23:],
        "ordinal only",
    )
    a, b = m[0], m[2]
    need(
        a[12:14] == [781, 781]
        and b[24:26] == [781, 781]
        and a[:13] + a[14:] == b[:25] + b[26:]
        and a[26:] == b[26:]
        and a[26] == a[34]
        and q[0][26] in (a[27], a[35]),
        "one LF move",
    )


def parent(folder, tok):
    file = folder / "rows.jsonl"
    need(file.is_file() and file.resolve() == file, "ordinary source")
    raw = file.read_bytes()
    need(sha(raw) == PANEL and tok.get_vocab_size() == 32768, "exact panel")
    rows = list(map(json.loads, raw.splitlines()))
    for x in rows:
        q, m = x["query_ids"], x["memory_ids"]
        need(
            set(x)
            == {"route", "key", "expected", "token_ids", "stop_reason", "query_ids", "memory_ids"}
            and (len(q), len(m)) == (29, 41)
            and q[:2] == [1, 3]
            and q[-1] == 4
            and x["route"] == "workspace"
            and sha(base.pilot.form.canonical(["workspace", q, m])) == x["key"]
            and x["stop_reason"] == "eos"
            and x["token_ids"][-1] == 2,
            "locked original",
        )
    need(len({x["key"] for x in rows}) == 320, "unique")
    for _, block in groups(rows):
        validate(block)
    return rows


def attest(protocol):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    g = base.pilot.g
    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    need(snap.name == g.REV, "original snapshot")
    tok = base.pilot.form.tokenizer(snap / "tokenizer.json")
    raw = protocol.parent(OP, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    base.pilot.hf_check(raw, tok, hf)
    return snap, tok, raw


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    parser.add_argument("--source-commit", required=True)
    a = parser.parse_args()
    execute(
        a.source_commit,
        a.mode,
        sys.modules[__name__],
        CHECKOUT,
        OP,
        OUT,
        capture,
        verify_inputs=attest,
    )
