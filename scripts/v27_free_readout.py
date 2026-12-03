"""Paired development free generation. Called by an external sealed role, never dispatches."""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1]
if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "src"))
from latent_workspace import execution as ex  # noqa: E402
from latent_workspace import native_evaluation as ev  # noqa: E402

PLAN = "configs/v27/free_generation_01.json"
CORPUS_SHA256 = "7184de5e4e8610f1456bed936bf5e775c1afe611804a923db9772b39ca50fc94"
PLANNED_SEQUENCES = {"base": 328, "arm_A": 248, "arm_B": 248}
CUTS = {"base": (4, 8), "arm_A": (4,), "arm_B": (8,)}
LABEL = re.compile(r"^\s*(yes|no|unknown)\b", re.I)
NUMBER = re.compile(r"^\s*(\d+)(?=\s|[.,:;)](?:\s|$)|$)")


def load_plan():
    p = ROOT / PLAN
    ex.require(ex.digest(p) == CORPUS_SHA256, "frozen authored free-generation plan")
    config = ex.read(p)
    validate(config)
    return config


def validate(p=None):
    if p is None:
        load_plan()
        return
    ex.require(p["schema"] == "v27-free-dev-01", "free panel schema")
    ex.require(
        p["seeds"] == [173, 809, 2027] and (p["temperature"], p["top_p"]) == (0.7, 0.9),
        "sampling policy",
    )
    ex.require((p["ordinary_cap"], p["fact_cap"]) == (112, 40), "token caps")
    ordinary, facts = p["ordinary"], p["facts"]
    ex.require(
        Counter(r[1] for r in ordinary)
        == {k: 6 for k in ("writing", "reasoning", "instruction", "explanation")},
        "ordinary categories",
    )
    ex.require(
        len({r[2] for r in ordinary}) == 24
        and all(len(r) == (4 if r[1] == "reasoning" else 3) for r in ordinary),
        "ordinary prompt units",
    )
    ex.require(
        len(facts) == 8 and sum(r["positive_first"] for r in facts) == 4, "balanced signed order"
    )
    ex.require(len({r[0] for r in ordinary} | {r["id"] for r in facts}) == 32, "unique source IDs")
    for r in facts:
        ex.require(
            len(r["yes"]) == len(r["no"]) == 2
            and len(set(r["yes"] + r["no"] + [r["neutral"]])) == 5,
            "genuine variants",
        )
        ex.require(
            r["question"].endswith("?") and type(r["positive_first"]) is bool, "source question"
        )


def key(r):
    """The matched stochastic unit, including cut only where memory really enters."""
    return (r["id"], r["kind"], r["variant"], r["route"], r["cut"], r["seed"])


def specs(p, role):
    ex.require(role in CUTS, "known role")
    cuts, seeds = CUTS[role], p["seeds"]
    for id_, family, text, *target in p["ordinary"]:
        for seed in seeds:
            yield dict(
                id=id_,
                kind=family,
                variant="ordinary",
                route="direct",
                cut=None,
                seed=seed,
                prompt=text,
                memory="",
                gold=target[0] if target else None,
                cap=p["ordinary_cap"],
            )
    for r in p["facts"]:
        choices = ("yes", "no") if r["positive_first"] else ("no", "yes")
        cases = [(f"{s}_{j}", r[s][j], s.title()) for s in choices for j in (0, 1)]
        cases.append(("neutral", r["neutral"], "Unknown"))
        cases.append(("empty", "", "Unknown"))
        for variant, passage, gold in cases:
            for route in ("empty",) if variant == "empty" else ("inline", "workspace"):
                prompt = p["fact_instruction"]
                if route == "inline":
                    prompt += "\n\nRecord: " + passage
                prompt += "\n\nQuestion: " + r["question"]
                for cut in cuts if route == "workspace" else (None,):
                    for seed in seeds[:2]:
                        yield dict(
                            id=r["id"],
                            kind="fact",
                            variant=variant,
                            route=route,
                            cut=cut,
                            seed=seed,
                            prompt=prompt,
                            memory=("Record: " + passage) if cut else "",
                            gold=gold,
                            cap=p["fact_cap"],
                        )


