"""Article-cluster projection of the fixed V26 SQuAD statistics; no joint gate."""

import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "src"))
from latent_workspace import depth_decision as dd  # noqa: E402
from latent_workspace import natural_memory as nm  # noqa: E402
from latent_workspace import phase_b_evidence as pe  # noqa: E402

SAVED = HERE.parent / "v26_generation_delta_20261203"
ORIGINAL = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
CRITERION = ROOT / "configs/v26/PHASE_B_CRITERION_01.json"
CUT = {"A": 4, "B": 8}
WEIGHT = {
    "A": "f532bb4a3ebd951c7fdc3d956d70c6c83605cab99a1e0c0857565285b7879841",
    "B": "e712bbb970de625a5451699f91a6bbedcf3a7550ba5e42a2b71e4ba9c3a8e34a",
}
SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"
TERM = "433d1f3a6710ff7c453cee1e98d32d70a4fa01f267326b3ecbe540b906911c64"
INPUTS = "1d3ed93ba5ca1cca7ffd2af3a633e9af314d4d009670e6ace53570fc659ee30f"
RULE = "6db9dd93a7738ddcf6fbae45ebbd1bd367a1f8d68fd3ff9480db45c9648f4202"
# Content at the sealed readout source; reject later statistic or scoring changes.
CODE = {
    "depth_decision": "67b75c581fc6ce4200884e37aea9302a27a172f631b1554afb37b49904397d3e",
    "phase_b_evidence": "ba9006c4f5263a3e714682cbc081aa33da1fdbbd0b90469069527d943da8d98f",
    "natural_memory": "6e27b366afd8ce9afc720e29a57f4aee2549fdd7827a93acaf2208132098aef7",
}


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def bound(raw, digest, size=None):
    check(sha(raw) == digest and (size is None or size == len(raw)), "size/SHA mismatch")
    return raw


def payload(path):
    return gzip.decompress(path.read_bytes())


def from_raw(raw):
    return [json.loads(line) for line in raw.splitlines()]


def diff(x, y):
    return [a - b for a, b in zip(x, y, strict=True)]


