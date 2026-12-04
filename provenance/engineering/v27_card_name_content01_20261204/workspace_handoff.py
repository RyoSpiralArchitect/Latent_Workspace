"""Offline export of the verified baseline; no model, no Workspace scores and no inference."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_name_content as read  # noqa: E402


def export(tok, source, terminal):
    report = read.audit(tok, source, terminal)
    read.need(report == json.loads((HERE / "REPORT.json").read_bytes()), "base report differs")
    rows = read.p.verified(tok)
    ws = read.old.core.lines(read.p.WS)
    replies = read.old.core.lines(HERE / "furnace/ROWS.jsonl")
    out = []
    for r, w, o in zip(rows, ws, replies, strict=True):
        read.need(
            r["id"] == w["id"] == o["id"]
            and r["join_sha256"] == w["join_sha256"]
            and r["query_sha256"] == w["inline_query_sha256"],
            "paired provenance",
        )
        v = report["endpoints"][r["id"]]
        out.append(
            dict(
                id=r["id"],
                join_sha256=w["join_sha256"],
                question=w["question"],
                record=w["record"],
                gold=w["gold"],
                neighbor=w["neighbor"],
                card=r["card"],
                content=r["content"],
                card_line=r["card_line"],
                position=r["position"],
                base_terminal_sha256=terminal,
                inline_query_sha256=r["query_sha256"],
                workspace_query_sha256=w["query_sha256"],
                workspace_memory_sha256=w["memory_sha256"],
                base=dict(
                    text=o["text"],
                    token_ids=o["token_ids"],
                    stop=o["stop_reason"],
                    strict=v["strict"],
                    role=v["label"],
                    first_role=v["first_role"],
                    lower_margin=v["lower_margin"],
                    case_max_margin=v["case_max_margin"],
                ),
                workspace_status="NOT_RUN",
                workspace_observation=None,
            )
        )
    read.need(len(out) == len({r["id"] for r in out}) == 256, "one row per frozen ID")
    return b"".join(map(read.p.encoded, out))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--terminal", required=True)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    data = export(read.p.form.tokenizer(a.tokenizer), a.source, a.terminal)
    path = HERE / "BASE_WORKSPACE_JOIN.jsonl"
    if a.write:
        with path.open("xb") as f:
            f.write(data)
    else:
        read.need(path.read_bytes() == data, "published join differs from replay")
    print(json.dumps(dict(paired=256, workspace_observations=0, sha256=read.sha(data))))