def ids(tokenizer, r):
    query = ev.encode_chat(tokenizer, r["prompt"])
    mem = list(tokenizer.encode(r["memory"], add_special_tokens=False)) if r["memory"] else []
    ex.require(
        len(query) <= 256 and len(mem) <= 128 and bool(mem) == (r["route"] == "workspace"),
        "input bounds and isolation, no truncation",
    )
    ex.require(all(type(i) is int and i >= 0 for i in mem), "memory tokens")
    return query, mem


def score(r, text):
    """Strict starting label or integer. Off-format is retained, never repaired."""
    if r["kind"] not in ("reasoning", "fact"):
        return {"parsed": None, "correct": None}
    m = (LABEL if r["kind"] == "fact" else NUMBER).match(text)
    label = (m[1].title() if r["kind"] == "fact" else m[1]) if m else None
    return {"parsed": label, "correct": label == r["gold"]}


def run(graph, tokenizer, guard, output, role):
    """Caller establishes source custody, before/after model hashes and qualified admission."""
    import run_v22_comparison as historical
    import run_v26_depth_sweep as sweep
    import v23_generation_cache as cache

    p, output = load_plan(), Path(output)
    ex.require(output.is_dir() and not any(output.iterdir()), "fresh pre-created free subdirectory")
    ex.require(role in CUTS and graph.cut == (8 if role == "arm_B" else 4), "correct primary cut")
    ex.require(
        not graph.model.training and not any(t.requires_grad for t in graph.model.parameters()),
        "inference-only role",
    )
    ex.require(tokenizer.eos_token_id == 2, "pinned EOS")
    graphs = sweep.graphs(graph, cuts=CUTS[role])
    observed, total = set(), 0
    counts = Counter()
    with (output / "free.jsonl").open("x") as fp, (output / "allocator.jsonl").open("x") as journal:
        for r in specs(p, role):
            k = key(r)
            ex.require(k not in observed, "no repeated generation unit")
            query, memory = ids(tokenizer, r)
            guard(f"free:{r['id']}:{len(observed)}")
            answer = cache.generate(
                graphs[r["cut"] or graph.cut],
                query,
                memory,
                seed=r["seed"],
                temperature=p["temperature"],
                top_p=p["top_p"],
                cap=r["cap"],
                eos=tokenizer.eos_token_id,
                guard=guard,
                journal=journal,
            )
            tokens = answer["token_ids"]
            text = tokenizer.decode(
                tokens, skip_special_tokens=True, clean_up_tokenization_spaces=False
            )
            row = dict(
                r, role=role, query_ids=query, memory_ids=memory, text=text, **score(r, text)
            )
            row.update(answer)
            historical.append(fp, row)
            observed.add(k)
            total += len(tokens)
            counts[answer["stop_reason"]] += 1
    n = len(observed)
    ex.require(n == PLANNED_SEQUENCES[role], "full sequence budget")
    result = dict(
        schema="v27-free-complete-01",
        role=role,
        corpus_sha256=CORPUS_SHA256,
        num_sequences=n,
        new_sequences=n,
        generated_tokens=total,
        stop_counts=dict(counts),
        sha256=ex.digest(output / "free.jsonl"),
    )
    ex.write_new(output / "FREE.json", result)
    return result


