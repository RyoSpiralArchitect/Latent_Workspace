"""Describe one authenticated, complete V27 role. Read only; never dispatch or load weights."""

import argparse
import hashlib
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SOURCE = "0a1ae6cc3d50de08c039a658f41ad4c83e0d7748"
# Canonical JSON SHA256 of all 871 source_hashes entries from this commit's identity().
SOURCE_MAP = "283ad27f23929cdb29c5d2f77a7382a54c67e017c37b3f2689897daac8349405"
PLAN = "configs/v27/DIAGNOSTIC_01.json"
ENTRY = "scripts/run_v27_diagnostic.py"
FREE = "configs/v27/free_generation_01.json"
MECH = "configs/v27/mech_01.json"
ROLES = ("base", "arm_A", "arm_B")
WEIGHTS = dict(
    zip(
        ROLES,
        (
            "9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189",
            "1078c33a292a1174bd085b375da1559e5c045ff69929e1b3f04733d45d0fc059",
            "0326a2dda66039528a09c1a3af843da9b67bcd45061adcd62f26b42b1388ebda",
        ),
        strict=True,
    )
)
OUTCOMES = ("Yes", "No", "Unknown", "unparsed")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def canonical(value):
    return json.dumps(value, allow_nan=False, sort_keys=True, separators=(",", ":")).encode()


def is_sha(value):
    return isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def verify_files(folder, manifest):
    files = {}
    for p in folder.rglob("*"):
        need(not p.is_symlink() and (p.is_file() or p.is_dir()), f"non-regular path: {p}")
        if p.is_file() and p != folder / "FINISHED.json":
            files[p.relative_to(folder).as_posix()] = {
                "bytes": p.stat().st_size,
                "sha256": digest(p),
            }
    need(files == manifest, "role file manifest mismatch (missing, changed, or unexpected file)")


def load_source(start):
    seal = start["seal"]
    hashes = seal["source_hashes"]
    need(seal["source_commit"] == SOURCE and sha(canonical(hashes)) == SOURCE_MAP, "source seal")
    need(
        start["source_check"]
        == dict(
            schema="pre-import-source-check-v1",
            source_commit=SOURCE,
            entry=ENTRY,
            source_files=871,
            untracked_check="all",
            isolated_python=True,
            fresh_bytecode_cache=True,
        ),
        "source check",
    )
    for name in [
        PLAN,
        FREE,
        MECH,
        "scripts/v27_free_readout.py",
        "scripts/v27_mech_readout.py",
        *(n for n in hashes if n.startswith("src/latent_workspace/") and n.endswith(".py")),
    ]:
        need(digest(ROOT / name) == hashes[name], f"frozen local source: {name}")
    plan = read(ROOT / PLAN)
    need(
        start["plan"] == plan and all(plan["probe_inputs"][x] == hashes[x] for x in (FREE, MECH)),
        "diagnostic plan",
    )
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
    import v27_free_readout as free
    import v27_mech_readout as mech

    return plan, free, mech


def free_cells(rows, free, cuts, corpus):
    # fact_profile deliberately expects ONE workspace cut; never collapse the two base cuts.
    by_family = {}
    for route, cut in [("inline", None), *(("workspace", c) for c in cuts), ("empty", None)]:
        key = f"{route}@{cut}" if cut is not None else route
        selected = [
            r for r in rows if r["kind"] == "fact" and (r["route"], r["cut"]) == (route, cut)
        ]
        official = {}
        if route != "empty":
            empty = [r for r in rows if r["kind"] == "fact" and r["route"] == "empty"]
            official = free.fact_profile(selected + empty)[route]["per_source"]
        for f in corpus["facts"]:
            fam = f["id"]
            records = [r for r in selected if r["id"] == fam]
            counts = {}
            for gold, n in (
                [("Unknown", 2)] if route == "empty" else [("Yes", 4), ("No", 4), ("Unknown", 2)]
            ):
                counter = Counter((r["parsed"] or "unparsed") for r in records if r["gold"] == gold)
                need(
                    sum(counter.values()) == n and set(counter) <= set(OUTCOMES), "free cell census"
                )
                counts[gold] = {k: counter[k] for k in OUTCOMES}
            src = official.get(fam)
            need(route == "empty" or src["units"] == 4, "opposite-facts census")
            by_family.setdefault(fam, {})[key] = dict(
                observed_by_authored_gold=counts,
                opposite_fact_wording_seed_pairs=None
                if src is None
                else {"correct_both": src["tracking_correct"], "n": src["units"]},
            )
    return by_family


