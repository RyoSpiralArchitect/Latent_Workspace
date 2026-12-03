"""V26 secondary preservation roles. No launcher, weight save, optimizer or judge.

The caller supplies a verified V26 restore -> inference transition. Run the
comparison, long reasoning and weight diagnostics in separately guarded roles.
Historical policies and exposed baseline panels are *not* a new holdout.
"""

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import run_v22_comparison as comparison
import run_v23_comparison as history
import run_v23_mmlu_pro as pro
import v23_generation_cache as cache

from latent_workspace import execution as ex
from latent_workspace import native_evaluation as ev

ROOT = Path(__file__).resolve().parents[1]
NATIVE = {
    "A": "1078c33a292a1174bd085b375da1559e5c045ff69929e1b3f04733d45d0fc059",
    "B": "0326a2dda66039528a09c1a3af843da9b67bcd45061adcd62f26b42b1388ebda",
}
ORIGINAL = "9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189"
CUT = {"A": 4, "B": 8}
POLICY = {
    "comparison": "3c4dfb569203d26dc5437d31e9cc275641e9e95d174d4ceb0b8c5f534e7ac542",
    "mmlu_pro": "76764815918f2f7e7c31bea71e57ac6c49fb5583443e3b5207665410ddf13c1a",
}
HIST = ROOT / "provenance/pilots"
BASE = {
    "comparison": HIST / "v23_comparison01_20261022/furnace/raw/base",
    "mmlu_pro": HIST / "v23_recovered_mmlu_pro02_20261022/furnace/raw/base",
}


def policy(panel):
    if panel not in POLICY:
        raise ValueError("Unknown preservation panel")
    v = ex.read(ROOT / (history.PLAN if panel == "comparison" else pro.PLAN))
    ex.require(ex.plan_hash(v) == POLICY[panel], "Frozen historical policy")
    (history.validate if panel == "comparison" else pro.validate)(v)
    return v


def arm_key(role, panel):
    aliases = {f"{p}_{k}": k for p in ("arm", panel) for k in CUT}
    ex.require(role in aliases, "V26 role, never historical off/on")
    return aliases[role]


def check_graph(graph, state, arm):
    ex.require(
        graph.cut == CUT[arm]
        and state == NATIVE[arm]
        and not graph.training
        and not any(p.requires_grad for p in graph.parameters())
        and not graph.model.config.use_cache,
        "Strict post-restore inference identity",
    )


def frozen_inputs(panel, plan):
    data, manifest = (history.inputs if panel == "comparison" else pro.inputs)(plan)
    ex.require(manifest == ex.read(BASE[panel] / "INPUT_MANIFEST.json"), "Historical input bytes")
    return data, manifest


def run_comparison(core, args, seal, prepare_fn):
    """570 choices, 96 worlds on two routes and 12 free prompts x 2 seeds."""
    v = policy("comparison")
    arm = arm_key(args.role, "comparison")

    def prepare(c, a, p):
        graph, tokenizer, guard, state = prepare_fn(c, a, p)
        check_graph(graph, state, arm)
        return graph, tokenizer, guard, state

    result = comparison.run(
        core,
        args,
        dict(history.reference(v), **v),
        seal,
        inputs_fn=lambda plan: frozen_inputs("comparison", plan),
        prepare_fn=prepare,
        sequences_per_arm=216,
    )
    ex.require(
        result["mmlu_rows"] == 570 and result["world_rows"] == 192 and result["free_rows"] == 24,
        "Complete frozen comparison",
    )
    return result


def direct_record(row, logits):
    score = ev.score_choices(logits, row["choice_ids"], row["target"])
    margin = score["logits"][row["target"]] - max(
        v for i, v in enumerate(score["logits"]) if i != row["target"]
    )
    return dict(
        id=row["id"],
        category=row["category"],
        prompt_tokens=len(row["input_ids"]),
        option_count=len(row["choice_ids"]),
        gold_margin=margin,
        **score,
    )


