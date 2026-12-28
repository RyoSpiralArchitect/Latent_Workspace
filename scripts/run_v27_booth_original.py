"""Booth-01 original only. Accept just the two locked, label-free native views."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_station_pilot as pilot  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from run_v27_matched_swap import FURNACE, ORIGINAL_SHA, execute  # noqa: E402

NAME = "latent-v27-booth01-original-20261226"
CHECKOUT = FURNACE / "worktrees" / NAME
OUT = FURNACE / NAME
OP = FURNACE / (NAME + "-operator")
LOCK = ROOT / "configs/v27/FT_READINESS_01.json"
PIN = "9d99adccdd040c6cf1cf0fe8531caf3a11c5655c7a7b36405b5e5f0cc09c3ab7"
STATUS = "V27_BOOTH01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"
COUNT = 10240
ROUTES = ("inline", "workspace")
groups = pilot.groups


def lineage():
    data = LOCK.read_bytes()
    need(sha(data) == PIN, "Booth input and scoring contract")
    cfg = json.loads(data)
    design = cfg["development"]
    body = cfg["learner"]["backbone"]
    need(
        body["identity"]["state_tree_v1_sha256"] == ORIGINAL_SHA
        and (body["repository"], body["revision"]) == (pilot.g.REPO, pilot.g.REV)
        and design["schema"] == "booth-01"
        and design["tokenizer"] == pilot.form.TOKENIZER_HASH
        and design["template"] == pilot.form.TEMPLATE_HASH
        and design["forced_tokens"] == 0
        and design["per_route"] * 2 == COUNT
        and pilot.POLICY == dict(seed=47, temperature=0, top_p=1, cap=24, eos=2)
        and all(sha((ROOT / "scripts" / f).read_bytes()) == h for f, h in design["source"].items()),
        "original identity, templates, scoring or generation policy",
    )
    return dict(
        design=PIN,
        tokenizer=design["tokenizer"],
        template=design["template"],
        original=ORIGINAL_SHA,
        intervention="none",
        vocabulary=32768,
        first_vector="little-endian float32, zlib+base64",
        trajectory="unrestricted native greedy; prefix and logits hashes, top ties, top and EOS",
        prompts={r: design["views"][r]["task_sha256"] for r in ROUTES},
        planned=dict.fromkeys(ROUTES, design["per_route"]),
        order=list(ROUTES),
    )


def parent(folder, tok):
    """Never accept even a permutation of the sealed tasks or any extra field."""
    plan = lineage()
    need(tok.get_vocab_size() == 32768, "native vocabulary")
    rows = []
    for route in ROUTES:
        path = folder / (route + ".jsonl")
        need(path.is_file() and path.resolve() == path, "ordinary absolute prompt file")
        data = path.read_bytes()
        need(sha(data) == plan["prompts"][route], "prompt pin: " + route)
        items = [json.loads(line) for line in data.splitlines()]
        need(len(items) == plan["planned"][route], "route census")
        last = ""
        for row in items:
            q, m = row["query_ids"], row["memory_ids"]
            need(
                set(row) == {"route", "key", "query_ids", "memory_ids"}
                and row["route"] == route
                and row["key"] == sha(pilot.form.canonical([route, q, m]))
                and row["key"] > last
                and type(q) is type(m) is list
                and bool(m) == (route == "workspace")
                and q[:2] == [1, 3]
                and q[-1] == 4
                and all(type(x) is int and 0 <= x < 32768 for x in q + m)
                and len(m) <= 128
                and len(q) + len(m) + 24 <= 256,
                "opaque ordered native input",
            )
            last = row["key"]
        rows.extend(items)
    need(len({r["key"] for r in rows}) == COUNT, "distinct tasks")
    return rows


def verify_inputs(protocol):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snap = Path(snapshot_download(pilot.g.REPO, revision=pilot.g.REV, local_files_only=True))
    need(snap.name == pilot.g.REV, "pinned snapshot")
    tok = pilot.form.tokenizer(snap / "tokenizer.json")
    rows = protocol.parent(OP, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    pilot.hf_check(rows, tok, hf)
    return snap, tok, rows


def capture(graph, group, offset, guard):
    """Pilot checks every real input/mask; add a compact passive witness on later steps."""
    route, (row,) = group
    need(graph.model.config.use_cache is False, "no cache")
    path = []

    def witness(_graph, _args, inputs, output):
        vec = output.logits[0, -1].detach().float().cpu()
        q = inputs["input_ids"][0].tolist()
        m = inputs["memory_ids"][0].tolist() if "memory_ids" in inputs else []
        i = int(vec.argmax())
        path.append(
            dict(
                prefix=sha(pilot.form.canonical([route, q, m])),
                vector_sha256=sha(vec.numpy().astype("<f4", copy=False).tobytes()),
                chosen=i,
                ties=int((vec == vec[i]).sum()),
                peak=float(vec[i]),
                eos=float(vec[2]),
            )
        )

    handle = graph.register_forward_hook(witness, with_kwargs=True)
    try:
        (obs,) = pilot.capture(graph, group, offset, guard)
    finally:
        handle.remove()
    need(
        [s["chosen"] for s in path] == obs["token_ids"]
        and path[0]["prefix"] == row["key"]
        and path[0]["vector_sha256"] == obs["first"]["sha256"],
        "native path",
    )
    yield dict(obs, path=path)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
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
        capture,
        verify_inputs=verify_inputs,
    )
