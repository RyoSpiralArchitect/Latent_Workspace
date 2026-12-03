"""Re-score the complete archived matched main generations offline; not a gate."""

import argparse
import gzip
import json
import re
import statistics as st
import sys
from collections import Counter, defaultdict

from collect import HERE, ROOT, SOURCE, keep, need, sha

sys.path.insert(0, str(ROOT / "src"))
from latent_workspace import natural_memory as nm  # noqa: E402

PHASE_TERMINAL = "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64"
ROUTES = ("right", "wrong", "latent_empty", "closed", "inline")
# Narrow descriptive English phrases, not an accuracy or semantic-abstention measure.
CUE = re.compile(
    r"\b(not (mention(?:ed)?|provided?|given|specified|stated|found|included|in the passage)|"
    r"(does not|doesn't|doesn’t) (mention|provide|specify|state|contain|give)|"
    r"(cannot|can't|can’t) (be determined|be inferred|determine|tell)|"
    r"no (mention|information)|not enough information|insufficient information)\b",
    re.I,
)


def cls(r):
    return "exact" if r["exact"] else "embedded" if r["contains"] else "no_gold"


def summary(records):
    return {
        "n": len(records),
        "f1": st.mean(r["f1"] for r in records),
        "exact": sum(int(r["exact"]) for r in records),
        "contains": sum(int(r["contains"]) for r in records),
        "embedded": sum(cls(r) == "embedded" for r in records),
        "mean_first_line_words": st.mean(r["answer_words"] for r in records),
        "mean_generated_tokens": st.mean(r["generated_tokens"] for r in records),
        "eos": sum(r["stop_reason"] == "eos" for r in records),
        "cap": sum(r["stop_reason"] == "length" for r in records),
        "empty": sum(r["answer"] == "" for r in records),
        "literal_missing_info_cue": sum(bool(CUE.search(r["answer"])) for r in records),
    }


def per_route(pairs, items):
    a, b = zip(*pairs, strict=True)
    n = len(pairs)
    states = Counter(f"{cls(x)}->{cls(y)}" for x, y in pairs)
    paired = {}
    for field in ("exact", "contains", "f1"):
        paired[field] = {
            "better": sum(y[field] > x[field] for x, y in pairs),
            "worse": sum(y[field] < x[field] for x, y in pairs),
            "equal": sum(y[field] == x[field] for x, y in pairs),
        }
        need(sum(paired[field].values()) == n, "paired score census")
    exact = sum(x["text"] == y["text"] for x, y in pairs)
    norms = sum(
        nm.squad_normalize(x["answer"]) == nm.squad_normalize(y["answer"]) for x, y in pairs
    )
    strict_loss = sum(
        x["contains"] and not y["contains"] and CUE.search(y["answer"]) is not None
        for x, y in pairs
    )
    articles = defaultdict(list)
    for x, y in pairs:
        articles[items[x["id"]]["group"]].append(y["f1"] - x["f1"])
    surface_gold = {
        name: sum(r["answer"] in set(items[r["id"]]["golds"]) for r in model)
        for name, model in (("base", a), ("trained", b))
    }
    need(
        all(
            it["golds"] and all(nm.squad_normalize(g) for g in it["golds"]) for it in items.values()
        ),
        "nonempty normalized gold aliases",
    )
    return {
        "base": summary(a),
        "trained": summary(b),
        "paired": paired,
        "format_state_transitions": {k: states[k] for k in sorted(states)},
        "identical_decoded_text": exact,
        "identical_token_sequence": sum(x["token_ids"] == y["token_ids"] for x, y in pairs),
        "identical_normalized_first_line": norms,
        "literal_surface_gold_first_line": surface_gold,
        "lost_contains_with_trained_cue": strict_loss,
        "article_mean_f1_delta_positive_negative_zero": [
            sum(st.mean(v) > 0 for v in articles.values()),
            sum(st.mean(v) < 0 for v in articles.values()),
            sum(st.mean(v) == 0 for v in articles.values()),
        ],
    }


def records(data):
    return [json.loads(line) for line in data.splitlines()]