def route_totals(by_family):
    result = {}
    for routes in by_family.values():
        for route, cell in routes.items():
            agg = result.setdefault(
                route,
                dict(
                    families=0, observed_by_authored_gold={}, opposite_fact_wording_seed_pairs=None
                ),
            )
            agg["families"] += 1
            for gold, counts in cell["observed_by_authored_gold"].items():
                acc = agg["observed_by_authored_gold"].setdefault(gold, Counter())
                acc.update(counts)
            pairs = cell["opposite_fact_wording_seed_pairs"]
            if pairs is not None:
                if agg["opposite_fact_wording_seed_pairs"] is None:
                    agg["opposite_fact_wording_seed_pairs"] = Counter()
                agg["opposite_fact_wording_seed_pairs"].update(pairs)
    return result


def check_mech_row(row, cut, family, mech, plan):
    obs = row["observed"]
    need(
        (row["id"], row["cut"]) == (family, cut) and set(obs) == set(plan["conditions"]),
        "mechanism endpoint cells",
    )
    need(
        (
            row["native_forwards"],
            row["exact_self_patches"],
            row["exact_terminal_patches"],
            row["exact_trace_identities"],
            row["prejoin_nonempty_query_exact"],
        )
        == (54, 16, 6, 6, True),
        "mechanism control census",
    )
    for name, cell in obs.items():
        y, n, m = (cell[k] for k in ("yes", "no", "margin"))
        need(
            all(type(x) in (int, float) and math.isfinite(x) for x in (y, n, m))
            and y - n == m
            and cell["predicted_yes"] is (y > n)
            and is_sha(cell["logits_sha256"]),
            "native margin/prediction/hash",
        )
        if name in mech.LATENT:
            lens = cell["lens"]
            need(
                set(lens) == {str(j) for j in range(cut, 33)}
                and all(math.isfinite(v) for v in lens.values())
                and lens["32"] - m == cell["terminal_lens_minus_native_margin"],
                "descriptive lens",
            )
    expected = {(j, a, b) for j in mech.patch_boundaries(cut, 32) for a, b in mech.PAIRS}
    patches = row["patches"]
    keys = [(p["boundary"], p["donor"], p["recipient"]) for p in patches]
    need(len(keys) == len(expected) and set(keys) == expected, "missing/duplicate patch cells")
    for (j, a, b), p in zip(keys, patches, strict=True):
        m = p["margin"]
        need(
            math.isfinite(m)
            and is_sha(p["patched_logits_sha256"])
            and p["shift"] == m - obs[b]["margin"]
            and p["donor_minus_recipient"] == obs[a]["margin"] - obs[b]["margin"],
            "patch shift",
        )
        if j == 32:
            need(
                p["patched_logits_sha256"] == obs[a]["logits_sha256"] and m == obs[a]["margin"],
                "terminal donor control",
            )


def mech_cells(folder, role, cuts, plan, mech):
    sub = folder / "mech"
    summary = read(sub / "MECHANISM.json")
    ids = [f["id"] for f in plan["families"]]
    inputs = read(sub / "INPUTS.json")
    need(
        [r["id"] for r in inputs] == ids
        and all(set(r["conditions"]) == set(plan["conditions"]) for r in inputs),
        "mechanism input cells",
    )
    for rec in inputs:
        cond = rec["conditions"]
        for key, io in cond.items():
            q, m = io["prompt"], io["memory"]
            need(
                isinstance(q, list)
                and isinstance(m, list)
                and all(type(t) is int and t >= 0 for t in q + m)
                and 0 < len(q) <= plan["query_token_cap"]
                and len(m) <= plan["memory_token_cap"]
                and bool(m) == (key in mech.LATENT and key != "empty"),
                "mechanism input tokens",
            )
        need(
            len({tuple(cond[k]["prompt"]) for k in mech.LATENT}) == 1
            and len({len(cond[k]["memory"]) for k in mech.LATENT[:4]}) == 1
            and len({tuple(cond[k]["memory"]) for k in mech.LATENT[:4]}) == 4,
            "mechanism input matching",
        )
    n = len(ids) * len(cuts)
    for k, expected in dict(
        role=role,
        cuts=cuts,
        families=len(ids),
        input_sha256=digest(sub / "INPUTS.json"),
        new_sequences=0,
        native_weight_updates=0,
        native_forwards=54 * n,
        exact_self_patches=16 * n,
        exact_terminal_patches=6 * n,
        exact_trace_identities=6 * n,
    ).items():
        need(summary[k] == expected, f"mechanism summary: {k}")
    expected_rows = {f"cut{c}_{f}.json" for c in cuts for f in ids}
    need(
        {p.name for p in sub.iterdir()} == expected_rows | {"INPUTS.json", "MECHANISM.json"},
        "mechanism files",
    )
    rows, endpoints = [], []
    for cut in cuts:
        for f in ids:
            row = read(sub / f"cut{cut}_{f}.json")
            check_mech_row(row, cut, f, mech, plan)
            rows.append(row)
            v = row["observed"]
            routes = {}
            for route, prefix in (("inline", "inline"), ("workspace", "right")):
                y, no = (v[f"{prefix}_{x}"] for x in ("yes", "no"))
                routes[route] = dict(
                    correct_both=y["predicted_yes"] and not no["predicted_yes"],
                    yes_case_margin=y["margin"],
                    no_case_margin=no["margin"],
                )
            y, no = (v[x]["margin"] for x in ("wrong_yeslike", "wrong_nolike"))
            endpoints.append(
                dict(
                    family=f,
                    cut=cut,
                    routes=routes,
                    wrong_record_workspace={
                        "yeslike_margin": y,
                        "nolike_margin": no,
                        "yeslike_minus_nolike": y - no,
                    },
                )
            )
    by_cut = mech.summarize(rows)
    need(summary["descriptive_by_cut"] == by_cut, "official mechanism replay")
    return endpoints, by_cut


