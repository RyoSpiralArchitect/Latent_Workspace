"""Prompt-only Station-02 pilot. No solution, score, intervention or checkpoint input."""

import base64
import json
import zlib
from collections import Counter
from pathlib import Path

import prepare_v27_selectivity_inputs as form
import run_v27_binding_calibration as g
from run_v27_binding_calibration import need, sha
from v27_card_name_content_panel import POLICY

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "provenance/engineering/v27_x2_design01_20261219/STATION_02.json"
PLAN_SHA = "bd24747f48e5fb31d1e075d4b533cb0ebf6de23a747d0f33e890e7b2f3828687"
PROMPTS = "c74e2936580de001177da48d879c921f612084a3d2272e467c09322b04f2b2a6"
COUNT = 640
VOCAB = 32768
STATUS = "V27_STATION02_PILOT01_ORIGINAL_COMPLETE_DEVELOPMENT_ONLY"


def lineage():
    need(sha(PLAN.read_bytes()) == PLAN_SHA, "frozen input plan")
    plan = json.loads(PLAN.read_bytes())
    need(
        plan["pilot"]["prompts"] == PROMPTS
        and plan["pilot"]["unique_prompts"] == COUNT
        and plan["tokenizer"] == form.TOKENIZER_HASH
        and plan["generation_cap"] == 24
        and POLICY == dict(seed=47, temperature=0, top_p=1, cap=24, eos=2),
        "pilot size / decoding",
    )
    return dict(
        design=PLAN_SHA,
        prompts=PROMPTS,
        tokenizer=plan["tokenizer"],
        vocabulary=VOCAB,
        first_vector="little-endian float32, zlib+base64",
        intervention="none",
        planned=dict(inline=320, workspace=320),
    )


def parent(folder, tok):
    """Only the exact prompt export. Do not pass a solution tree to the caller."""
    path = folder / "rows.jsonl"
    need(path.is_file() and path.resolve() == path, "ordinary absolute prompt path")
    data = path.read_bytes()
    need(sha(data) == PROMPTS and tok.get_vocab_size() == VOCAB, "pilot prompts and vocabulary")
    rows = [json.loads(line) for line in data.splitlines()]
    verify(rows)
    return rows


def verify(rows):
    need(Counter(r["route"] for r in rows) == lineage()["planned"], "paired route census")
    keys = []
    for r in rows:
        q, m = r["query_ids"], r["memory_ids"]
        sig = sha(form.canonical([r["route"], q, m]))
        need(
            set(r) == {"key", "route", "query_ids", "memory_ids"}
            and r["key"] == sig
            and type(q) is type(m) is list
            and q[:2] == [1, 3]
            and q[-1] == 4
            and bool(m) == (r["route"] == "workspace")
            and len(m) <= 128
            and len(q) + len(m) + POLICY["cap"] <= 256
            and all(type(x) is int and 0 <= x < VOCAB for x in q + m),
            "opaque prompt or route",
        )
        keys.append(sig)
    need(keys == sorted(set(keys)), "unique frozen order")


def groups(rows):
    # Preserve the frozen file order. One forward sequence per key, never batched.
    for r in rows:
        yield r["route"], [dict(r, id=r["key"])]


def hf_check(rows, tok, hf):
    need(
        sha(hf.get_chat_template().encode()) == form.TEMPLATE_HASH and hf.eos_token_id == 2,
        "HF template and stop",
    )
    for r in rows:
        q, m = r["query_ids"], r["memory_ids"]
        literal = tok.decode(q, skip_special_tokens=False)
        need(literal.startswith("<s>[INST] ") and literal.endswith("[/INST]"), "single message")
        message = literal.removeprefix("<s>[INST] ").removesuffix("[/INST]")
        query = hf.apply_chat_template(
            [dict(role="user", content=message)],
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False,
        )
        memory = tok.decode(m, skip_special_tokens=False)
        need(
            list(query) == q
            and list(hf.encode(memory, add_special_tokens=False)) == m
            and ("Record: " in message) == (not m)
            and (not m or memory.startswith("Record: ")),
            "native query or memory",
        )


def attest(folder):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    need(snap.name == g.REV, "pinned original snapshot")
    tok = form.tokenizer(snap / "tokenizer.json")
    raw = parent(folder, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    hf_check(raw, tok, hf)
    return snap, tok, raw


def observe(graph, row, index, guard):
    """Check the actual input at every forward, passively copy the first full vocabulary."""
    import torch

    from latent_workspace.native_evaluation import generate

    need(graph.cut == 4 and not graph.training and not torch.is_grad_enabled(), "native cut")
    q, m = row["query_ids"], row["memory_ids"]
    emitted = []
    first = {}

    def witness(module, args, kw, result):
        fields = {"input_ids", "attention_mask"}
        if m:
            fields.update(("memory_ids", "memory_mask"))
        need(
            not args
            and set(kw) == fields
            and kw["input_ids"].tolist() == [q + emitted]
            and kw["attention_mask"].tolist() == [[1] * (len(q) + len(emitted))]
            and (
                not m
                or (
                    kw["memory_ids"].tolist() == [m]
                    and kw["memory_mask"].tolist() == [[1] * len(m)]
                )
            ),
            "independent native prefix and route",
        )
        vec = result.logits[0, -1].detach().float().cpu()
        need(
            vec.shape == (VOCAB,)
            and bool(torch.isfinite(vec).all())
            and result.logits.dtype in (torch.bfloat16, torch.float32),
            "finite unmasked vocabulary",
        )
        i = int(vec.argmax())
        if not emitted:
            raw = vec.numpy().astype("<f4", copy=False).tobytes()
            first.update(
                native_dtype=str(result.logits.dtype),
                sha256=sha(raw),
                vector=base64.b64encode(zlib.compress(raw, 1)).decode("ascii"),
                argmax_id=i,
                top_ties=int((vec == vec[i]).sum()),
            )
        emitted.append(i)
        # Returning None leaves the original native logits untouched.

    def check(phase):
        need(phase == f"generation:{len(emitted)}", "one guard per emitted token")
        guard(f"generation:{index}:{len(emitted)}")

    handle = graph.register_forward_hook(witness, with_kwargs=True)
    try:
        answer = generate(graph, q, m, guard=check, **POLICY)
    finally:
        handle.remove()
    need(emitted and answer["token_ids"] == emitted, "native greedy and forward count")
    return dict(
        index=index,
        key=row["key"],
        route=row["route"],
        first=first,
        token_ids=emitted,
        stop_reason=answer["stop_reason"],
    )


def capture(graph, group, offset, guard):
    route, (row,) = group
    need(route == row["route"], "route")
    yield observe(graph, row, offset, guard)
