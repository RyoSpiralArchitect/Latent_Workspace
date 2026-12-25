"""Offline reporting for the frozen Station-02 fact reversal. No model calls.

The literal mode needs only checked-in outputs and the original tokenizer.
The private mode additionally requires the sealed native analysis directory.
"""

import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_fact as study  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

HERE = study.fresh.PLAN.parent
ROUTES = study.ROUTES
METRICS = study.pilot.METRICS
KINDS = ("link", "direct", "composed")
ORDERS = study.ORDERS


def load_rows(blob):
    return list(map(json.loads, blob.splitlines()))


def oriented(row, rt):
    """Links use chronological order; word pairs always start at the outer side."""
    a, b = row[rt]
    return (b, a) if row["outer_before"] is False else (a, b)


def transition(row, rt, metric):
    return "".join(str(int(x[metric])) for x in oriented(row, rt))


def paired_values(row, metric):
    return {rt: int(b[metric]) - int(a[metric]) for rt in ROUTES for a, b in [oriented(row, rt)]}


def contributions(cases):
    """Sign the difference separately for every matched question, including zeros."""
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(
        ["log", "kind", "question", "target", "pilot_side", "controls"]
        + [m + "_" + k for m in METRICS for k in (*ROUTES, "delta")]
    )
    for row in cases:
        side = {True: "outer", False: "inner", None: "link"}[row["outer_before"]]
        vals = [
            row["log"],
            row["kind"],
            row["question"],
            row["target"],
            side,
            row.get("controls", "-"),
        ]
        for m in METRICS:
            v = paired_values(row, m)
            vals.extend([transition(row, rt, m) for rt in ROUTES])
            vals.append(v["workspace"] - v["inline"])
        w.writerow(vals)
    return buf.getvalue().encode()


def literal_outputs(tokenizer):
    """Rebuild without the private vectors. Never present this as a native replay."""
    units, labels, delta = study.flip.load_panel(tokenizer)
    tok = study.st.tokenizer(tokenizer)
    replies = []
    for folder, keys in ((study.PRIOR, labels.keys() - delta.keys()), (HERE, delta.keys())):
        blob = (folder / "REPLIES.jsonl").read_bytes()
        receipt = json.loads((folder / "READBACK.json").read_bytes())
        need(sha(blob) == receipt["replies_sha256"], "literal answer identity")
        batch = load_rows(blob)
        need(study.score.index(batch).keys() == keys, "exact answer cohort")
        replies.extend(batch)
    report, obs = study.analyze(units, labels, replies, tok)
    need(len(obs) == 1280, "only full matched panel")
    cases = study.paired_rows(units, obs)
    reread = study.reading(cases)
    need(reread == (HERE / "READING.md").read_bytes(), "literal answer table")
    profiles = {k: report[k] for k in ("by_order", "route_transitions", "ordinal_patterns")}
    profiles["pairs"] = {k: {m: q[m] for m in METRICS} for k, q in report["pairs"].items()}
    return cases, profiles


def physical_table(report):
    lines = [
        "# Printed cells by frame and requested ordinal",
        "",
        "Within a printed platform row the first digit of the cell is the row (0 = upper),",
        "the second the requested slot (0 = first). Outer = 00 and 11; inner = 01 and 10.",
        "Each frame has 8 questions per cell. All = the same four frames combined.",
        "Cell values are first / bare / canonical + EOS, then caps and tied native tops.",
        "A cap or a tie is not a missing answer. Refer to [the full replies](READING.md).",
        "",
    ]
    for kind in KINDS[1:]:
        lines += [
            f"## {kind.capitalize()}",
            "",
            "| Route | Order | Frame | n per cell | 00 | 01 | 10 | 11 |",
            "|---|---|---|---:|---|---|---|---|",
        ]
        for rt in ROUTES:
            for order in ORDERS:
                name = f"{kind}/{rt}/{order}"
                for frame in ["all", "id0", "id1", "id2", "id3"]:
                    scope, pre, n = ("", "", 32) if frame == "all" else ("/by_id", frame + "/", 8)
                    cols = [rt, order, frame, str(n)]
                    for k in ("00", "01", "10", "11"):
                        t = report["physical"][name + scope][pre + k]
                        need(
                            t["observed"] == t["planned"] == t["native_vectors"] == n,
                            "physical cell",
                        )
                        tied = n - t["top_ties"].get("1", 0)
                        cols.append(f"{t['first']}/{t['bare']}/{t['literal']}; {t['cap']}, {tied}")
                    lines.append("| " + " | ".join(cols) + " |")
        lines.append("")
    return ("\n".join(lines)).encode()


def sensitivity(squares):
    """Positive response to the ordinal at *both* row positions, not success on both."""
    data = {}
    for kind in KINDS[1:]:
        sub = [x for x in squares if x["kind"] == kind]
        need(len(sub) == 64, "all platforms")
        for rt in ROUTES:
            for m in ("F", "G"):
                tally = Counter()
                for x in sub:
                    d = x[rt][m]
                    cue = d["cue"] > abs(d["interaction"])
                    bare = x[rt]["all_bare"]
                    tally[f"{int(cue)}{int(bare)}"] += 1
                data[f"{kind}/{rt}/{m}"] = dict(tally)
    return data


def save_files(blobs, output, check):
    for name, blob in blobs.items():
        target = output / name
        if check:
            need(not target.is_symlink() and target.read_bytes() == blob, "replay drift: " + name)
        else:
            with target.open("xb") as f:
                f.write(blob)
    return {k: sha(b) for k, b in blobs.items()}


def reports(tokenizer, analysis):
    cases, profile = literal_outputs(tokenizer)
    files = {"CONTRIBUTIONS.tsv": contributions(cases), "SCORES.json": study.pilot.pretty(profile)}
    if analysis is None:
        return files
    seal = json.loads((HERE / "EVIDENCE.json").read_bytes())["analysis"]
    for k, v in seal.items():
        need(sha((analysis / k).read_bytes()) == v, "frozen full analysis")
    report = json.loads((analysis / "REPORT.json").read_bytes())
    linked = load_rows((analysis / "JOINED.jsonl").read_bytes())
    need(
        sha(files["CONTRIBUTIONS.tsv"]) == sha(contributions(linked)),
        "same physical deltas with or without logits",
    )
    need(
        all(report[k] == profile[k] for k in ("by_order", "route_transitions", "ordinal_patterns")),
        "native vs token-only summaries",
    )
    need(
        all(report["pairs"][k][m] == d[m] for k, d in profile["pairs"].items() for m in METRICS),
        "all registered contrasts",
    )
    squares = load_rows((analysis / "SQUARES.jsonl").read_bytes())
    profile = {k: report[k] for k in ("ordinal_sensitivity", "probability", "ordinal_squares")}
    profile["positive_cue_both_orders_vs_all_bare"] = sensitivity(squares)
    profile["continuous"] = {
        k: {m: x for m, x in tab.items() if m not in METRICS}
        for k, tab in report["pairs"].items()
        if "/" not in k
        or k.endswith(("/matched", "/outside", "/inner_first", "/outer_first", "/distinct"))
    }
    files.update({"VECTORS.json": study.pilot.pretty(profile), "CELLS.md": physical_table(report)})
    return files


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--analysis", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    blobs = reports(a.tokenizer, a.analysis)
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
    print(json.dumps(save_files(blobs, a.out, a.verify_only), sort_keys=True))