def report(folder, role, expected):
    folder = Path(folder)
    end_path = folder / "FINISHED.json"
    need(
        role in ROLES and folder.name == role and folder.is_dir() and not folder.is_symlink(),
        "expected exact role directory",
    )
    need(
        is_sha(expected) and end_path.is_file() and not end_path.is_symlink(),
        "missing terminal or pin",
    )
    body = end_path.read_bytes()
    need(sha(body) == expected, "role terminal SHA mismatch")
    end = json.loads(body)
    need(
        end["status"] == f"V27_DIAGNOSTIC_{role.upper()}_COMPLETE" and end["role"] == role,
        "role not complete",
    )
    verify_files(folder, end["files"])
    names = {
        "STARTED.json",
        "PREDECESSORS.json",
        "WEIGHT_IDENTITY.json",
        "INFERENCE_POLICY.json",
        "ORIGINAL_IDENTITY.json",
        "HOST_RESOURCES.jsonl",
        "RESOURCES.jsonl",
        "MECH_SUMMARY.json",
        "FREE_SUMMARY.json",
        "free/allocator.jsonl",
        "free/FREE.json",
        "free/free.jsonl",
        "mech/MECHANISM.json",
        "mech/INPUTS.json",
    }
    need(
        names <= end["files"].keys() and ("RESTORE.json" in end["files"]) == (role != "base"),
        "required role files",
    )
    start = read(folder / "STARTED.json")
    need(start["role"] == role, "started role")
    plan, free, mech = load_source(start)
    mplan, corpus = read(ROOT / MECH), free.load_plan()
    cuts = mplan["roles"][role]
    outcome, count = end["outcome"], plan["planned_sequences"][role]
    need(
        end["new_sequences"] == outcome["new_sequences"] == count
        and all(end[k] == 0 for k in ("judge_calls", "native_weight_updates", "weight_deletions"))
        and all(
            outcome[k] == 0 for k in ("judge_calls", "native_weight_updates", "checkpoint_saves")
        ),
        "role budget",
    )
    chain = read(folder / "PREDECESSORS.json")
    for k in ("primary_source_commit", "primary_plan_sha256", "primary_seal_sha256"):
        need(chain[k] == plan[k], "primary source chain")
    need(
        chain["primary_terminal_sha256"]
        == "fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218"
        and chain["training_raw_terminal_sha256"]
        == "42ca64ebb3bfb21d101d9ec741a593d7fdad922752a4fd30ffff22531c22a689"
        and chain["training_terminal_sha256"]
        == "169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949"
        and is_sha(chain["preservation_terminal_sha256"])
        and all(outcome[k] == v for k, v in chain.items()),
        "role predecessor chain",
    )
    wt = WEIGHTS[role]
    need(
        read(folder / "WEIGHT_IDENTITY.json") == dict(before=wt, after=wt, equal=True)
        and read(folder / "INFERENCE_POLICY.json")["native_sha256"] == wt,
        "native weight identity",
    )
    if role != "base":
        restored = read(folder / "RESTORE.json")
        need(
            restored["exact"] is True and restored["cut"] == cuts[0] and restored["arm"] == role,
            "trained role restore",
        )
    for outer, inner in (
        ("FREE_SUMMARY.json", "free/FREE.json"),
        ("MECH_SUMMARY.json", "mech/MECHANISM.json"),
    ):
        need(read(folder / outer) == read(folder / inner), "inconsistent nested summary")
    free_rows = list(free.observed(folder / "free", role, corpus).values())
    for row in free_rows:
        q, m = row["query_ids"], row["memory_ids"]
        need(
            isinstance(q, list)
            and isinstance(m, list)
            and 0 < len(q) <= 256
            and len(m) <= 128
            and bool(m) == (row["route"] == "workspace")
            and all(type(t) is int and t >= 0 for t in q + m + row["token_ids"]),
            "free token IDs or route",
        )
    cells = free_cells(free_rows, free, cuts, corpus)
    endpoints, by_cut = mech_cells(folder, role, cuts, mplan, mech)
    forwards = sum(54 for _ in endpoints)
    need(forwards == plan["planned_mechanism_forwards"][role], "mechanism budget")
    verify_files(folder, end["files"])
    need(digest(end_path) == expected, "role changed during replay")
    return dict(
        scope="Single closed role; synthetic development only. No G0 or cross-model verdict.",
        role=role,
        source=SOURCE,
        role_terminal_sha256=expected,
        preservation_terminal_sha256_as_recorded=chain["preservation_terminal_sha256"],
        free_sequences=count,
        mechanism_native_forwards=forwards,
        free_fact_by_family=cells,
        free_fact_by_route=route_totals(cells),
        untreated_endpoints=endpoints,
        official_mechanism_by_cut=by_cut,
    )


