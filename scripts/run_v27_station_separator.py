"""SEP01: supply exactly two IDs and observe the first unrestricted step and suffix."""

import argparse
import base64
import sys
import zlib
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_tail as tail  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-station02-separator01-20261225"
OP = FURNACE / "latent-v27-station02-separator01-20261225-operator"
OUT = FURNACE / "latent-v27-station02-separator01-20261225"
PLAN = ROOT / "provenance/engineering/v27_station02_separator01_20261225/PLAN.md"
DESIGN = "92b1f359b15d6be834483cced4bc05b3e5be009a5345b762b93d8421264080f5"
TERMINAL = "99413e23737cd2805c88e7c04fed3fc51825d257d95b3474b5e6fbda2b5a9769"
COUNT = 768
STATUS = "V27_STATION02_SEP01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
SEPS = (29493, 1093, 781)
FIRST = (12143, 15397)
LAYOUTS = range(16, 80)
pilot = tail.pilot


def lineage():
    need(sha(PLAN.read_bytes()) == DESIGN and tail.lineage()["planned"] == 1280, "design")
    return dict(
        plan=DESIGN,
        parent_terminal=TERMINAL,
        prompts=tail.relay.PANEL,
        groups_hash=tail.relay.SELECTION,
        tokenizer=tail.lineage()["tokenizer"],
        planned=COUNT,
        workspace_inputs=128,
        layouts=len(LAYOUTS),
        backgrounds=16,
        forced_starts=list(FIRST),
        separators=list(SEPS),
        free_cap=22,
        intervention="assigned_two_id_prefix_native_workspace",
    )


def groups(raw):
    need(len(raw) == 320, "complete input ledger")
    for i, (route, pair) in enumerate(tail.groups(raw)):
        if i in LAYOUTS:
            yield route, pair


def cells(pair):
    need(tail.prefix_ids(pair)[:2] == FIRST, "expected moon")
    for word in FIRST:
        for sep in SEPS:
            for row in pair:
                yield row, (word, sep)


def square(raw):
    grid = defaultdict(set)
    support = set()
    for _, pair in groups(raw):
        m = pair[0]["memory_ids"]
        need(m[29] == m[37] == 12143 and {m[31], m[39]} == {8774, 8021}, "fact swap")
        for row, (word, sep) in cells(pair):
            q = row["query_ids"]
            need(q[26] in (m[27], m[35]), "known platform")
            key = (tuple(m[:31] + m[32:39] + m[40:]), tuple(q[:22] + q[23:26] + q[27:]))
            grid[key].add((m[31], q[26], q[22], word, sep))
            support.add((row["key"], word, sep))
    need(
        len(grid) == 16 and all(len(v) == 48 for v in grid.values()) and len(support) == COUNT,
        "complete separator square",
    )


def parent(folder, tok):
    raw = tail.parent(folder, tok)
    need([tok.id_to_token(i) for i in SEPS] == [",", "▁(", "<0x0A>"], "separator identity")
    square(raw)
    return raw


def attest(protocol):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    g = pilot.g
    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    need(snap.name == g.REV, "original snapshot")
    tok = pilot.form.tokenizer(snap / "tokenizer.json")
    raw = protocol.parent(OP, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    pilot.hf_check(raw, tok, hf)
    for _, pair in groups(raw):
        for _, prefix in cells(pair):
            need(
                hf.decode(list(prefix), skip_special_tokens=False)
                == tok.decode(list(prefix), skip_special_tokens=False),
                "original spelling",
            )
    return snap, tok, raw


def observe(graph, row, forced, index, guard):
    import torch

    from latent_workspace.native_evaluation import generate

    need(
        not torch.is_grad_enabled() and not graph.training and graph.cut == 4, "frozen native route"
    )
    need(len(forced) == 2 and forced[0] in FIRST and forced[1] in SEPS, "two locked IDs")
    prompt = row["query_ids"] + list(forced)
    first = {}
    steps = []

    def before(phase):
        need(phase == f"generation:{len(steps)}", "one guard per decision")
        guard(f"generation:{index}:{len(steps) + 2}")

    def hook(mod, args, kw, out):
        q = prompt + [a["top"] for a in steps]
        need(
            not args
            and set(kw) == {"input_ids", "memory_ids", "attention_mask", "memory_mask"}
            and kw["input_ids"].tolist() == [q]
            and kw["memory_ids"].tolist() == [row["memory_ids"]]
            and kw["attention_mask"].tolist() == [[1] * len(q)]
            and kw["memory_mask"].tolist() == [[1] * 41],
            "unchanged visible prefix and memory",
        )
        result = out.logits[0, -1]
        if not steps:
            need(
                result.shape == (32768,) and result.dtype in (torch.bfloat16, torch.float32),
                "native vocabulary",
            )
            raw = result.detach().float().cpu().numpy().astype("<f4", copy=False).tobytes()
            first.update(
                native_dtype=str(result.dtype),
                sha256=sha(raw),
                vector=base64.b64encode(zlib.compress(raw, 1)).decode("ascii"),
            )
        steps.append(tail.probe.scores(result))

    handle = graph.register_forward_hook(hook, with_kwargs=True)
    try:
        y = generate(
            graph,
            prompt,
            row["memory_ids"],
            guard=before,
            **(pilot.POLICY | {"cap": pilot.POLICY["cap"] - len(forced)}),
        )
    finally:
        handle.remove()
    need(
        0 < len(steps) <= 22
        and y["token_ids"] == [t["top"] for t in steps]
        and first["sha256"] == steps[0]["sha256"],
        "unrestricted suffix",
    )
    first.update(argmax_id=steps[0]["top"], top_ties=steps[0]["ties"])
    return dict(
        index=index,
        key=row["key"],
        route="workspace",
        forced=list(forced),
        first=first,
        token_ids=list(forced) + y["token_ids"],
        stop_reason=y["stop_reason"],
        tail=steps,
    )


def capture(graph, group, offset, guard):
    route, pair = group
    need(route == "workspace" and len(pair) == 2, "workspace pair")
    for i, (row, k) in enumerate(cells(pair), offset):
        yield observe(graph, row, k, i, guard)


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
