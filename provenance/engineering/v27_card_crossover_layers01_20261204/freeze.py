"""Project only the pre-existing seven crossover pairs; validate both historical raw archives."""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OLD = HERE.parent / "v27_card_name_content01_20261204"
WS = HERE.parent / "v27_card_name_content_workspace01_20261204"
BASE = "9364fae5894fa8b2d178fce575aca370da865b34"
TREES = ("540df7785db589aab1d345a29e6908a79b21d245", "d6638984062f6fe729f6c2680c39d11caddd540b")
ENDS = (
    "786fbc010d9a9df76adb7a7d3c9c6ec125500b4c400b35686641dab65fa7a09b",
    "9b66e5c3558d66c79d3537911cacd6b4be2701656894b570b900bbc7b1b294af",
)
SPELL = "b617a7c0e2a57783bd608f691da4559100f91b9b901b257feb7589a41b09455e"


def rows(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check(x):
    if not x:
        raise ValueError("historical evidence or selected-pair identity changed")


def project():
    inputs = rows(OLD / "INLINE_INPUTS.jsonl")
    all_ids = [r["id"] for r in inputs]
    check(len(set(all_ids)) == len(all_ids) == 256)
    inp = {r["id"]: r for r in inputs}
    winputs = rows(OLD / "WORKSPACE_PAIRS.jsonl")
    check([r["id"] for r in winputs] == all_ids)
    wi = {r["id"]: r for r in winputs}
    reads = []
    body = []
    for d, tree, end in zip((OLD, WS), TREES, ENDS, strict=True):
        rel = d.relative_to(ROOT).as_posix()
        for rev in (BASE, "HEAD"):
            check(
                subprocess.check_output(
                    ["git", "-C", str(ROOT), "rev-parse", rev + ":" + rel], text=True
                ).strip()
                == tree
            )
        f = d / "furnace"
        stop = (f / "FINISHED.json").read_bytes()
        check(sha(stop) == end)
        files = json.loads(stop)["files"]
        for n in ("ROWS.jsonl", "BODY.json", "BODY_BEFORE.json"):
            check(sha((f / n).read_bytes()) == files[n]["sha256"])
        body.append(json.loads((f / "BODY.json").read_bytes()))
        v = rows(f / "ROWS.jsonl")
        check([o["id"] for o in v] == all_ids)
        reads.append({o["id"]: o for o in v})
    check(body[0] == body[1] and body[0]["before"] == body[0]["after"] and body[0]["equal"] is True)
    sp = (WS / "SPELLING_READBACK.json").read_bytes()
    check(sha(sp) == SPELL)
    pairs = json.loads(sp)["permit_neighbor_to_target_and_current_pass_target_to_neighbor"]
    check(len(pairs) == 7 and len({i for pair in pairs for i in pair}) == 14)
    edges = {(x["a"], x["b"]) for x in rows(OLD / "MATCHES.jsonl") if x["axis"] == "name"}
    out = []
    for ix, (a, b) in enumerate(pairs, 1):
        check(
            (a, b) in edges
            and inp[a]["gold"] == inp[b]["gold"]
            and inp[a]["neighbor"] == inp[b]["neighbor"]
        )
        for i, card in ((a, "permit"), (b, "current pass")):
            r = inp[i]
            check(r["card"] == card and (r["l"], r["s"]) == (0, 1))
            data = {
                k: r[k]
                for k in (
                    "id",
                    "record",
                    "question",
                    "gold",
                    "neighbor",
                    "join_sha256",
                    "card",
                    "group",
                )
            }
            for name, obs, q, word in (
                ("inline", reads[0][i], r, r["neighbor"] if i == a else r["gold"]),
                ("workspace", reads[1][i], wi[i], r["gold"] if i == a else r["neighbor"]),
            ):
                check(
                    obs["query_ids"] == q["query_ids"]
                    and obs["memory_ids"] == q["memory_ids"]
                    and q["join_sha256"] == r["join_sha256"]
                )
                check(
                    obs["text"] in (word, word.capitalize())
                    and obs["stop_reason"] == "eos"
                    and obs["token_ids"] == [obs["first_decision"]["argmax_id"], 2]
                )
                data[name] = {k: q[k] for k in ("query_ids", "memory_ids")} | {
                    "endpoint": obs["first_decision"],
                    "reply": obs["text"],
                }
            out.append({"pair": ix, **data})
    return b"".join(
        (json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n").encode() for r in out
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    raw = project()
    dst = HERE / "BANK.jsonl"
    if a.write:
        with dst.open("xb") as f:
            f.write(raw)
    else:
        check(raw == dst.read_bytes())
    print(sha(raw), "14 selected IDs, 28 historical endpoints")
