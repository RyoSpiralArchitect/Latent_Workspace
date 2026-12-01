#!/usr/bin/env python3
"""V26 depth sweep: natural passages as native latent memory in frozen Mistral.

Zero updates, saves or judges. Original Mistral is loaded once per role through
the V22 comparison's identity-checked path, and read through
``NativeMemoryCausalLM`` at every planned cut. Each item is scored closed book,
with its passage inline, with the latent prompt but no memory, and at every cut
with its own passage (right) and a partner's passage from another group
(wrong). The summary applies the frozen branch rule
(``natural_memory.choose_branch``) and names full-FT branch B, or none.

Guard cadence: a complete resource check once per item and every 8th generated
token; each check spawns two ``nvidia-smi`` processes. The CUDA allocator cap
stays in force for every forward.
"""

from __future__ import annotations

import gc
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import run_native_7b_canary as common  # noqa: E402
import run_v22_comparison as previous  # noqa: E402
import run_v22_diagnostics as prior_diag  # noqa: E402

from latent_workspace import execution as ex  # noqa: E402

PLAN = "configs/v26/DEPTH_SWEEP_01.json"
ENTRY = "scripts/run_v26_depth_sweep.py"
FROZEN_INPUTS = "configs/v26/depth_sweep_20261201/MANIFEST.json"
ROLES = ("boolq", "squad_right", "squad_wrong")
STATUS = "V26_DEPTH_SWEEP_ROLE_COMPLETE"
CUTS = [0, 2, 4, 6, 8, 12, 16]
GUARD_EVERY = 8
RULE = dict(
    current=4,
    deeper=[6, 8, 12, 16],
    fallback=2,
    boolq_min=0.5,
    squad_min=0.25,
    fallback_min_gain=0.02,
    anchors=["closed", "latent_empty"],
)


def validate(plan):
    ex.require(plan["schema"] == "ltws-v26-depth-sweep-01" and plan["no_retry"], "Plan")
    ex.require(
        ex.digest(ROOT / plan["comparison_plan"]) == plan["comparison_plan_sha256"],
        "Comparison plan identity",
    )
    ex.require(plan["cuts"] == CUTS and plan["roles"] == list(ROLES), "Frozen cuts and roles")
    ex.require({k: plan["branch_rule"][k] for k in RULE} == RULE, "Frozen branch rule")
    n = 3 + 2 * len(CUTS)
    ex.require(
        plan["planned"]
        == dict(
            roles=len(ROLES),
            boolq_items=3270,
            boolq_cells=3270 * n,
            squad_items=1000,
            squad_generations=1000 * n,
            new_sequences=1000 * n,
            native_weight_updates=0,
            checkpoint_saves=0,
            judge_calls=0,
            weight_deletions=0,
        ),
        "Finite sweep scope",
    )
    spec = plan["squad_generation"]
    ex.require(
        spec["temperature"] == 0 and spec["top_p"] == 1 and spec["max_new_tokens"] == 32,
        "Greedy bounded generation",
    )


def load_inputs(plan):
    folder = Path(plan["input_bundle"])
    ex.require(
        ex.digest(folder / "MANIFEST.json") == ex.digest(ROOT / FROZEN_INPUTS),
        "Committed input seal",
    )
    receipt = ex.read(folder / "MANIFEST.json")
    actual = ex.manifest(folder)
    actual.pop("MANIFEST.json")
    ex.require(actual == receipt["files"], "Frozen input bytes")
    ex.require(receipt["plan_sha256"] == ex.plan_hash(plan), "Input plan")
    for name, digest in receipt["source"].items():
        ex.require(ex.digest(ROOT / name) == digest, "Input preparation source")
    data = ex.read_gz(folder / "INPUTS.json.gz")
    ex.require(data["plan_sha256"] == ex.plan_hash(plan), "Tokenized plan identity")
    ex.require(
        len(data["boolq"]) == plan["planned"]["boolq_items"]
        and len(data["squad"]) == plan["planned"]["squad_items"],
        "Frozen item denominators",
    )
    for row in data["squad"]:
        ex.require(
            type(row["golds"]) is list and all(type(g) is str for g in row["golds"]), "Golds"
        )
    return data, receipt


def same_tokenizer(data, tokenizer, backbone):
    """The bundle was tokenized with exactly the tokenizer this role loaded."""
    recorded = data["tokenizer"]
    ex.require(
        recorded["repository"] == backbone["repository"]
        and recorded["revision"] == backbone["revision"]
        and recorded["eos"] == tokenizer.eos_token_id
        and recorded["chat_template"] == tokenizer.chat_template,
        "Input tokenizer equals the runtime tokenizer",
    )