def run(arms):
    check(arms in ("A", "AB"), "known role set")
    for stem, digest in CODE.items():
        bound((ROOT / "src" / "latent_workspace" / f"{stem}.py").read_bytes(), digest)
    p = json.loads(bound(CRITERION.read_bytes(), RULE))
    e = json.loads(bound((ORIGINAL / "FINISHED.json").read_bytes(), TERM))["files"]
    items = json.loads(
        gzip.decompress(bound((SAVED / "PHASE_A_MAIN_INPUTS.json.gz").read_bytes(), INPUTS))
    )["squad"]
    ids = [i["id"] for i in items]
    groups = pe.clusters(items)
    check(len(set(ids)) == len(ids) == 1000 and len(set(groups)) == 48, "full item/article census")
    by_id = dict(zip(ids, items, strict=True))
    base = []
    pins = {"criterion": RULE, "phase_A_terminal": TERM, "inputs_gz": INPUTS}
    for role in ("squad_right", "squad_wrong"):
        name = f"{role}/cells.jsonl"
        pins[role] = e[name]["sha256"]
        base += from_raw(bound(payload(ORIGINAL / (name + ".gz")), pins[role], e[name]["bytes"]))
    check(len(base) == 17000, "frozen SQuAD census")
    rows = {"original": base}
    for a in arms:
        tr_bytes = (SAVED / f"TRANSFER_{a}.json").read_bytes()
        tr = json.loads(tr_bytes)
        check(
            tr["source"] == SOURCE
            and tr["arm"] == "arm_" + a
            and tr["cut"] == CUT[a]
            and tr["checkpoint"] == WEIGHT[a]
            and tr["step"] == 32
            and tr["stream"] == f"raw/arm_{a}/main_squad.jsonl"
            and tr["closure"] == "replication_boolq.jsonl exists after main_squad close",
            "closed trained source",
        )
        pins[f"transfer_{a}"] = sha(tr_bytes)
        pins[f"raw_{a}"] = tr["sha256"]
        rows[a] = from_raw(bound(payload(SAVED / f"MAIN_{a}.jsonl.gz"), tr["sha256"], tr["nbytes"]))
        check(len(rows[a]) == 5000, "closed trained census")
    anchors = ("inline", "closed", "latent_empty")
    native_source = {}
    for model, rs in rows.items():
        retained = {(i, r, None) for i in ids for r in anchors}
        for c in (4, 8) if model == "original" else (CUT[model],):
            retained |= {(i, r, c) for i in ids for r in ("right", "wrong")}
        cells = pe.index(rs)
        check(
            retained <= set(cells) and (model == "original" or retained == set(cells)),
            "complete keyed matrix",
        )
        for i, r, c in retained:
            o = cells[i, r, c]
            gold = by_id[i]["golds"]
            authority = o if model == "original" else native_source[i, r, c]
            check(
                o["seed"] == 20261201
                and o["temperature"] == 0
                and o["top_p"] == 1
                and o["max_new_tokens"] == 32
                and all(
                    o[k] == authority[k]
                    for k in ("memory_tokens", "own_memory_tokens", "query_tokens")
                ),
                "paired native decoding and route",
            )
            check(
                o["answer"] == nm.answer_text(o["text"])
                and all(
                    fn(o["answer"], gold) == o[k]
                    for k, fn in (
                        ("f1", nm.squad_f1),
                        ("contains", nm.squad_contains),
                        ("exact", nm.squad_exact),
                    )
                ),
                "individual reference replay",
            )
        if model == "original":
            native_source = cells
    registered, diagnostics = {}, {}
    absolute = {}
    seed = [p["bootstrap"]["seed"], dd.TASKS.index("squad")]
    bp = p["bootstrap"]
    for metric in ("f1", "contains", "exact"):
        f = pe.frozen_block(base, ids, metric, (4, 8))
        a = {k: pe.arm_block(rows[k], ids, metric, CUT[k]) for k in arms}
        absolute[metric] = {"original": {k: fmean(v) for k, v in f.items() if k != "ids"}}
        for k in arms:
            c = pe.index(rows[k])
            absolute[metric][k] = {
                r: fmean(c[i, r, None if r in anchors else CUT[k]][metric] for i in ids)
                for r in ("right", "wrong", *anchors)
            }
        if metric == "exact":
            continue  # exact is descriptive; not a format-alternative decision input
        q = dd.task_statistics(f, a, groups, 8, p, seed)
        registered[metric] = {
            "scaled": q,
            "per_100": {
                k: {n: v * q["G"] * 100 for n, v in o.items()} for k, o in q["stats"].items()
            },
        }
        extra = {}
        for k, b in a.items():
            wt = diff(b["wrong"], f[f"wrong@{CUT[k]}"])
            et = diff(b["latent_empty"], f["latent_empty"])
            rt = diff(b["right"], f[f"right@{CUT[k]}"])
            extra.update(
                {
                    f"{k}_wrong_gain": wt,
                    f"{k}_empty_gain": et,
                    f"{k}_right_minus_empty": diff(b["right"], b["latent_empty"]),
                    f"{k}_right_minus_empty_gain": diff(rt, et),
                }
            )
        if arms == "AB":
            # Distinguish a right-branch advantage from matching drift on empty memory.
            for contrast in (
                "wrong_gain",
                "empty_gain",
                "right_minus_empty",
                "right_minus_empty_gain",
            ):
                extra[f"B_minus_A_{contrast}"] = diff(
                    extra[f"B_{contrast}"], extra[f"A_{contrast}"]
                )
        q = dd.cluster_bootstrap(
            extra, groups, resamples=bp["resamples"], seed=seed, alpha=bp["alpha"]
        )
        diagnostics[metric] = {k: {n: 100 * v for n, v in o.items()} for k, o in q.items()}
    return {
        "scope": "CLOSED_SQUAD_MAIN_ONLY_NOT_DECISION",
        "arms": list(arms),
        "items": 1000,
        "articles": 48,
        "hashes": pins,
        "bootstrap_seed_vector": seed,
        "resamples": bp["resamples"],
        "absolute_native_means": absolute,
        "registered_own_cut_statistics": registered,
        "posthoc_descriptive_article_bootstraps_per_100": diagnostics,
    }


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("--arms", choices=("A", "AB"), default="AB")
    a.add_argument("--record", action="store_true")
    args = a.parse_args()
    result = (json.dumps(run(args.arms), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    path = HERE / f"RESULT_{args.arms}.json"
    if args.record:
        with path.open("xb") as out:
            out.write(result)
    check(path.read_bytes() == result, "byte-identical offline replay")
    print("PASS", path.name)