def render(rep):
    lines = [
        f"{rep['role']} | {rep['scope']}",
        f"Role terminal SHA256: {rep['role_terminal_sha256']}",
        f"Free sequences: {rep['free_sequences']} | "
        f"mechanism forwards: {rep['mechanism_native_forwards']}",
        "",
        "Untreated endpoint margins (yes logit minus no logit); wrong record has no gold.",
        "Cut  Family    Inline both [yes,no]   Workspace both [yes,no]   "
        "Wrong-record W [yeslike,nolike] Δ",
    ]
    for row in rep["untreated_endpoints"]:
        cells = []
        for key in ("inline", "workspace"):
            v = row["routes"][key]
            cells.append(
                f"{int(v['correct_both'])}/1 [{v['yes_case_margin']:g},{v['no_case_margin']:g}]"
            )
        w = row["wrong_record_workspace"]
        lines.append(
            f"{row['cut']:>3}  {row['family']:<8}  {cells[0]:<21} {cells[1]:<24} "
            f"[{w['yeslike_margin']:g},{w['nolike_margin']:g}] {w['yeslike_minus_nolike']:g}"
        )
    for cut, summary in rep["official_mechanism_by_cut"].items():
        n = summary["families"]
        lines.append(
            f"Cut {cut} | both correct: inline {summary['paired_inline_correct']}/{n}, "
            f"workspace {summary['paired_fact_correct']}/{n}; mean wrong-record Δ "
            f"{summary['wrong_record_margin_separation']:g}"
        )
    lines += [
        "",
        "Residual patch at final question token: signed fact shift; right→wrong shift "
        "(yeslike/nolike).",
        "Cut  Boundary  Fact     Yeslike   Nolike      (block 32 = donor recovery control)",
    ]
    for cut, summary in rep["official_mechanism_by_cut"].items():
        for j, p in summary["patches"].items():
            lines.append(
                f"{cut:>3}  {j:>8}  {p['signed_fact_transfer_mean']:g}     "
                f"{p['yeslike_relevance_transfer_mean']:g}     "
                f"{p['nolike_relevance_transfer_mean']:g}"
            )
    lines += [
        "",
        "Free facts: counts in Yes/No/Unknown/unparsed order. Authored gold; unit = family.",
        "Family Route       Both/n  Gold-Yes   Gold-No    Gold-Unknown  (empty is counted once)",
    ]
    for fam, routes in [("ALL", rep["free_fact_by_route"]), *rep["free_fact_by_family"].items()]:
        for route, rr in routes.items():
            b, g = rr["opposite_fact_wording_seed_pairs"], rr["observed_by_authored_gold"]
            both = f"{b['correct_both']}/{b['n']}" if b is not None else "—"
            dist = [
                "/".join(str(g[gold][k]) for k in OUTCOMES) if gold in g else "—"
                for gold in OUTCOMES[:3]
            ]
            lines.append(f"{fam:<6} {route:<11} {both:<7} {dist[0]:<10} {dist[1]:<10} {dist[2]}")
    return "\n".join(lines)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--role-dir", required=True, type=Path)
    p.add_argument("--role", required=True, choices=ROLES)
    p.add_argument("--role-terminal-sha256", required=True)
    p.add_argument("--format", choices=("text", "json"), default="text")
    a = p.parse_args()
    try:
        result = report(a.role_dir, a.role, a.role_terminal_sha256)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        p.exit(2, f"No report: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False) if a.format == "json" else render(result))