def conditions(row, items, role):
    """(route, cut, prompt, memory) cells of one item for one role, in fixed order."""
    prompts, wrong = row["prompts"], items[row["wrong"]]["memory_ids"]
    cells = []
    if role in ("boolq", "squad_right"):
        cells += [
            ("closed", None, prompts["closed"], []),
            ("inline", None, prompts["inline"], []),
            ("latent_empty", None, prompts["latent"], []),
        ]
        cells += [("right", c, prompts["latent"], row["memory_ids"]) for c in CUTS]
    if role in ("boolq", "squad_wrong"):
        cells += [("wrong", c, prompts["latent"], wrong) for c in CUTS]
    return cells


def graphs(base, cuts=CUTS):
    from latent_workspace.native_memory import NativeMemoryCausalLM

    out = {c: base if c == base.cut else NativeMemoryCausalLM(base.model, cut=c) for c in cuts}
    ex.require(all(g.model is base.model for g in out.values()), "One shared frozen host")
    return out


def every(guard, steps):
    """Pass every ``steps``-th generation step (and the first) to the real guard."""

    def check(phase):
        if int(phase.rsplit(":", 1)[1]) % steps == 0:
            guard(phase)

    return check


def boolq_cell(graph, row, prompt, memory, candidates, device):
    from latent_workspace import native_evaluation as ev
    from latent_workspace.native_causality import tensor_digest

    last = graph(**ev.tensor_batch(prompt, memory, device)).logits[0, -1]
    no, yes = (float(last[candidates[k]].float()) for k in ("no", "yes"))
    predicted = int(yes > no)
    return dict(
        logit_no=no,
        logit_yes=yes,
        predicted=predicted,
        correct=predicted == row["label"],
        argmax=int(last.float().argmax()),
        logits_sha256=tensor_digest(last),
    )


def squad_cell(graph, row, prompt, memory, tokenizer, spec, device, guard=None):
    from latent_workspace import native_evaluation as ev
    from latent_workspace import natural_memory as nm

    result = ev.generate(
        graph,
        prompt,
        memory,
        seed=spec["seed"],
        cap=spec["max_new_tokens"],
        eos=tokenizer.eos_token_id,
        temperature=spec["temperature"],
        top_p=spec["top_p"],
        guard=guard or (lambda _: None),
    )
    text = tokenizer.decode(result["token_ids"], skip_special_tokens=True)
    answer = nm.answer_text(text)
    return dict(
        result,
        text=text,
        answer=answer,
        answer_words=len(answer.split()),
        exact=nm.squad_exact(answer, row["golds"]),
        f1=nm.squad_f1(answer, row["golds"]),
        contains=nm.squad_contains(answer, row["golds"]),
    )


def run(core, args, plan, seal):
    import torch

    from latent_workspace.optimizer_state import tree_hash

    data, receipt = load_inputs(plan)
    ex.write_new(args.output / "INPUT_MANIFEST.json", receipt)
    old = ex.read(ROOT / plan["comparison_plan"])
    base, tokenizer, guard, before = previous.prepare(core, args, {**old, **plan})
    ex.require(base.cut == 4, "Training plan's native cut")
    same_tokenizer(data, tokenizer, ex.read(ROOT / old["training_plan"])["backbone"])
    by_cut = graphs(base)
    device = next(base.parameters()).device
    dataset = "boolq" if args.role == "boolq" else "squad"
    items = data[dataset]
    counts = dict(items=0, cells=0, new_sequences=0, generated_tokens=0)
    with (args.output / "cells.jsonl").open("x") as stream, torch.no_grad():
        for n, row in enumerate(items):
            guard(f"{args.role}:{n}")
            for route, cut, prompt, memory in conditions(row, items, args.role):
                graph = by_cut[base.cut if cut is None else cut]
                if dataset == "boolq":
                    score = boolq_cell(graph, row, prompt, memory, plan["candidate_tokens"], device)
                else:
                    score = squad_cell(
                        graph,
                        row,
                        prompt,
                        memory,
                        tokenizer,
                        plan["squad_generation"],
                        device,
                        guard=every(guard, GUARD_EVERY),
                    )
                    counts["new_sequences"] += 1
                    counts["generated_tokens"] += score["generated_tokens"]
                record = dict(
                    id=row["id"],
                    route=route,
                    cut=cut,
                    memory_tokens=len(memory),
                    own_memory_tokens=len(row["memory_ids"]),
                    query_tokens=len(prompt),
                    **({"label": row["label"]} if dataset == "boolq" else {}),
                    **score,
                )
                previous.append(stream, record)
                counts["cells"] += 1
            counts["items"] += 1
            if (n + 1) % 100 == 0:
                print(f"{args.role} {n + 1}/{len(items)} {counts}", flush=True)
    gc.collect()
    torch.cuda.empty_cache()
    after = tree_hash(base.model.state_dict())
    ex.require(before == after, "Depth sweep mutated the model")
    ex.write_new(args.output / "WEIGHT_IDENTITY.json", dict(before=before, after=after, equal=True))
    guard("complete")
    return dict(
        **counts,
        native_weight_updates=0,
        checkpoint_saves=0,
        engine_imports=common.engine_imports(seal),
        **common.peak(),
    )


