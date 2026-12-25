"""Offline, byte-checked BOUNDARY01 compact replay, example ledger and controls."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_boundary as a  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

A, B = a.A, a.B
PLAN = a.inp.HERE
BITS, ROUTES = a.BITS, a.ROUTES
header = a.px.corners.header
JOINED = "add26d27cdaab32087545ca63bd41745d873bdef45dc45ea08e5c4eb813d8336"
TERMINAL = "4b1f9f3c06ceb080442090483a7c3a40c2ebbdda7e965197731248d16a634c1e"
REPLIES = "37fff74e4a82852b3419073fa9fc3ff1e10a752a71e8354f2bad747cbc5c664b"
FIRST = "ae23f0d065e0f8cbe6782cae0fa90b59ac622ce5781c82c2e4b2ba91866206b3"
REPORT = "005e2b2c2158ddfb64ab7099f3f12c01795cb2a1c48fd00c0ae1d1684968dda1"


def project(analysis):
    blob = (analysis / "JOINED.jsonl").read_bytes()
    need(sha(blob) == JOINED, "full joins")
    metrics = {}
    for entry in map(json.loads, blob.splitlines()):
        for rt in ROUTES:
            for b in BITS:
                for gap in (A, B):
                    item = entry[rt][b][gap]
                    need(item["key"] not in metrics, "fresh key once")
                    metrics[item["key"]] = {k: item[k] for k in header}
    need(len(metrics) == 4096, "only complete compact projections")
    return b"".join(encoded(metrics[k]) for k in sorted(metrics))


def restore(root, path, first):
    raw = (root / "REPLIES.jsonl").read_bytes()
    replay = json.loads((root / "READBACK.json").read_bytes())
    need(
        sha((root / "FINISHED.json").read_bytes()) == TERMINAL == replay["terminal"]
        and sha(raw) == REPLIES == replay["replies_sha256"]
        and replay["source"] == a.SOURCE
        and sha(first) == FIRST,
        "frozen receipts and compact metrics",
    )
    units, labels, tasks, _ = a.inp.build(path)
    tok = a.inp.st.tokenizer(path)
    view = {rt: [k for k in tasks if tasks[k]["route"] == rt] for rt in ROUTES}
    obs = a.px.prior.ledger([view], labels, list(map(json.loads, raw.splitlines())), tok)
    vec = a.px.prior.score.index(map(json.loads, first.splitlines()))
    need(
        obs.keys() == vec.keys() == tasks.keys() and len(obs) == 4096, "complete fresh observations"
    )
    for k, item in obs.items():
        x = vec[k]
        need(
            x["top_id"] == item["first_id"]
            and set(x) == set(header)
            and 1 <= x["ties"] <= 32768
            and 0 < x["p_target"] <= 1
            and 0 < x["p_neighbor"] <= 1
            and x["p_target"] + x["p_neighbor"] <= 1 + 1e-12
            and math.isclose(x["G"], math.log(x["p_target"] / x["p_neighbor"]), abs_tol=1e-10)
            and abs(x["F"] - x["G"]) <= math.log(2) + 1e-10,
            "choice, mass and case",
        )
        item.update(x)
    return a.align(units, labels, obs), labels


def reading(rows):
    logs = a.px.prior.layouts()[0]
    lines = [
        "# Station-02 · same prefix and facts, one moved line break",
        "",
        "Each cell shows a JSON-quoted greedy reply and P(target, either spelling) at",
        "the first token over the full vocabulary. [cap] = length stop. A places",
        "an extra LF between trains, B before the facts. Compare two adjacent columns",
        "with the same ND. N follows the original train number and D the requested",
        "platform letter, first (0) or second (1). The pilot log below each heading",
        "identifies the original assignment. Flip 1 swaps its two facts only. Site =",
        "printed fact row then requested slot, each zero based. Every cell is new.",
        "",
    ]
    groups = defaultdict(list)
    for r in rows:
        groups[r["log"]].append(r)

    def fmt(x):
        return f"{a.px.corners.pub.display(x)} ({x['p_target']:.6f})"

    for name, group in groups.items():
        lines.extend(
            [
                f"## {name}",
                "",
                "~~~text",
                logs[name]["record"],
                "~~~",
                "",
                "| Question | Gold | Flip | Site | Route | 00A | 00B | 01A | 01B |"
                " 10A | 10B | 11A | 11B |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|---|",
            ]
        )
        for r in group:
            for rt in ROUTES:
                values = " | ".join(fmt(r[rt][b][gap]) for b in BITS for gap in (A, B))
                lines.append(
                    f"| {r['question']} | {r['target']} | {r['fact_flip']} |"
                    f" {r['site']} | {rt} | {values} |"
                )
        lines.append("")
    return ("\n".join(lines).rstrip() + "\n").encode()


def ledger(rows):
    names = [
        "log",
        "question",
        "target",
        "site",
        "fact_flip",
        "alias",
        "distinct",
        "route",
        "ND",
        "key_A",
        "key_B",
    ]
    names += [m + "_AB" for m in (*a.FLAGS, "cap")]
    names += [m + "_change" for m in a.px.SCORES]
    lines = ["\t".join(names)]
    for r in rows:
        for rt in ROUTES:
            for b in BITS:
                x, y = (r[rt][b][g] for g in (A, B))
                row = [
                    r["log"],
                    r["question"],
                    r["target"],
                    r["site"],
                    str(r["fact_flip"]),
                    r["shape"],
                    str(r["distinct"]),
                    rt,
                    b,
                    x["key"],
                    y["key"],
                ]
                row += ["".join(str(int(z[m])) for z in (x, y)) for m in (*a.FLAGS, "cap")]
                row += [format(y[m] - x[m], ".12g") for m in a.px.SCORES]
                need(
                    len(row) == len(names) and all("\t" not in t and "\n" not in t for t in row),
                    "ledger shape",
                )
                lines.append("\t".join(row))
    need(len(lines) == 2049, "one paired comparison per parent")
    return ("\n".join(lines) + "\n").encode()


def surface(items):
    counts = Counter()
    for x in items:
        counts["n"] += 1
        counts["eos"] += x["stop_reason"] == "eos"
        counts["first"] += x["first"]
        counts["bare"] += x["bare"]
        counts["literal"] += x["literal"]
        counts["case_only"] += x["bare"] and x["text"] == x["desired"].title()
        counts["noncanonical_tokens_same_case"] += (
            x["bare"] and x["text"] == x["desired"] and not x["literal"]
        )
        counts["cap"] += x["cap"]
        counts["ties"] += x["ties"] > 1
        counts["correct_start_not_bare"] += x["first"] and not x["bare"]
        counts["neighbor_alone"] += not x["cap"] and x["text"] in (
            x["neighbor"],
            x["neighbor"].title(),
        )
        counts["long"] += len(x["token_ids"]) - (x["stop_reason"] == "eos") > 1
    return counts


def descriptives(rows):
    """After-plan decompositions. Keep words, output form and position separate."""
    grouped = defaultdict(list)
    for r in rows:
        for rt in ROUTES:
            for b in BITS:
                for g in (A, B):
                    grouped[rt + "/" + g].append(r[rt][b][g])

    def panel(sub, rt):
        out = {}
        for g in (A, B):
            out[g] = {}
            for n in "01":
                ab = [(r[rt][n + "0"][g], r[rt][n + "1"][g]) for r in sub]
                out[g][n] = a.px.pilot.transitions(ab, "bare")

        def pattern(r, g, positions):
            return "".join(str(int(r[rt][b][g]["bare"])) for b in positions)

        for pos, bits in {"all": BITS, "D_early": ("00", "10"), "D_late": ("01", "11")}.items():
            out[pos] = Counter(pattern(r, A, bits) + "/" + pattern(r, B, bits) for r in sub)
        return out

    return dict(
        status="DESCRIPTIVE_CONTROLS",
        surfaces={k: surface(v) for k, v in grouped.items()},
        by_site={
            s: {rt: panel([r for r in rows if r["site"] == s], rt) for rt in ROUTES} for s in BITS
        },
    )


def record_blocks(rows, labels):
    """Group four questions by physical A/B record hashes, not query-relative ND."""
    blocks = defaultdict(dict)
    for row in rows:
        for b in BITS:
            hashes = []
            for g in (A, B):
                cohort = [labels[row[t][b][g]["key"]] for t in ROUTES]
                need(
                    all(
                        (x["route"], x["entity"], x["slot"], x["answer"])
                        == (t, row["entity"], row["slot"], row["target"])
                        for t, x in zip(ROUTES, cohort, strict=True)
                    )
                    and cohort[0]["record"] == cohort[1]["record"],
                    "identical physical record and question across routes",
                )
                hashes.append(cohort[0]["record"])
            block = blocks[tuple(hashes)]
            need(row["site"] not in block, "duplicate physical site")
            block[row["site"]] = (row, b)
    need(
        len(blocks) == 256 and len({h for pair in blocks for h in pair}) == 512,
        "one-to-one gap partners",
    )
    for block in blocks.values():
        need(set(block) == set(BITS), "all four questions per record")
        upper = block["00"][1]
        lower = "".join("1" if bit == "0" else "0" for bit in upper)
        need(
            [block[s][1] for s in BITS] == [upper, upper, lower, lower]
            and len({(d["log"], d["fact_flip"]) for d, _ in block.values()}) == 1
            and all(block[h + "0"][0]["entity"] == block[h + "1"][0]["entity"] for h in "01")
            and block["00"][0]["entity"] != block["10"][0]["entity"],
            "same log and complementary number/destination positions",
        )
    return blocks


def record_controls(rows, labels):
    """Additional descriptive transitions; do not change the predeclared scores."""
    blocks = record_blocks(rows, labels)
    per_route = {}
    for t in ROUTES:
        patterns = {m: Counter() for m in a.FLAGS}
        first_bare = {s: Counter() for s in BITS}
        for block in blocks.values():
            items = [[block[s][0][t][block[s][1]][g] for s in BITS] for g in (A, B)]
            for m in a.FLAGS:
                code = "/".join("".join(str(int(x[m])) for x in arm) for arm in items)
                patterns[m][code] += 1
            for j, s in enumerate(BITS):
                fb = "/".join(f"{int(arm[j]['first'])}{int(arm[j]['bare'])}" for arm in items)
                first_bare[s][fb] += 1
        per_route[t] = {"site_bits_A_B": patterns, "first_bare_A_B": first_bare}
    return dict(
        status="POST_PLAN_DESCRIPTIVE",
        paired_records=len(blocks),
        sites=list(BITS),
        gaps=[A, B],
        routes=per_route,
    )


def products(root, path, analysis=None):
    first = project(analysis) if analysis else (root / "FIRST_METRICS.jsonl").read_bytes()
    rows, labels = restore(root, path, first)
    result = a.summarize(rows)
    result.update(source=a.SOURCE, terminal=TERMINAL)
    stats = a.px.pilot.pretty(result)
    need(
        sha(stats) == REPORT
        and (analysis is None or stats == (analysis / "REPORT.json").read_bytes()),
        "exact full-to-compact score replay",
    )
    return {
        "FIRST_METRICS.jsonl": first,
        "SCORES.json": stats,
        "CONTROLS.json": a.px.pilot.pretty(descriptives(rows)),
        "RECORDS.json": a.px.pilot.pretty(record_controls(rows, labels)),
        "PAIRS.tsv": ledger(rows),
        "READING.md": reading(rows),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", required=True, type=Path)
    p.add_argument("--analysis", type=Path)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    need(args.analysis or args.verify_only, "no export without closed native analysis")
    files = products(PLAN, args.tokenizer, args.analysis)
    for k, blob in files.items():
        path = PLAN / k
        if not args.verify_only:
            with path.open("xb") as f:
                f.write(blob)
        need(path.read_bytes() == blob, "compact replay mismatch")
    print(json.dumps({k: sha(v) for k, v in files.items()}, sort_keys=True))
