"""Offline PREFIX01 reporting from committed answers and compact logit metrics."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_prefix as a  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

inp, prior = a.inputs, a.prior
old = a.corners.pub
SITE = inp.HERE
JOINED = "34116a09810fbd7eb68a707530f5075ce5b2fb345012eeaf2609eaa392818483"
TERMINAL = "f38003e43a8e2065355d110025c7b14732c4d77f7affd89d2d6a754f00b2c318"
REPLIES = "c73830c9db2876948e770bf682c04be8c1a8b019a6bda2a800e433fedbe8d6c9"
FRESH = "9c9820e8ef3be3af41ac2a6ffec2a2dd3a0f72fd38bcc5de37058468766ed9ac"
REPORT = "47bde19cb09e3567c68ed9e521e381c86cd4529738f74dd07c971f32b3546cb2"
BITS, ROUTES = a.BITS, a.ROUTES
PREVIOUS = "8f9718c629d43279ae70560754d226eed58770a701dd60fc5b0c12a3d522e0b5"


def project(analysis):
    blob = (analysis / "JOINED.jsonl").read_bytes()
    need(sha(blob) == JOINED, "native joins")
    rows = {}
    for line in blob.splitlines():
        item = json.loads(line)
        for rt in ROUTES:
            for bit in ("01", "10"):
                x = item[rt][bit]
                need(x["key"] not in rows, "unique fresh keys")
                rows[x["key"]] = {k: x[k] for k in a.corners.header}
    need(len(rows) == 1024, "off-diagonal metrics")
    return b"".join(encoded(rows[k]) for k in sorted(rows))


def read_all(root, keys):
    result = {}
    for path, terminal, pin, count in (
        (prior.PRIOR, a.pilot.TERMINAL, prior.flip.PIN, 256),
        (inp.panel.HERE, inp.panel.FACT_END, inp.panel.FACT_ANSWERS, 256),
        (inp.panel.NEW, old.TRAIN_TERMINAL, old.TRAIN_ANSWERS, 512),
        (root, TERMINAL, REPLIES, 1024),
    ):
        blob = (path / "REPLIES.jsonl").read_bytes()
        card = json.loads((path / "READBACK.json").read_bytes())
        need(
            sha((path / "FINISHED.json").read_bytes()) == terminal == card["terminal"]
            and sha(blob) == pin == card["replies_sha256"],
            "literal ancestry",
        )
        raw = old.index(blob)
        batch = {k: r for k, r in raw.items() if k in keys}
        need(len(batch) == count and not result.keys() & batch.keys(), "same cohort")
        result.update(batch)
    need(result.keys() == keys, "complete literal set")
    return list(result.values())


def assemble(tokenizer, root, metrics):
    matches, labels, fresh = inp.squares(tokenizer)
    tok = inp.st.tokenizer(tokenizer)
    replies = read_all(root, labels.keys())
    view = {rt: [k for k, x in labels.items() if x["route"] == rt] for rt in ROUTES}
    obs = prior.ledger([view], labels, replies, tok)
    prior_data = (inp.panel.NEW / "FIRST_METRICS.jsonl").read_bytes()
    need(sha(prior_data) == PREVIOUS and sha(metrics) == FRESH, "frozen compact projections")
    vec = old.index(metrics)
    need(vec.keys() == fresh.keys(), "only new projected metrics")
    vec.update({k: v for k, v in old.index(prior_data).items() if k in labels and k not in fresh})
    need(vec.keys() == labels.keys(), "all metrics")
    for k, item in obs.items():
        x = vec[k]
        need(
            x["top_id"] == item["first_id"]
            and 1 <= x["ties"] <= 32768
            and set(x) == set(a.corners.header)
            and 0 < x["p_target"] <= 1
            and 0 < x["p_neighbor"] <= 1
            and x["p_target"] + x["p_neighbor"] <= 1 + 1e-12
            and math.isclose(x["G"], math.log(x["p_target"] / x["p_neighbor"]), abs_tol=1e-10)
            and abs(x["G"] - x["F"]) <= math.log(2) + 1e-10,
            "observed choice, mass and gap",
        )
        item.update(x)
    rows = a.data(matches, labels, obs)
    a.verify_baseline(rows)
    return rows


def surface(rows):
    out = {}
    for name, subset in a.strata(rows).items():
        if "/" in name and not name.endswith("/old_W_loss"):
            continue
        by = {}
        for rt in ROUTES:
            cells = {}
            for b in BITS:
                items = [r[rt][b] for r in subset]
                source = Counter()
                for x, r in zip(items, subset, strict=True):
                    match = "".join(
                        i
                        for i, t in r["words"].items()
                        if x["text"] in (t, t.title()) and not x["cap"]
                    )
                    need(
                        ("T" in match) == x["bare"] and x["neighbor"] == r["words"]["N"],
                        "surface vs target",
                    )
                    source[match or "other_or_format"] += 1
                cells[b] = dict(
                    n=len(items),
                    sources=source,
                    cap=sum(x["cap"] for x in items),
                    ties=sum(x["ties"] > 1 for x in items),
                    extra=sum(x["first"] and not x["bare"] for x in items),
                    case_only=sum(x["bare"] and not x["literal"] for x in items),
                )
            by[rt] = cells
        out[name] = by
    return out


def ledger(rows):
    fields = [
        "log",
        "question",
        "target",
        "site",
        "fact_flip",
        "number_first_in_pilot",
        "distinct",
        "alias",
    ]
    fields += [rt + "_" + m for rt in ROUTES for m in a.METRICS]
    fields += [
        rt + "_" + m + "_" + side
        for rt in ROUTES
        for m in ("bare", "p_target", "F", "G")
        for side in ("D", "N", "interaction")
    ]
    lines = ["\t".join(fields)]
    for r in rows:
        vals = [
            r["log"],
            r["question"],
            r["target"],
            r["site"],
            str(r["fact_flip"]),
            str(int(r["original_first"])),
            str(r["distinct"]),
            r["shape"],
        ]
        vals += ["".join(str(int(r[rt][b][m])) for b in BITS) for rt in ROUTES for m in a.METRICS]
        vals += [
            format(a.effects(a.values(r, rt, m))[side], ".10g")
            for rt in ROUTES
            for m in ("bare", "p_target", "F", "G")
            for side in ("D", "N", "interaction")
        ]
        need(
            len(vals) == len(fields) and all("\t" not in v and "\n" not in v for v in vals),
            "one contribution",
        )
        lines.append("\t".join(vals))
    return ("\n".join(lines) + "\n").encode()


def reading(rows):
    logs = prior.layouts()[0]
    lines = [
        "# Exact first choices and replies · Station-02 prefix split",
        "",
        "Each cell is a JSON-quoted native reply and P(target, either spelling) against the",
        "full first-step vocabulary, rounded to six decimals. [cap] denotes a length stop.",
        "Columns are physical ND order: **N** follows the number originally serving the",
        "requested platform; **D** follows its platform letter. 0 = first, 1 = second.",
        "00 and 11 are reused; 01 and 10 are new. N need not serve D in the new columns.",
        "Site is printed fact row and requested ordinal (zero based).",
        "The code block gives the pilot; flip 1 exchanges only the two printed facts.",
        "Use the question’s platform to interpret both bit positions.",
        "",
    ]
    by = defaultdict(list)
    for r in rows:
        by[r["log"]].append(r)

    def cell(x):
        return f"{old.display(x)} ({x['p_target']:.6f})"

    for name, group in by.items():
        lines.extend(
            [
                f"## {name}",
                "",
                "```text",
                logs[name]["record"],
                "```",
                "",
                "| Platform / slot | Gold | Flip | Site | Route | 00 | 01 | 10 | 11 |",
                "|---|---|---|---|---|---|---|---|---|",
            ]
        )
        for r in group:
            for rt in ROUTES:
                col = " | ".join(cell(r[rt][b]) for b in BITS)
                lines.append(
                    f"| {r['platform']} / {r['slot'] + 1} | {r['target']} | {r['fact_flip']} |"
                    f" {r['site']} | {rt} | {col} |"
                )
        lines.append("")
    return ("\n".join(lines).rstrip() + "\n").encode()


def products(root, tokenizer, analysis=None):
    first = project(analysis) if analysis else (root / "FIRST_METRICS.jsonl").read_bytes()
    rows = assemble(tokenizer, root, first)
    stats = a.summarize(rows)
    if analysis:
        blob = (analysis / "REPORT.json").read_bytes()
        need(sha(blob) == REPORT, "full analysis replay")
        old.verify_subset(json.loads(a.pilot.pretty(stats)), json.loads(blob))
    # Detailed transitions for all sites. For small strata keep the bare
    # paired margins and dispositions without redundant spelling counts.
    summary = stats.pop("cells")
    extra = {}
    for k, v in summary.items():
        if "/" in k and not k.endswith("/old_W_loss"):
            extra[k] = {
                rt: {m: v[rt]["bare"][m] for m in ("n", "correct", "patterns", "category")}
                for rt in ROUTES
            }
    stats.update(
        cells={k: v for k, v in summary.items() if k not in extra},
        bare_strata=extra,
        source=a.SOURCE,
        terminal=TERMINAL,
        prior_replies=1024,
        new_replies=1024,
        missing=0,
        updates=0,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )
    return {
        "FIRST_METRICS.jsonl": first,
        "SCORES.json": a.pilot.pretty(stats),
        "SURFACE.json": a.pilot.pretty(surface(rows)),
        "READING.md": reading(rows),
        "PAIRS.tsv": ledger(rows),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--results", type=Path, default=SITE)
    p.add_argument("--analysis", type=Path)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    need(args.analysis is not None or args.verify_only, "only export from complete evidence")
    files = products(args.results, args.tokenizer, args.analysis)
    for k, blob in files.items():
        path = args.results / k
        if not args.verify_only:
            with path.open("xb") as f:
                f.write(blob)
        need(path.read_bytes() == blob, "offline report drift")
    print(json.dumps({k: sha(v) for k, v in files.items()}, sort_keys=True))