def tables(records, dataset):
    """Per-route/cut means: BoolQ accuracy, or SQuAD exact, F1 and containment."""
    sums = {}
    for r in records:
        key = (r["route"], r["cut"])
        entry = sums.setdefault(key, dict(n=0, correct=0, exact=0.0, f1=0.0, contains=0.0))
        entry["n"] += 1
        if dataset == "boolq":
            entry["correct"] += int(r["correct"])
        else:
            for metric in ("exact", "f1", "contains"):
                entry[metric] += r[metric]
    out = {}
    for (route, cut), e in sums.items():
        name = route if cut is None else f"{route}@{cut}"
        if dataset == "boolq":
            out[name] = dict(n=e["n"], accuracy=e["correct"] / e["n"])
        else:
            out[name] = {"n": e["n"], **{m: e[m] / e["n"] for m in ("exact", "f1", "contains")}}
    return out


def readabilities(table, metric, zero):
    """Readability per cut (string keys) against one zero point; ``None`` if empty."""
    from latent_workspace import natural_memory as nm

    if zero not in table or "inline" not in table:
        return {str(c): None for c in CUTS}  # an empty subset has nothing to read
    base, inline = table[zero][metric], table["inline"][metric]
    return {str(c): nm.readability(table[f"right@{c}"][metric], base, inline) for c in CUTS}


def read_table(boolq, squad, zero_points):
    from latent_workspace import natural_memory as nm

    b, s = tables(boolq, "boolq"), tables(squad, "squad")
    by_zero = {
        z: dict(boolq=readabilities(b, "accuracy", z), squad=readabilities(s, "f1", z))
        for z in zero_points
    }
    rule = {
        str(c): {
            task: nm.conservative(*(by_zero[z][task][str(c)] for z in RULE["anchors"]))
            for task in ("boolq", "squad")
        }
        for c in CUTS
    }
    return dict(boolq=b, squad=s, readability=by_zero, rule_readability=rule)


def fallback_detail(squad):
    """Paired per-item SQuAD F1, fallback cut minus current cut, right passages."""
    from latent_workspace import natural_memory as nm

    f1 = {(r["id"], r["cut"]): r["f1"] for r in squad if r["route"] == "right"}
    items = sorted({i for i, _ in f1})
    return nm.paired_interval([f1[i, RULE["fallback"]] - f1[i, RULE["current"]] for i in items])


def summary(folder, plan):
    from latent_workspace import natural_memory as nm

    records = {r: prior_diag.journal(folder / r / "cells.jsonl") for r in ROLES}
    boolq = records["boolq"]
    squad = records["squad_right"] + records["squad_wrong"]
    ex.require(len(boolq) == plan["planned"]["boolq_cells"], "BoolQ cell denominator")
    ex.require(len(squad) == plan["planned"]["squad_generations"], "SQuAD denominator")
    ends = [ex.read(folder / r / "FINISHED.json")["outcome"] for r in ROLES]
    sequences = sum(e["new_sequences"] for e in ends)
    ex.require(sequences == plan["planned"]["new_sequences"], "Planned generated sequences")
    zero_points = ["closed", "latent_empty", "right@0"]

    def small(r):
        return r["own_memory_tokens"] <= 128  # the proven native backward envelope

    result = dict(
        all=read_table(boolq, squad, zero_points),
        memory_at_most_128=read_table(
            [r for r in boolq if small(r)], [r for r in squad if small(r)], zero_points
        ),
    )
    detail = fallback_detail(squad)
    branch = nm.choose_branch(result["all"]["rule_readability"], plan["branch_rule"], detail)
    return dict(
        **result,
        branch=branch,
        boolq_cells=len(boolq),
        squad_generations=len(squad),
        new_sequences=sequences,
        generated_tokens=sum(e["generated_tokens"] for e in ends),
        native_weight_updates=0,
        checkpoint_saves=0,
    )


RUN = previous.EvaluationRun(
    root=ROOT,
    entry=ENTRY,
    plan_path=PLAN,
    tiny_pass="TINY_V26_DEPTH_SWEEP_PASS_NOT_7B",
    roles=ROLES,
    role_status={r: STATUS for r in ROLES},
    validate=validate,
    load=common.load,
)

if __name__ == "__main__":
    os.environ["CUBLAS_WORKSPACE_CONFIG"] = ":4096:8"
    os.environ["LTWS_CPU_SDPA_BACKEND"] = "math"
    raise SystemExit(RUN.main({r: run for r in ROLES}, summary))
