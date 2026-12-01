#!/usr/bin/env python3
"""Freeze tokenizer-only V26 depth-sweep inputs; never load model weights or score."""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import bench_ltws_beta as bench  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402
from latent_workspace import native_evaluation as ev  # noqa: E402
from latent_workspace import natural_memory as nm  # noqa: E402

PLAN = "configs/v26/DEPTH_SWEEP_01.json"
TRAINING_PLAN = "configs/v22/FULL_FT_RECOVERY_01.json"
SOURCES = [
    "scripts/prepare_v26_depth_sweep.py",
    "scripts/bench_ltws_beta.py",
    "src/latent_workspace/native_evaluation.py",
    "src/latent_workspace/natural_memory.py",
    TRAINING_PLAN,
    PLAN,
]


def rows(spec):
    path = Path(spec["path"])
    ex.require(ex.digest(path) == spec["sha256"], f"Frozen data bytes: {path.name}")
    out = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    ex.require(len(out) == spec["rows"], f"Frozen data rows: {path.name}")
    return out


def squad_sample(data, spec):
    """The frozen 1,000: lowest sha256 rank of ``v26-depth01:<id>``, then id order."""

    def rank(row):
        return hashlib.sha256(f"v26-depth01:{row['id']}".encode()).hexdigest()

    ranked = sorted(data, key=rank)
    chosen = sorted(ranked[: spec["sample"]], key=lambda r: r["id"])
    ex.require(len({r["id"] for r in chosen}) == spec["sample"], "Unique SQuAD sample")
    return chosen


def bench_boolq(tokenizer, question, passage):
    """The beta bench's own BoolQ inputs: its constants, f-strings and rendering."""

    def chat(text):
        messages = [{"role": "user", "content": text}]
        rendered = tokenizer.apply_chat_template(
            messages, tokenize=False, add_generation_prompt=True
        )
        return tokenizer.encode(rendered, add_special_tokens=False)

    return dict(
        closed=chat(f"{bench.BOOLQ_CLOSED}\n\nQuestion: {question} Answer:"),
        inline=chat(f"{bench.BOOLQ_OPEN}\n\nPassage: {passage}\n\nQuestion: {question} Answer:"),
        latent=chat(f"{bench.BOOLQ_LATENT}\n\nQuestion: {question} Answer:"),
        memory=tokenizer.encode(f"Passage: {passage}", add_special_tokens=False),
    )


def item(tokenizer, render, *, kind, question, passage, bounds):
    memory = tokenizer.encode(render["memory"].format(passage=passage), add_special_tokens=False)
    prompts = {
        route: ev.encode_chat(
            tokenizer, render[f"{kind}_{route}"].format(question=question, passage=passage)
        )
        for route in ("closed", "inline", "latent")
    }
    ex.require(0 < len(memory) <= bounds["max_memory_tokens"], "Memory bound; no truncation")
    ex.require(
        all(len(p) <= bounds["max_query_tokens"] for p in prompts.values()),
        "Query bound; no truncation",
    )
    return dict(memory_ids=memory, prompts=prompts)