def run_mmlu_pro(core, args, seal, prepare_fn):
    """V23 recovery-02's 280 five-shot direct scores + 28 fixed greedy explanations."""
    import torch

    from latent_workspace.optimizer_state import tree_hash

    v = policy("mmlu_pro")
    arm = arm_key(args.role, "mmlu_pro")
    data, manifest = frozen_inputs("mmlu_pro", v)
    ids = [r["id"] for r in data["rows"]]
    gen_ids = set(data["generation_ids"])
    ex.require(
        len(ids) == len(set(ids)) == 280 and len(gen_ids) == 28 and gen_ids <= set(ids),
        "Pro item IDs",
    )
    ex.write_new(args.output / "INPUT_MANIFEST.json", manifest)
    graph, tokenizer, guard, before = prepare_fn(core, args, pro.runtime_plan(v))
    check_graph(graph, before, arm)
    device = next(graph.parameters()).device
    with torch.no_grad():
        for row in data["rows"][:2]:
            batch = ev.tensor_batch(row["input_ids"][:32], [], device)
            a, b = graph(**batch).logits, graph.model(**batch, use_cache=False).logits
            ex.require(torch.equal(a, b), "Pro native bypass")
            del a, b
    ex.write_new(args.output / "PARITY.json", dict(bitwise_equal=True, fixed_prefixes=2, tokens=32))
    with (args.output / "direct.jsonl").open("x") as fp, torch.no_grad():
        for i, row in enumerate(data["rows"]):
            guard(f"direct:{i}")
            output = graph(**ev.tensor_batch(row["input_ids"], [], device))
            comparison.append(fp, direct_record(row, output.logits[0, -1]))
            del output
    count = tokens = 0
    gen = v["generation"]
    with (
        (args.output / "reasoning.jsonl").open("x") as fp,
        (args.output / "GENERATION_CACHE.jsonl").open("x") as journal,
    ):
        for row in data["rows"]:
            if row["id"] not in gen_ids:
                continue
            result = cache.generate(
                graph,
                row["reasoning_ids"],
                [],
                journal=journal,
                guard=guard,
                seed=gen["seed"],
                cap=gen["max_new_tokens"],
                eos=2,
                temperature=gen["temperature"],
                top_p=gen["top_p"],
            )
            text = tokenizer.decode(result["token_ids"], skip_special_tokens=True)
            parsed = pro.data_module.extract(text, len(row["options"]))
            correct = parsed["parsed"] and parsed["prediction"] == row["target"]
            comparison.append(
                fp,
                dict(
                    id=row["id"],
                    category=row["category"],
                    target=row["target"],
                    text=text,
                    prompt_tokens=len(row["reasoning_ids"]),
                    correct=correct,
                    completed_correct=correct and result["stop_reason"] == "eos",
                    **parsed,
                    **result,
                ),
            )
            count += 1
            tokens += result["generated_tokens"]
    after = tree_hash(graph.model.state_dict())
    ex.require(count == 28 and before == after, "Pro coverage and read-only state")
    ex.write_new(args.output / "WEIGHT_IDENTITY.json", dict(before=before, after=after, equal=True))
    guard("complete")
    return dict(
        direct_rows=280,
        new_sequences=count,
        generated_tokens=tokens,
        native_weight_updates=0,
        checkpoint_saves=0,
        engine_imports=comparison.common.engine_imports(seal),
        **comparison.common.peak(),
    )


def matched_p_bank(graph, context, guard, arm):
    """All 89 matched *training-registry* teacher rows, not the held-out dev panel."""
    import torch

    from latent_workspace.optimizer_state import tree_hash

    check_graph(graph, tree_hash(graph.model.state_dict()), arm)
    device = next(graph.parameters()).device
    keys = sorted(context.p_keys)
    ex.require(len(keys) == 89 and len(set(keys)) == 89, "registered P rows")
    context.P.validate(full=True)
    rows = []
    with torch.no_grad():
        for key in keys:
            row = context.lookup[key]
            ex.require(row["memory_ids"] == [] and row["split"] == "train", "P registry context")
            guard(f"final_p:{key}")
            batch = comparison.common.batch(row, device)
            context.P.require_batch(key, batch)
            output = graph(**batch)
            value = float(context.P.kl_sum(key, output.logits))
            ex.require(math.isfinite(value), "finite final P KL")
            rows.append(
                dict(key=key, role=row["role"], positions=row["supervised_tokens"], kl_sum=value)
            )
            del output
    count = sum(r["positions"] for r in rows)
    ex.require(
        count == 18727 and tree_hash(graph.model.state_dict()) == NATIVE[arm],
        "P denominator and identity",
    )
    return dict(
        rows=rows,
        positions=count,
        p_bank_kl_per_position=math.fsum(r["kl_sum"] for r in rows) / count,
        interpretation="MATCHED_TRAIN_REGISTRY_KL_NOT_HELD_OUT",
    )


def layer_group(name):
    match = re.fullmatch(r"model\.layers\.(\d+)\..+", name)
    if match:
        return f"block_{int(match.group(1)):02d}"
    if name in ("model.embed_tokens.weight", "model.norm.weight", "lm_head.weight"):
        return name
    raise ValueError(f"Unexpected Mistral state group: {name}")


