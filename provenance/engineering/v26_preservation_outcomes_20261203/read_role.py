"""Offline single-role interim report. Never score a live prefix or run a model."""

import argparse
import gzip
import json
import math
import re
import sys
from collections import Counter
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import assemble_v26_readout as bound  # noqa: E402
import run_v26_preservation_stage as stage  # noqa: E402

SOURCE = "0a1ae6cc3d50de08c039a658f41ad4c83e0d7748"
assertion = stage.ex.require
PANELS = {
    "comparison": {
        "mmlu.jsonl": (("id",), 570, "correct"),
        "worlds.jsonl": (("id", "route"), 192, "exact_match"),
        "free.jsonl": (("id", "seed"), 24, "eos"),
    },
    "mmlu_pro": {
        "direct.jsonl": (("id",), 280, "correct"),
        "reasoning.jsonl": (("id",), 28, "correct"),
    },
}


def join(a, b, keys, n):
    def index(rows):
        ret = {tuple(x[k] for k in keys): x for x in rows}
        assertion(len(rows) == len(ret) == n, "incomplete or duplicate paired population")
        return ret

    lhs, rhs = index(a), index(b)
    assertion(lhs.keys() == rhs.keys(), "unequal matched keys")
    return [(k, lhs[k], rhs[k]) for k in sorted(lhs)]


def stable(a, b, fields):
    assertion(all(k in a and k in b and a[k] == b[k] for k in fields), "different input/policy")


def paired_artifact(a, b, dataset, definition):
    keys, n, metric = definition
    pairs = join(a, b, keys, n)
    score = (lambda x: x["stop_reason"] == "eos") if metric == "eos" else (lambda x: x[metric])
    totals = stage.pre.paired_summary(a, b, keys, n, score=score)
    literal = []
    generated = dataset in ("free.jsonl", "worlds.jsonl", "reasoning.jsonl")
    fixed = {
        "free.jsonl": ("prompt", "category"),
        "worlds.jsonl": ("family", "group_id", "side", "mode", "split", "target", "aliases"),
        "reasoning.jsonl": ("category", "prompt_tokens", "target"),
        "direct.jsonl": ("category", "prompt_tokens", "target", "option_count"),
        "mmlu.jsonl": ("subject", "prompt_tokens", "target"),
    }[dataset]
    for k, x, y in pairs:
        stable(x, y, fixed)
        if not generated:
            continue
        stable(x, y, ("seed", "top_p", "temperature", "max_new_tokens"))
        fields = ("text", "token_ids", "generated_tokens", "stop_reason")
        extras = {
            "free.jsonl": (),
            "worlds.jsonl": ("exact_match",),
            "reasoning.jsonl": ("parsed", "prediction", "correct", "completed_correct"),
        }[dataset]
        for r in (x, y):
            assertion(
                type(r["text"]) is str
                and len(r["token_ids"]) == r["generated_tokens"]
                and r["stop_reason"] in ("eos", "length"),
                "source generation fields",
            )
        literal.append(
            dict(
                panel=dataset,
                matched_key=k,
                context={z: x[z] for z in (*fixed, "seed")},
                base={z: x[z] for z in fields + extras},
                trained={z: y[z] for z in fields + extras},
            )
        )
    result = {"metric": metric, "paired": totals}
    if generated:
        result["literals"] = {
            "same_text": sum(r["base"]["text"] == r["trained"]["text"] for r in literal),
            "same_token_ids": sum(
                r["base"]["token_ids"] == r["trained"]["token_ids"] for r in literal
            ),
            "base_generated_tokens": sum(r["base"]["generated_tokens"] for r in literal),
            "trained_generated_tokens": sum(r["trained"]["generated_tokens"] for r in literal),
            "stop_pairs": dict(
                Counter(
                    r["base"]["stop_reason"] + " -> " + r["trained"]["stop_reason"] for r in literal
                )
            ),
        }
    return result, literal


def audit_role(get, arm):
    layer = json.loads(get("LAYER_CHANGES.json"))
    bank = json.loads(get("P_BANK.json"))
    ddev = get("DDEV_FINAL.json")
    source = json.loads(get("DDEV_SOURCE.json"))
    expected = {f"block_{i:02d}" for i in range(32)} | {
        "model.embed_tokens.weight",
        "model.norm.weight",
        "lm_head.weight",
    }
    assertion(
        set(layer["groups"]) == expected
        and layer["original"] == stage.pre.ORIGINAL
        and layer["final"] == stage.pre.NATIVE[arm],
        "native layer identities",
    )
    assertion(
        len(bank["rows"]) == len({r["key"] for r in bank["rows"]}) == 89
        and sum(r["positions"] for r in bank["rows"]) == bank["positions"] == 18727
        and math.fsum(r["kl_sum"] for r in bank["rows"]) / 18727 == bank["p_bank_kl_per_position"],
        "P bank replay",
    )
    archive = json.loads(
        gzip.decompress(
            bound.checked_file(
                bound.CAPTURE, "2e1b549fe0b54656710d0a027d764c99dac0cace19b112979614b47b7f2655a5"
            )
        )
    )
    assertion(
        source["reused"] is True
        and sha256(ddev).hexdigest() == source["sha256"]
        and source["checkpoint"] == bound.WEIGHTS[arm]
        and archive[f"raw/arm_{arm}/DDEV_STEP32.json"].encode() == ddev,
        "exact archived D-dev",
    )
    return dict(
        group_count=35,
        p_rows=89,
        positions=18727,
        p_kl=bank["p_bank_kl_per_position"],
        ddev="same final as training (not independent)",
        interpretation=layer["interpretation"],
    )


