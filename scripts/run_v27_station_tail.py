"""One immutable Workspace continuation square. No pulse, cache, or checkpoint."""

import argparse
import base64
import sys
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_station_relay as relay  # noqa: E402
import v27_station_relay_probe as probe  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, execute  # noqa: E402

CHECKOUT = FURNACE / "worktrees/latent-v27-station02-tail01-20261221"
OP = FURNACE / "latent-v27-station02-tail01-20261221-operator"
OUT = FURNACE / "latent-v27-station02-tail01-20261221"
PLAN = ROOT / "provenance/engineering/v27_station02_tail01_20261221/PLAN.md"
DESIGN = "939ec11d9c5457beaf93124e216d9e5a7ae7e359f1f69812250220896e751fc0"
TERMINAL = "b17de12b894febe2ee098f73f823c99f584a043336b262178e880f22ebcb8db9"
COUNT = 1280
STATUS = "V27_STATION02_TAIL01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
TOKENS = {"eos": 2, "period": 29491, "lf": 781, "spaced_open": 1093, "open": 29500}
WORDS = {
    probe.IDS[s]: (probe.IDS[s], probe.IDS[s.title()]) for s in ("moon", "stone", "tree", "fish")
}
pilot = relay.base.pilot


def lineage():
    need(
        sha(PLAN.read_bytes()) == DESIGN
        and pilot.POLICY == dict(seed=47, temperature=0, top_p=1, cap=24, eos=2),
        "locked test",
    )
    return dict(
        plan=DESIGN,
        parent_terminal=TERMINAL,
        prompts=relay.PANEL,
        groups_hash=relay.SELECTION,
        tokenizer=relay.lineage()["tokenizer"],
        planned=COUNT,
        workspace_inputs=320,
        layouts=160,
        contrast_pairs=640,
        intervention="forced_first_only_clean_workspace",
        named_next=TOKENS,
    )


def groups(raw):
    for route, block in relay.groups(raw):
        for j in (0, 2):
            yield route, block[j : j + 2]


def prefix_ids(pair):
    left, right = pair
    x, y = [s["query_ids"] for s in pair]
    m = left["memory_ids"]
    need(
        m == right["memory_ids"]
        and x[22] == 1675
        and y[22] == 2444
        and x[:22] + x[23:] == y[:22] + y[23:]
        and [m[27], m[35]].count(x[26]) == 1,
        "only ordinal differs",
    )
    p = 29 if x[26] == m[27] else 37
    first, second = m[p], m[p + 2]
    need(first in WORDS and second in WORDS and first != second, "two single-token printed words")
    return (*WORDS[first], *WORDS[second])


def cells(pair):
    for forced in prefix_ids(pair):
        for x in pair:
            yield x, forced


def parent(folder, tok):
    raw = relay.parent(folder, tok)
    need(
        [tok.id_to_token(i) for i in TOKENS.values()] == ["</s>", ".", "<0x0A>", "▁(", "("],
        "next token map",
    )
    for name, i in probe.IDS.items():
        if i in {j for choices in WORDS.values() for j in choices}:
            need(
                tok.id_to_token(i) == "▁" + name
                and tok.decode([i], skip_special_tokens=False) == name,
                "prefix spelling",
            )
    support = set()
    for _, pair in groups(raw):
        for row, k in cells(pair):
            need(row["query_ids"][-1] == 4 and k != 2, "clean template and one supplied token")
            support.add((row["key"], k))
    need(len(support) == COUNT, "unique panel")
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
        for _, i in cells(pair):
            need(
                hf.decode([i], skip_special_tokens=False)
                == tok.decode([i], skip_special_tokens=False),
                "original spelling",
            )
    return snap, tok, raw


def observe(graph, row, forced, index, guard):
    import torch

    need(
        not torch.is_grad_enabled() and not graph.training and graph.cut == 4, "frozen native route"
    )
    first = {}
    n = 0

    def before(i):
        need(i == n + 1, "one guard per suffix token")
        guard(f"generation:{index}:{i}")

    def hook(mod, args, kw, out):
        nonlocal n
        need(
            not args
            and set(kw) == {"input_ids", "memory_ids", "attention_mask", "memory_mask"}
            and kw["attention_mask"].tolist() == [[1] * (30 + n)]
            and kw["memory_mask"].tolist() == [[1] * 41],
            "visible prefix and native memory",
        )
        if not n:
            result = out.logits[0, -1]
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
        n += 1

    handle = graph.register_forward_hook(hook, with_kwargs=True)
    try:
        # The original continuation helper checks exact question, memory and every generated ID.
        ids, stop, tail = probe.suffix(graph, row, forced, before)
    finally:
        handle.remove()
    need(
        0 < n == len(tail) == len(ids) - 1
        and ids[0] == forced
        and first["sha256"] == tail[0]["sha256"],
        "first step",
    )
    first.update(argmax_id=tail[0]["top"], top_ties=tail[0]["ties"])
    return dict(
        index=index,
        key=row["key"],
        route="workspace",
        forced=forced,
        first=first,
        token_ids=ids,
        stop_reason=stop,
        tail=tail,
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