def analyze(arm):
    cut = {"A": 4, "B": 8}[arm]
    phase_dir = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
    end = (phase_dir / "FINISHED.json").read_bytes()
    need(sha(end) == PHASE_TERMINAL, "pinned Phase A terminal")
    files = json.loads(end)["files"]
    prepared = (HERE / "PHASE_A_MAIN_INPUTS.json.gz").read_bytes()
    im = json.loads((ROOT / "configs/v26/depth_sweep_20261201/MANIFEST.json").read_bytes())[
        "files"
    ]["INPUTS.json.gz"]
    need(
        len(prepared) == im["bytes"] and sha(prepared) == im["sha256"],
        "canonical frozen prepared bytes",
    )
    data = json.loads(gzip.decompress(prepared))
    items = data["squad"]
    ids = [r["id"] for r in items]
    by_id = dict(zip(ids, items, strict=True))
    need(
        len(by_id) == len(ids) == 1000 and len({r["group"] for r in items}) == 48,
        "fixed full main; article census",
    )
    rfile = (HERE / f"TRANSFER_{arm}.json").read_bytes()
    tr = json.loads(rfile)
    plan = json.loads((ROOT / "configs/v26/PASSAGE_EVAL_01.json").read_bytes())
    need(
        tr["arm"] == f"arm_{arm}"
        and tr["source"] == SOURCE
        and tr["cut"] == cut
        and tr["step"] == 32
        and tr["checkpoint"] == plan["checkpoint_sha256"][f"arm_{arm}"],
        "trained receipt",
    )
    raw = gzip.decompress((HERE / f"MAIN_{arm}.jsonl.gz").read_bytes())
    need(len(raw) == tr["nbytes"] and sha(raw) == tr["sha256"], "trained raw bytes")
    trained = records(raw)
    base = []
    source_hashes = {}
    for role in ("squad_right", "squad_wrong"):
        key = f"{role}/cells.jsonl"
        orig = gzip.decompress((phase_dir / (key + ".gz")).read_bytes())
        need(
            sha(orig) == files[key]["sha256"] and len(orig) == files[key]["bytes"],
            "original raw bytes",
        )
        source_hashes[role] = sha(orig)
        base.extend(records(orig))
    need(len(base) == 17000 and len(trained) == 5000, "full per-stream cell census")

    def index(full):
        output = {}
        for r in full:
            if r["cut"] not in (cut, None):
                continue
            item = by_id[r["id"]]
            route, key = r["route"], (r["id"], r["route"])
            prompt_route = route if route in ("inline", "closed") else "latent"
            mem = (
                item["memory_ids"]
                if route == "right"
                else items[item["wrong"]]["memory_ids"]
                if route == "wrong"
                else []
            )
            need(
                key not in output
                and route in ROUTES
                and r["cut"] == (cut if route in ("right", "wrong") else None),
                "unique matched cell",
            )
            need(
                r["query_tokens"] == len(item["prompts"][prompt_route])
                and r["memory_tokens"] == len(mem)
                and r["own_memory_tokens"] == len(item["memory_ids"]),
                "matched native input lengths",
            )
            need(
                r["seed"] == 20261201
                and r["max_new_tokens"] == 32
                and r["temperature"] == 0
                and r["top_p"] == 1,
                "matching greedy settings",
            )
            need(
                r["answer"] == nm.answer_text(r["text"])
                and r["answer_words"] == len(r["answer"].split()),
                "frozen answer extraction",
            )
            golds = item["golds"]
            need(
                all(
                    fn(r["answer"], golds) == r[k]
                    for k, fn in (
                        ("exact", nm.squad_exact),
                        ("contains", nm.squad_contains),
                        ("f1", nm.squad_f1),
                    )
                ),
                "official first-line scores",
            )
            toks = r["token_ids"]
            stop = r["stop_reason"]
            need(
                0 < len(toks) == r["generated_tokens"] <= 32
                and stop in ("eos", "length")
                and (toks[-1] == 2) == (stop == "eos")
                and 2 not in toks[:-1]
                and (stop == "eos" or len(toks) == 32),
                "EOS/cap/tokens",
            )
            output[key] = r
        need(set(output) == {(i, r) for i in ids for r in ROUTES}, "full matched 5000 keys")
        return output

    b, t = index(base), index(trained)
    result = {r: per_route([(b[i, r], t[i, r]) for i in ids], by_id) for r in ROUTES}
    # Select one concrete pair for each fixed pattern by lowest salted ID hash, never by hand.
    examples = {}
    predicates = {
        "right_embedded_to_exact": (
            "right",
            lambda x, y: cls(x) == "embedded" and cls(y) == "exact",
        ),
        "right_no_gold_to_exact": ("right", lambda x, y: cls(x) == "no_gold" and cls(y) == "exact"),
        "right_exact_to_no_gold": ("right", lambda x, y: cls(x) == "exact" and cls(y) == "no_gold"),
        "right_new_loss_of_containment": (
            "right",
            lambda x, y: x["contains"] and not y["contains"],
        ),
        "wrong_new_literal_missing_info_cue": (
            "wrong",
            lambda x, y: not CUE.search(x["answer"]) and CUE.search(y["answer"]),
        ),
    }
    for name, (route, fn) in predicates.items():
        qualifying = [i for i in ids if fn(b[i, route], t[i, route])]
        pick = (
            min(qualifying, key=lambda i: sha(("v26-generation-delta-example-v1:" + i).encode()))
            if qualifying
            else None
        )
        examples[name] = {"n": len(qualifying), "selection": pick}
        if pick:
            examples[name].update(
                article=by_id[pick]["group"],
                golds=by_id[pick]["golds"],
                base=b[pick, route]["text"],
                trained=t[pick, route]["text"],
                base_stop=b[pick, route]["stop_reason"],
                trained_stop=t[pick, route]["stop_reason"],
            )

    def delta(r, k):
        return result[r]["trained"][k] - result[r]["base"][k]

    return dict(
        status="CLOSED_MAIN_SQUAD_ONLY_DESCRIPTIVE_NOT_G0",
        cut=cut,
        n=1000,
        articles=48,
        main_generations_per_model=5000,
        original_main_input_sha256=sha(prepared),
        base_sha256=source_hashes,
        trained_uncompressed_sha256=sha(raw),
        routes=result,
        contrast_deltas={
            anchor: {k: delta("right", k) - delta(anchor, k) for k in ("exact", "f1", "contains")}
            for anchor in ("wrong", "latent_empty", "closed", "inline")
        },
        literals=examples,
    )


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("arm", choices=("A", "B"))
    arg.add_argument("--record", action="store_true")
    ns = arg.parse_args()
    res = analyze(ns.arm)
    body = (json.dumps(res, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode()
    if ns.record:
        keep(HERE / f"RESULT_{ns.arm}.json", body)
    else:
        need((HERE / f"RESULT_{ns.arm}.json").read_bytes() == body, "offline replay")
    print(res["status"], ns.arm, res["main_generations_per_model"], sha(body))