def observed(folder, role, p):
    folder = Path(folder)
    terminal = ex.read(folder / "FREE.json")
    raw = folder / "free.jsonl"
    ex.require(
        terminal["schema"] == "v27-free-complete-01"
        and terminal["role"] == role
        and terminal["corpus_sha256"] == CORPUS_SHA256
        and ex.digest(raw) == terminal["sha256"],
        "closed pair input",
    )
    rows = {}
    with raw.open() as f:
        for spec, line in zip(specs(p, role), f, strict=True):
            r = json.loads(line)
            ex.require(
                r["role"] == role and all(r[k] == v for k, v in spec.items()),
                "exact planned row in order",
            )
            ex.require(
                {k: r[k] for k in ("parsed", "correct")} == score(spec, r["text"]), "score replay"
            )
            ex.require(
                r["stop_reason"] in ("length", "eos")
                and r["temperature"] == p["temperature"]
                and r["top_p"] == p["top_p"],
                "sampling replay",
            )
            tokens = r["token_ids"]
            ex.require(
                0 < len(tokens) == r["generated_tokens"] <= r["cap"] == r["max_new_tokens"]
                and ((tokens[-1] == 2) == (r["stop_reason"] == "eos"))
                and (r["stop_reason"] == "eos" or len(tokens) == r["cap"])
                and 2 not in tokens[:-1],
                "output token receipt",
            )
            ex.require(key(r) not in rows, "unique observed unit")
            rows[key(r)] = r
    ex.require(
        len(rows)
        == terminal["new_sequences"]
        == terminal["num_sequences"]
        == PLANNED_SEQUENCES[role]
        and sum(r["generated_tokens"] for r in rows.values()) == terminal["generated_tokens"]
        and Counter(r["stop_reason"] for r in rows.values()) == terminal["stop_counts"],
        "verified census",
    )
    return rows


def profile(pairs):
    def paired(n, field):
        return [int(r[n][field]) for r in pairs]

    base_len, ft_len = (paired(n, "generated_tokens") for n in (0, 1))
    scorable = [(a, b) for a, b in pairs if a["correct"] is not None]
    return dict(
        sequences=len(pairs),
        source_ids=len({a["id"] for a, b in pairs}),
        text_changed=sum(a["text"] != b["text"] for a, b in pairs),
        tokens_changed=sum(a["token_ids"] != b["token_ids"] for a, b in pairs),
        median_generated_tokens=dict(base=median(base_len), ft=median(ft_len)),
        mean_paired_token_delta=mean(b - a for a, b in zip(base_len, ft_len, strict=True)),
        eos=dict(
            base=sum(a["stop_reason"] == "eos" for a, b in pairs),
            ft=sum(b["stop_reason"] == "eos" for a, b in pairs),
        ),
        scored=len(scorable),
        repairs=sum(not a["correct"] and b["correct"] for a, b in scorable),
        losses=sum(a["correct"] and not b["correct"] for a, b in scorable),
        base_correct=sum(a["correct"] for a, b in scorable),
        ft_correct=sum(b["correct"] for a, b in scorable),
        unparsed=dict(
            base=sum(a["parsed"] is None for a, b in scorable),
            ft=sum(b["parsed"] is None for a, b in scorable),
        ),
    )


def fact_profile(rows):
    ix = {(r["id"], r["route"], r["seed"], r["variant"]): r for r in rows if r["kind"] == "fact"}
    out = {}
    for route in ("inline", "workspace"):
        groups = sorted({(i, s) for i, rt, s, v in ix if rt == route})
        fact_tracking, stable, neutral, empty = [], [], Counter(), Counter()
        by_source = {}
        for i, s in groups:

            def get(v, rt=route, i=i, s=s):
                return ix[i, rt, s, v]

            tr = [get(f"yes_{w}")["correct"] and get(f"no_{w}")["correct"] for w in (0, 1)]
            st = [get(f"{g}_0")["correct"] and get(f"{g}_1")["correct"] for g in ("yes", "no")]
            fact_tracking.extend(tr)
            stable.extend(st)
            neutral[get("neutral")["parsed"] or "unparsed"] += 1
            empty[get("empty", "empty")["parsed"] or "unparsed"] += 1
            src = by_source.setdefault(i, {"tracking_correct": 0, "stable_correct": 0, "units": 0})
            src["tracking_correct"] += sum(tr)
            src["stable_correct"] += sum(st)
            src["units"] += len(tr)
        out[route] = dict(
            source_families=len(by_source),
            paired_wording_seed_units=len(fact_tracking),
            both_opposite_facts_correct=sum(fact_tracking),
            both_paraphrases_correct=sum(stable),
            neutral=dict(neutral),
            empty=dict(empty),
            per_source=by_source,
        )
    return out


