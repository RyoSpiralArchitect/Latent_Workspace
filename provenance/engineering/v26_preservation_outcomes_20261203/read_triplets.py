"""Make a source-masked human reading sheet from two locally closed, pinned comparison roles."""

import argparse
import re
from collections import Counter
from itertools import permutations, product
from pathlib import Path
from statistics import median

import read_role as r

SOURCES = ("original", "A", "B")
SLOTS = ("I", "II", "III")
SEEDS = (2026102101, 2026102102)
CATEGORIES = ("code", "reasoning", "writing")
STOP = ("eos", "length")


def ordinary(pairs_a, pairs_b):
    """Only canonical reader outputs; match on prompt ID and seed, never rank by outcome."""

    def indexed(rows):
        return [
            dict(id=p["matched_key"][0], seed=p["matched_key"][1], pair=p)
            for p in rows
            if p["panel"] == "free.jsonl"
        ]

    triplets = {}
    for key, a, b in r.join(indexed(pairs_a), indexed(pairs_b), ("id", "seed"), 24):
        x, y = a["pair"], b["pair"]
        r.assertion(x["context"] == y["context"] and x["base"] == y["base"], "different original")
        replies = dict(original=x["base"], A=x["trained"], B=y["trained"])
        r.assertion(
            all(
                0 <= v["generated_tokens"] <= 256
                and (v["stop_reason"] != "length" or v["generated_tokens"] == 256)
                for v in replies.values()
            ),
            "historical ordinary-generation cap",
        )
        triplets[key] = (x["context"], replies)
    prompt_ids = {i for i, _ in triplets}
    r.assertion(
        len(prompt_ids) == 12 and set(triplets) == set(product(prompt_ids, SEEDS)),
        "all twelve prompts on both common seeds",
    )
    by_category = Counter()
    for i in prompt_ids:
        contexts = [triplets[i, seed][0] for seed in SEEDS]
        r.stable(*contexts, ("category", "prompt"))
        by_category[contexts[0]["category"]] += 1
    r.assertion(by_category == {c: 4 for c in CATEGORIES}, "four prompts in each category")
    return triplets


def fence(value):
    """Always delimit literal output, even when an answer itself contains Markdown fences."""
    delim = "`" * max(3, 1 + max(map(len, re.findall(r"`+", value)), default=0))
    return delim + "\n" + value + "\n" + delim


def reading_sheet(triplets):
    # The schedule depends only on the matched IDs and seeds, not on answer text or stop states.
    orders = tuple(permutations(SOURCES))
    order_map = {
        k: orders[i % len(orders)] for i, k in enumerate(sorted(triplets, key=r.stage.ex.plan_hash))
    }
    key = []
    sheet = [
        "# Ordinary generations: a source-masked reading sheet",
        "All 12 prompts appear at both registered seeds (24 triplets; 72 verbatim replies). "
        "The three positions vary by triplet. No response, including a capped response, was "
        "selected or excluded for its contents. Read each reply against its prompt. "
        "This sheet contains no ratings, stopping labels, or model assignments.",
    ]
    for i, seed in sorted(triplets):
        ctx, outputs = triplets[i, seed]
        labels = dict(zip(SLOTS, order_map[i, seed], strict=True))
        key.append(dict(id=i, seed=seed, slots=labels))
        sheet.extend([f"## {i} · seed {seed}", fence(ctx["prompt"])])
        for slot, source in labels.items():
            sheet.extend([f"### Reply {slot}", fence(outputs[source]["text"])])
    return "\n\n".join(sheet) + "\n", key


def descriptions(triplets):
    table = {}
    for cat in CATEGORIES:
        rows = [answers for ctx, answers in triplets.values() if ctx["category"] == cat]
        lengths = {}
        transitions = {}
        for src in SOURCES:
            lens = [x[src]["generated_tokens"] for x in rows]
            lengths[src] = dict(total=sum(lens), median=median(lens), min=min(lens), max=max(lens))
        for x, y in (("original", "A"), ("original", "B"), ("A", "B")):
            counts = Counter((row[x]["stop_reason"], row[y]["stop_reason"]) for row in rows)
            transitions[f"{x} -> {y}"] = {
                f"{u} -> {v}": counts[u, v] for u, v in product(STOP, repeat=2)
            }
        table[cat] = dict(
            prompt_seed_pairs=len(rows), generated_tokens=lengths, stop_transitions=transitions
        )
    return table