def report(folder, role, role_pin, primary_pin):
    assertion(role in stage.ROLES and folder.name == role, "known role and exact directory")
    assertion(re.fullmatch("[0-9a-f]{64}", primary_pin), "independently pinned primary")
    panel, arm = role.rsplit("_", 1)
    end = json.loads(bound.checked_file(folder / "FINISHED.json", role_pin))

    def get(name):
        return bound.bound(folder, end, name)

    start = json.loads(get("STARTED.json"))
    chain = json.loads(get("PRIMARY_CHAIN.json"))
    identity = json.loads(get("WEIGHT_IDENTITY.json"))
    restore = json.loads(get("RESTORE.json"))
    assertion(
        end["role"] == start["role"] == role
        and start["seal"]["source_commit"] == SOURCE
        and start["plan"] == stage.ex.read(ROOT / stage.PLAN)
        and end["status"] == stage.STATUS[role]
        and end["native_weight_updates"] == 0
        and end["new_sequences"] == stage.COUNTS[role],
        "completed sealed role",
    )
    assertion(
        chain["primary_terminal_sha256"] == primary_pin
        and chain["primary_source_commit"] == stage.PRIMARY_SOURCE
        and chain["primary_plan_sha256"] == stage.PRIMARY_PLAN
        and chain["primary_seal_sha256"] == stage.PRIMARY_SEAL
        and chain["training_raw_terminal_sha256"] == stage.primary.HASHES["raw/FINISHED.json"]
        and chain["training_terminal_sha256"] == bound.TRAIN,
        "same primary and training",
    )
    assertion(
        restore["exact"]
        and restore["checkpoint"]["sha256"] == bound.WEIGHTS[arm]
        and restore["checkpoint"]["completed_steps"] == 32
        and restore["arm"] == "arm_" + arm
        and restore["cut"] == stage.pre.CUT[arm]
        and identity == dict(before=stage.pre.NATIVE[arm], after=stage.pre.NATIVE[arm], equal=True),
        "immutable restored native identity",
    )
    summary = dict(
        scope="CLOSED_SINGLE_ROLE_NOT_G0_OR_GENERAL_QUALITY",
        role=role,
        role_terminal_sha256=role_pin,
        primary_terminal_sha256=primary_pin,
    )
    if panel == "audit":
        return {**summary, "audit": audit_role(get, arm)}, []
    baseline = stage.pre.BASE[panel]
    prev = json.loads(bound.checked_file(baseline / "FINISHED.json", stage.BASE_ENDS[panel]))
    assertion(
        get("INPUT_MANIFEST.json") == bound.bound(baseline, prev, "INPUT_MANIFEST.json"),
        "identical input manifest bytes",
    )
    outputs = {}
    literals = []
    panels = {}
    for name, definition in PANELS[panel].items():
        a, b = bound.rows(bound.bound(baseline, prev, name)), bound.rows(get(name))
        panels[name] = (a, b)
        outputs[name], rows = paired_artifact(a, b, name, definition)
        literals.extend(rows)
    if panel == "mmlu_pro":
        on_subset = {}
        for j, which in enumerate(("base", "trained")):
            direct = {r["id"]: r for r in panels["direct.jsonl"][j]}
            reasoning = panels["reasoning.jsonl"][j]
            assertion(
                all(direct[r["id"]]["target"] == r["target"] for r in reasoning),
                "aligned reasoning subset",
            )
            pairs = Counter((direct[r["id"]]["correct"], r["correct"]) for r in reasoning)
            on_subset[which] = {
                "items": len(reasoning),
                "both_correct": pairs[True, True],
                "direct_only": pairs[True, False],
                "reasoning_only": pairs[False, True],
                "both_wrong": pairs[False, False],
                "unparsed": sum(not r["parsed"] for r in reasoning),
                "reasoning_eos_and_correct": sum(r["completed_correct"] for r in reasoning),
            }
        summary["matched_28_direct_vs_reasoning"] = on_subset
    summary.update(base_terminal_sha256=stage.BASE_ENDS[panel], outputs=outputs)
    return summary, literals


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("role", choices=stage.ROLES)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--role-sha256", required=True)
    cli.add_argument("--primary-sha256", required=True)
    cli.add_argument("--out", type=Path, required=True)
    ns = cli.parse_args()
    result, rows = report(ns.folder, ns.role, ns.role_sha256, ns.primary_sha256)
    ns.out.mkdir(parents=True, exist_ok=False)
    if rows:
        with (ns.out / "LITERAL_PAIRS.jsonl").open("x") as f:
            for r in rows:
                f.write(stage.ex.canonical(r) + "\n")
    stage.ex.write_new(ns.out / "REPORT.json", result)
    print(ns.role, "verified", len(rows), "literal pairs")
