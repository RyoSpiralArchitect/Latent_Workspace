"""The existing, pinned 256-case route pair; no new prompt/answer bank and no trained body."""

import json
import subprocess

import v27_card_name_content_panel as base
from read_v27_single_inline import ORIGINAL_SHA
from run_v27_binding_calibration import need, sha

ROOT = base.ROOT
HERE = ROOT / "provenance/engineering/v27_card_name_content_workspace01_20261204"
PLAN = HERE / "ROLE.json"
FORMER = base.HERE
TERM = "786fbc010d9a9df76adb7a7d3c9c6ec125500b4c400b35686641dab65fa7a09b"
INPUT = "3cd610bebfbef39d1f6168008db03dbfb9924c466b83974e594e0231c858d487"
WORKSPACE_INPUTS = "41f4098f73fef99954f78820af18d32389ab91cde18fa3dd52a47e8b466ea83a"
BASE_JOIN = "8404a2b333c87e53a3d88c82e79bb26da5f6faac8ca2ecc6aa2cab84ae8a848c"
OLD_SOURCE = "95080940910e388febe06eb361a03982ad433e35"
CLOSED = "0a5031c29fe395c36179853ceede0b7356ae433d"
CLOSED_TREE = "540df7785db589aab1d345a29e6908a79b21d245"
CUT = 4
ROUTE = "original_workspace_cut4"
FINISHED = "V27_CARD_NAME_CONTENT_SAME_BODY_WORKSPACE_256_COMPLETE"
POLICY, INSTRUCTION, PLANNED, CAP, form = (
    base.POLICY,
    base.INSTRUCTION,
    base.PLANNED,
    base.CAP,
    base.form,
)


def verify_parent():
    rel = FORMER.relative_to(ROOT).as_posix()
    for ref in (CLOSED, "HEAD"):
        tree = subprocess.check_output(
            ["git", "-C", str(ROOT), "rev-parse", ref + ":" + rel], text=True
        ).strip()
        need(tree == CLOSED_TREE, "original bundle tree changed")
    paths = [
        base.PLAN,
        base.WS,
        FORMER / "furnace/FINISHED.json",
        FORMER / "furnace/BODY.json",
        FORMER / "furnace/BODY_BEFORE.json",
    ]
    digests = [
        INPUT,
        WORKSPACE_INPUTS,
        TERM,
        "d774c0e1ffd01ff6201fa100c22f9dc3b6d675c859910fb0f3195daa3c7f6f5c",
        "2fc18fdc85987d587e1d818d488c0b392834a577ad9ab58a96c9b4f0480ef593",
    ]
    need(
        all(
            p.resolve(strict=True) == p and sha(p.read_bytes()) == h
            for p, h in zip(paths, digests, strict=True)
        ),
        "original physical seals",
    )
    end = json.loads(paths[2].read_bytes())
    body = json.loads(paths[3].read_bytes())
    need(
        (
            end["source_commit"],
            end["status"],
            end["route"],
            end["completed"],
            end["updates"],
            end["input_seal_sha256"],
        )
        == (OLD_SOURCE, base.FINISHED, "original_inline", 256, 0, INPUT)
        and body == dict(before=ORIGINAL_SHA, after=ORIGINAL_SHA, equal=True),
        "not the closed same-weight baseline",
    )
    need(
        json.loads(PLAN.read_bytes())
        == dict(
            schema="v27-card-original-workspace-01",
            route=ROUTE,
            cut=CUT,
            planned=PLANNED,
            body_sha256=ORIGINAL_SHA,
            inline_source=OLD_SOURCE,
            inline_terminal_sha256=TERM,
            semantic_input_seal_sha256=INPUT,
            workspace_inputs_sha256=WORKSPACE_INPUTS,
            policy=POLICY,
        ),
        "role protocol",
    )


def verified(tok):
    verify_parent()
    inline = base.verified(tok)
    ws = [json.loads(x) for x in base.WS.read_bytes().splitlines()]
    need(len(inline) == len(ws) == PLANNED, "paired denominator")
    out = []
    for r, s in zip(inline, ws, strict=True):
        need(
            all(
                r[k] == s[k]
                for k in (
                    "id",
                    "question",
                    "record",
                    "gold",
                    "neighbor",
                    "target_ids",
                    "join_sha256",
                )
            )
            and r["memory_ids"] == []
            and r["query_sha256"] == s["inline_query_sha256"]
            and s["instruction"] == INSTRUCTION
            and s["query_ids"] != r["query_ids"]
            and s["memory_ids"]
            and s["query_sha256"] == base.token_hash(s["query_ids"])
            and s["memory_sha256"] == base.token_hash(s["memory_ids"]),
            "frozen semantics or route tokens",
        )
        out.append(
            r
            | {
                k: s[k]
                for k in (
                    "query_ids",
                    "memory_ids",
                    "query_sha256",
                    "memory_sha256",
                    "inline_query_sha256",
                )
            }
        )
    return out