def panel_accounting(report, pairs):
    # Copy canonical pooled summaries; stratify on route using the same exact-match scorer.
    pooled = report["outputs"]
    routes = {}
    targets = {}
    for route in ("inline", "latent"):
        rows = [p for p in pairs if p["panel"] == "worlds.jsonl" and p["matched_key"][1] == route]
        targets[route] = {p["matched_key"][0]: p["context"]["target"] for p in rows}
        sides = [
            [dict(id=p["matched_key"][0], target=p["context"]["target"], **p[s]) for p in rows]
            for s in ("base", "trained")
        ]
        routes[route] = r.stage.pre.paired_summary(
            *sides, ("id",), 96, score=lambda row: row["exact_match"]
        )
    r.assertion(targets["inline"] == targets["latent"], "same world questions on both routes")
    r.assertion(
        all(
            sum(v[k] for v in routes.values()) == n
            for k, n in pooled["worlds.jsonl"]["paired"].items()
        ),
        "world routes reconcile to canonical pooled counts",
    )
    return dict(
        mmlu_direct=pooled["mmlu.jsonl"]["paired"],
        world_by_route=routes,
        world_pooled=pooled["worlds.jsonl"]["paired"],
        ordinary_pooled=pooled["free.jsonl"],
    )


def build(raw_a, raw_b, role_a_sha256, role_b_sha256, primary_sha256, out):
    # Every selected byte is checked by the same reader as the individual closed-role reports.
    # No local REPORT.json, literal extract, parent-stage claim or live stream is trusted instead.
    verified = [
        r.report(folder, f"comparison_{arm}", pin, primary_sha256)
        for folder, arm, pin in ((raw_a, "A", role_a_sha256), (raw_b, "B", role_b_sha256))
    ]
    (a, pairs_a), (b, pairs_b) = verified
    r.stable(a, b, ("base_terminal_sha256", "primary_terminal_sha256"))
    triplets = ordinary(pairs_a, pairs_b)
    sheet, key = reading_sheet(triplets)
    desc = dict(
        scope="CLOSED_COMPARISON_ROLES_ONLY_NOT_G0_OR_HUMAN_QUALITY",
        original_terminal_sha256=a["base_terminal_sha256"],
        primary_terminal_sha256=primary_sha256,
        comparison_terminal_sha256=dict(A=role_a_sha256, B=role_b_sha256),
        prompts=12,
        prompt_seed_pairs=len(triplets),
        replies=3 * len(triplets),
        seeds=SEEDS,
        interpretation=(
            "Each category has 4 prompts x 2 seeds. Length is generated tokens; 'length' is "
            "a stop at the fixed token cap and 'eos' is an EOS stop. Neither measures quality. "
            "On scored panels, gained = original wrong / arm correct; lost = original correct / "
            "arm wrong. Net loss = lost - gained. The two routes share the same 96 world items. "
            "No reader ratings were collected; no depth or quality verdict."
        ),
        ordinary_by_category=descriptions(triplets),
        panels={rep["role"][-1]: panel_accounting(rep, pairs) for rep, pairs in verified},
    )
    out.mkdir(parents=True, exist_ok=False)
    (out / "READING_SHEET.md").write_bytes(sheet.encode("utf-8"))
    r.stage.ex.write_new(out / "READING_KEY.json", key)
    r.stage.ex.write_new(out / "DESCRIPTIVE.json", desc)
    r.stage.ex.write_new(out / "MANIFEST.json", r.stage.ex.manifest(out))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("raw_a", type=Path, help="Verified copy of raw/comparison_A (not a report)")
    cli.add_argument("raw_b", type=Path, help="Verified copy of raw/comparison_B (not a report)")
    cli.add_argument("--role-a-sha256", required=True, help="Canonical host's A FINISHED.json pin")
    cli.add_argument("--role-b-sha256", required=True, help="Canonical host's B FINISHED.json pin")
    cli.add_argument("--primary-sha256", required=True, help="Pinned common primary raw terminal")
    cli.add_argument("--out", type=Path, required=True, help="New, exclusive output directory")
    args = cli.parse_args()
    build(**vars(args))
    print("Verified both closed roles; 24 source-masked triplets (72 replies):", args.out)