def build(plan):
    ex.offline_environment()
    import tokenizers
    import transformers
    from transformers import AutoTokenizer

    expected = plan["expected_runtime"]
    ex.require(
        platform.python_version() == expected["python"]
        and transformers.__version__ == expected["transformers"],
        "Preparation runtime equals the sealed run's",
    )
    old = ex.read(ROOT / plan["comparison_plan"])
    ex.require(
        ex.digest(ROOT / plan["comparison_plan"]) == plan["comparison_plan_sha256"],
        "Comparison plan identity",
    )
    ex.require(old["training_plan"] == TRAINING_PLAN, "Training plan path")
    backbone = ex.read(ROOT / TRAINING_PLAN)["backbone"]
    tokenizer = AutoTokenizer.from_pretrained(
        backbone["repository"],
        revision=backbone["revision"],
        local_files_only=True,
        trust_remote_code=False,
    )
    ex.require(tokenizer.eos_token_id == 2, "Pinned EOS")
    candidates = plan["candidate_tokens"]
    for text, key in zip(candidates["texts"], ("no", "yes"), strict=True):
        ids = tokenizer.encode(text, add_special_tokens=False)
        ex.require(ids == [candidates[key]], f"Candidate token {text!r}")
    render, bounds = plan["rendering"], plan["bounds"]

    boolq = []
    for index, row in enumerate(rows(plan["data"]["boolq"])):
        question = row["question"].strip()
        question = question[0].upper() + question[1:] + "?"
        entry = item(
            tokenizer,
            render,
            kind="boolq",
            question=question,
            passage=row["passage"],
            bounds=bounds,
        )
        reference = bench_boolq(tokenizer, question, row["passage"])
        ex.require(
            reference == dict(entry["prompts"], memory=entry["memory_ids"]),
            "BoolQ prompts and memory equal the beta bench's",
        )
        boolq.append(
            dict(
                entry,
                id=f"boolq:{index}",
                label=int(bool(row["answer"])),
                group=hashlib.sha256(row["passage"].encode()).hexdigest(),
            )
        )

    squad = []
    for row in squad_sample(rows(plan["data"]["squad"]), plan["data"]["squad"]):
        entry = item(
            tokenizer,
            render,
            kind="squad",
            question=row["question"].strip(),
            passage=row["context"],
            bounds=bounds,
        )
        ex.require(
            type(row["answers"]) is list
            and row["answers"]
            and all(type(a) is str and a.strip() for a in row["answers"]),
            "Gold answers are a nonempty list of strings",
        )
        squad.append(dict(entry, id=f"squad:{row['id']}", golds=row["answers"], group=row["title"]))

    for items in (boolq, squad):
        partners = nm.wrong_partners([r["group"] for r in items])
        for r, j in zip(items, partners, strict=True):
            r["wrong"] = j
    audit = dict(
        boolq_items=len(boolq),
        squad_items=len(squad),
        boolq_groups=len({r["group"] for r in boolq}),
        squad_groups=len({r["group"] for r in squad}),
        boolq_yes=sum(r["label"] for r in boolq),
        max_memory_tokens=max(len(r["memory_ids"]) for r in boolq + squad),
        max_query_tokens=max(max(len(p) for p in r["prompts"].values()) for r in boolq + squad),
        memory_at_most_128=dict(
            boolq=sum(len(r["memory_ids"]) <= 128 for r in boolq),
            squad=sum(len(r["memory_ids"]) <= 128 for r in squad),
        ),
        bench_rendering_parity=len(boolq),
    )
    ex.require(
        audit["boolq_items"] == plan["planned"]["boolq_items"]
        and audit["squad_items"] == plan["planned"]["squad_items"],
        "Frozen item denominators",
    )
    return dict(
        schema="ltws-v26-depth-sweep-inputs-v1",
        plan_sha256=ex.plan_hash(plan),
        tokenizer=dict(
            repository=backbone["repository"],
            revision=backbone["revision"],
            eos=2,
            chat_template=tokenizer.chat_template,
        ),
        runtime=dict(
            python=platform.python_version(),
            transformers=transformers.__version__,
            tokenizers=tokenizers.__version__,
        ),
        audit=audit,
        boolq=boolq,
        squad=squad,
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True, type=Path)
    args = p.parse_args()
    plan = ex.read(ROOT / PLAN)
    data = build(plan)
    args.output.mkdir(parents=True, exist_ok=False)
    ex.write_gz(args.output / "INPUTS.json.gz", data)
    ex.write_new(
        args.output / "MANIFEST.json",
        dict(
            plan_sha256=ex.plan_hash(plan),
            files=ex.manifest(args.output),
            audit=data["audit"],
            source={n: ex.digest(ROOT / n) for n in SOURCES},
        ),
    )
    print(ex.canonical(data["audit"]))


if __name__ == "__main__":
    main()