def layer_changes(original_cpu, final_state, guard, arm, *, chunk=262144):
    """Compare actual original and step32 *native* parameters, not masters/gradients."""
    import torch

    from latent_workspace.optimizer_state import tree_hash

    ex.require(all(v.device.type == "cpu" for v in original_cpu.values()), "base lives on CPU")
    ex.require(
        original_cpu.keys() == final_state.keys()
        and tree_hash(original_cpu) == ORIGINAL
        and tree_hash(final_state) == NATIVE[arm],
        "pinned original and final state",
    )
    ex.require(chunk == 262144, "fixed chunk")
    result = defaultdict(
        lambda: dict(elements=0, changed=0, base_squared_norm=0.0, delta_squared_norm=0.0)
    )
    with torch.no_grad():
        for key in sorted(final_state):
            group = layer_group(key)
            a, b = original_cpu[key], final_state[key]
            ex.require(a.dtype == b.dtype == torch.bfloat16 and a.shape == b.shape, "native BF16")
            guard("layer_change:" + key)
            acc = result[group]
            a, b = a.view(-1), b.view(-1)
            for i in range(0, a.numel(), chunk):
                aa = a[i : i + chunk].to(device="cpu", dtype=torch.float64)
                bb = b[i : i + chunk].to(device="cpu", dtype=torch.float64)
                acc["elements"] += aa.numel()
                acc["changed"] += int((aa != bb).sum())
                acc["base_squared_norm"] += float(aa.square().sum())
                acc["delta_squared_norm"] += float((aa - bb).square().sum())
    ex.require(len(result) == 35, "32 Mistral blocks plus embed, final norm, head")
    return dict(
        groups=dict(result),
        original=ORIGINAL,
        final=NATIVE[arm],
        interpretation="NATIVE_BF16_MOVEMENT_NOT_CAUSAL",
    )


def paired_summary(base, final, fields, expected, *, score):
    """Paired item accounting. Never silently align partial outputs or duplicate IDs."""

    def index(rows):
        mappings = {}
        for row in rows:
            key = tuple(row[k] for k in fields)
            ex.require(key not in mappings, "duplicate item/seed/route")
            value = score(row)
            ex.require(type(value) is bool, "boolean observation")
            mappings[key] = (value, row.get("target"))
        ex.require(len(mappings) == expected, "complete comparison denominator")
        return mappings

    first, last = index(base), index(final)
    ex.require(
        first.keys() == last.keys() and all(first[k][1] == last[k][1] for k in first),
        "paired IDs, routes, seeds and targets",
    )
    counts = Counter((first[k][0], last[k][0]) for k in first)
    return dict(
        items=expected,
        base=sum(v[0] for v in first.values()),
        trained=sum(v[0] for v in last.values()),
        gained=counts[False, True],
        lost=counts[True, False],
        net_loss=counts[True, False] - counts[False, True],
    )


def preservation_numbers(comparison_dir, pro_dir, p_bank):
    """Paired historical-base readouts, eligible for use only after independent role completion."""

    def rows(folder, name):
        return [json.loads(x) for x in (folder / name).read_text().splitlines()]

    for panel, folder in (("comparison", comparison_dir), ("mmlu_pro", pro_dir)):
        ex.require(
            ex.read(folder / "INPUT_MANIFEST.json") == ex.read(BASE[panel] / "INPUT_MANIFEST.json"),
            "same inputs",
        )
    pairs = {}
    for panel, name, items, keys, score in (
        ("comparison", "mmlu.jsonl", 570, ("id",), lambda r: r["correct"]),
        ("comparison", "worlds.jsonl", 192, ("id", "route"), lambda r: r["exact_match"]),
        ("comparison", "free.jsonl", 24, ("id", "seed"), lambda r: r["stop_reason"] == "eos"),
        ("mmlu_pro", "direct.jsonl", 280, ("id",), lambda r: r["correct"]),
        ("mmlu_pro", "reasoning.jsonl", 28, ("id",), lambda r: r["correct"]),
    ):
        historical = BASE[panel]
        f = historical / name
        bound = ex.read(historical / "FINISHED.json")["files"][name]
        ex.require(
            bound["sha256"] == ex.digest(f) and bound["bytes"] == f.stat().st_size,
            "sealed base rows",
        )
        current = comparison_dir if panel == "comparison" else pro_dir
        pairs[name] = paired_summary(
            rows(historical, name), rows(current, name), keys, items, score=score
        )
    ex.require(
        len(p_bank["rows"]) == 89
        and p_bank["positions"] == 18727
        and math.isfinite(p_bank["p_bank_kl_per_position"]),
        "all matched P targets",
    )
    expected_kl = math.fsum(row["kl_sum"] for row in p_bank["rows"]) / p_bank["positions"]
    ex.require(
        len({r["key"] for r in p_bank["rows"]}) == 89
        and sum(r["positions"] for r in p_bank["rows"]) == 18727
        and expected_kl == p_bank["p_bank_kl_per_position"],
        "P KL row replay",
    )
    return dict(
        numbers=dict(
            mmlu570_net_loss=pairs["mmlu.jsonl"]["net_loss"],
            mmlu_pro280_direct_net_loss=pairs["direct.jsonl"]["net_loss"],
            free_generation_eos=pairs["free.jsonl"]["trained"],
            base_free_generation_eos=pairs["free.jsonl"]["base"],
            p_bank_kl_per_position=expected_kl,
        ),
        pairs=pairs,
    )