def compare(base_dir, arm_dir, role):
    """Replay completed free units (not a release or inference-stage terminal)."""
    ex.require(role in ("arm_A", "arm_B"), "trained comparison role")
    p = load_plan()
    base, arm = observed(base_dir, "base", p), observed(arm_dir, role, p)
    pairs = [(base[k], b) for k, b in arm.items()]
    ex.require(
        all(
            a["query_ids"] == b["query_ids"] and a["memory_ids"] == b["memory_ids"]
            for a, b in pairs
        ),
        "same actual inputs, own-cut base",
    )
    out = dict(role=role, same_cut=CUTS[role][0], paired=profile(pairs), groups={})
    for family in ("fact", "reasoning", "writing", "instruction", "explanation"):
        subset = [(a, b) for a, b in pairs if a["kind"] == family]
        out["groups"][family] = profile(subset)
    out["fact"] = {
        k: fact_profile([pair[j] for pair in pairs]) for j, k in enumerate(("base", "ft"))
    }
    return out, pairs


def write_comparison(base_dir, arm_dir, role, out):
    """Full literal crosswalk for human reading, no judge and no cherry-picking."""
    result, pairs = compare(base_dir, arm_dir, role)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    with (out / "all_pairs.jsonl").open("x") as f:
        for a, b in pairs:
            record = dict(
                unit=list(key(a)),
                prompt=a["prompt"],
                memory=a["memory"],
                gold=a["gold"],
                base_text=a["text"],
                ft_text=b["text"],
                base_stop=a["stop_reason"],
                ft_stop=b["stop_reason"],
            )
            f.write(ex.canonical(record) + "\n")
    result["literal_pairs_sha256"] = ex.digest(out / "all_pairs.jsonl")
    # Fixed before observation; never filter this sheet on disagreement, quality or EOS.
    sheet = [
        (a, b)
        for a, b in pairs
        if a["seed"] == 173
        and (
            a["kind"] != "fact"
            or (a["route"] == "workspace" and a["variant"] in ("yes_0", "no_0", "neutral"))
        )
    ]
    ex.require(len(sheet) == 48, "unselected reading panel")
    with (out / "READING.txt").open("x") as f:
        f.write("V27 development reading sheet — 48 fixed pairs; not blinded or judged.\n")
        for a, b in sheet:
            f.write(
                f"\n===== {a['id']} | {a['kind']} | {a['variant']} | "
                f"{a['route']} | seed {a['seed']} =====\n"
            )
            f.write("QUESTION\n" + a["prompt"] + "\n")
            if a["memory"]:
                f.write("WORKSPACE\n" + a["memory"] + "\n")
            f.write(f"BASE ({a['stop_reason']})\n" + a["text"] + "\n")
            f.write(f"{role} ({b['stop_reason']})\n" + b["text"] + "\n")
    result["reading_sheet_sha256"] = ex.digest(out / "READING.txt")
    result["reading_sheet_pairs"] = len(sheet)
    ex.write_new(out / "COMPARISON.json", result)
    return result


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(
        description="Offline comparison of closed free-generation units only; no model load."
    )
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--arm", type=Path, required=True)
    parser.add_argument("--role", choices=("arm_A", "arm_B"), required=True)
    parser.add_argument("--out", type=Path, required=True)
    a = parser.parse_args()
    print(ex.canonical(write_comparison(a.base, a.arm, a.role, a.out)))
