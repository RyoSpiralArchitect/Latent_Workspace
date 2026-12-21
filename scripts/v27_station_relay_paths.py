"""Post-hoc: paired transfer order, tie sensitivity and support for observed endings."""

import argparse
import csv
import io
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_relay_context as context  # noqa: E402

a = context.a
ROOT = context.ROOT
SITES = ("memory", "query", "end")
KEYS = ("bare", "pooled", "untied", "strict", "literal")


def success(x, k):
    one, two = x["a"], x["b"]
    ok = one["bare"] and two["bare"]
    unique = not (one["tie"] or two["tie"])
    sign = x["weak"] > 0
    return dict(
        bare=ok,
        pooled=ok and sign,
        untied=ok and unique,
        strict=ok and sign and unique,
        literal=one["literal"] and two["literal"],
    )[k]


def classify(q, e):
    i, j = q.find("1"), e.find("1")
    if i < 0:
        return "both_missing" if j < 0 else "query_missing"
    if j < 0:
        return "end_missing"
    return "query_earlier" if i < j else "end_earlier" if j < i else "same_sample"


def join(bits):
    m, q = bits["memory"], bits["query"]
    if m.rfind("1") >= q.find("1"):
        return "overlap"
    return "gap" if m.rfind("1") + 1 < q.find("1") else "adjacent"


def census(groups, tokenizer):
    blob = (ROOT / "TAILS.tsv").read_bytes()
    a.need(
        a.sha(blob) == "8a0b4e1aefa0aead573a7f9a4f219aed315e26b8b24c27a499e76dac7a2099f3",
        "matched tail input",
    )
    tasks = a.selection.prior.a.inp.build(tokenizer)[2]
    alias = {}
    for i, u in enumerate(groups):
        m = tasks[u["keys"][0]]["memory_ids"]
        s = int(u["side"])
        target, other = ([m[29 + 8 * line], m[31 + 8 * line]] for line in (s, 1 - s))
        a.need(
            [a.p.IDS[w] for w in u["words"]] == target
            and target[1] not in other
            and len(set(target + other)) == u["distinct"],
            "printed word identity",
        )
        alias[i] = target[0] in other
    endings = {}
    for row in csv.DictReader(io.StringIO(blob.decode()), delimiter="\t", quoting=csv.QUOTE_NONE):
        if row["both_words"] == "0" or row["emitted"] != "1":
            continue
        key = int(row["block"]), row["gap"]
        val = row["end2"] in ("extra", "cap")
        a.need(endings.setdefault(key, val) == val, "form agreement")
    a.need(len(endings) == 91, "observed support")
    return alias, Counter(
        f"{'repeat' if alias[i] else 'unique'}_{'extend' if val else 'short'}"
        for (i, g), val in endings.items()
    )


def products(path):
    data = (ROOT / a.PROBES).read_bytes()
    group = (ROOT / "GROUPS.jsonl").read_bytes()
    a.need(a.sha(data) == a.COMPACT and a.sha(group) == a.run.SELECTION, "compact inputs")
    obs = list(map(json.loads, data.splitlines()))
    u = list(map(json.loads, group.splitlines()))
    alias, ending = census(u, path)
    tok = a.run.base.pilot.form.tokenizer(path)
    paths = []
    counts = {key: Counter() for key in KEYS}
    for i, g in enumerate(u):
        if a.cohort(g) != "index":
            continue
        start = i * a.WIDTH
        t = a.inspect_block(tok, obs[start : start + a.WIDTH], start)
        bench = {(s, d): a.pair(t, g["words"], s, d, 1) for s in SITES for d in a.p.DEPTHS}
        series = {}
        for key in KEYS:
            z = {s: "".join(str(int(success(bench[s, d], key))) for d in a.p.DEPTHS) for s in SITES}
            counts[key][classify(z["query"], z["end"])] += 1
            series[key] = z
        bits = series["bare"]
        a.need(
            "01" not in bits["memory"]
            and all("10" not in bits[s] for s in ("query", "end"))
            and all("1" in bits[s] for s in SITES),
            "observed discrete pattern",
        )

        def replies(s, d, offset):
            return " / ".join(t[s, d, r]["text"] for r in (offset, offset + 1))

        atcut = "".join(
            str(int(success(a.pair(t, g["words"], s, 4, 1), "bare"))) for s in ("service", "facts")
        )
        paths.append(
            dict(
                block=i,
                log=g["log"],
                platform=g["platform"],
                nd=g["nd"],
                words=g["words"],
                repeats=alias[i],
                A=replies("clean", 0, 0),
                B=replies("clean", 0, 2),
                cut=atcut,
                series=series,
                handoff=join(bits),
                end28=replies("end", 28, 2),
            )
        )
    summary = dict(
        paths=paths,
        order=counts,
        earliest_sampled_depth=list(a.p.DEPTHS),
        endings=ending,
        service_facts=Counter(p["cut"] for p in paths),
        handoff=Counter(p["handoff"] for p in paths),
    )
    return {
        "PATHS.json": (json.dumps(summary, sort_keys=True, indent=2) + "\n").encode(),
        "READING.md": render(paths).encode(),
    }


def render(paths):
    out = [
        """# The twenty lower-first losses, one block at a time

[Results](README.md) · [Every score](CASES.tsv) · [Per-case sensitivity](PATHS.json) · """
        """[Fields](FIELDS.md)

Each entry in A, B and end28 gives the **actual first / second replies**,
preserving case and punctuation (all ended with EOS). A and B are
unaltered; end28 borrows just A's final prompt state for B at depth 28.
A dagger marks a first word also printed on the other platform. The
second word is always unique to this platform. Block numbers start at 0.

S/F gives success after the service slice alone, then the facts slice
alone at depth 4. The remaining bit strings show **both answers bare**
for B receiving A's states after **4, 12, 16, 20, 24, 28** blocks,
in that order. A 1 in memory and a 1 in query at the same column need
not concern the same hybrid: their complementary matches are in the
opposite direction. See [the control design](FIELDS.md).

| Block | Log · platform · ND | Printed pair | A | B | S/F | Memory | Query | End | end28 |
|---:|---|---|---|---|---|---|---|---|---|"""
    ]
    for p in paths:
        w = p["words"]
        z = p["series"]["bare"]
        fields = [
            p["block"],
            f"{p['log']} · {p['platform']} · {p['nd']}",
            f"{w[0]}{'†' if p['repeats'] else ''}, {w[1]}",
            p["A"],
            p["B"],
            p["cut"],
            z["memory"],
            z["query"],
            z["end"],
            p["end28"],
        ]
        out.append("| " + " | ".join(f"`{x}`" for x in fields) + " |")
    out.append("""
[PATHS](PATHS.json) reports the first sampled success for query vs
end. Bare is the planned measure. Additional checks require both forms
pooled in favor of each answer (pooled), no top tie on either answer
(untied), both safeguards (strict), or exact lowercase answers (literal).
Missing means no observed success on this grid; it is not a later layer.
The gap/overlap classification applies only to the observed bare curves:
at least one sampled depth with neither region sufficient between their
successes, or at least one with both sufficient separately. Adjacent means
neither happens on this grid. Nothing is interpolated between probes.""")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    files = products(args.tokenizer)
    for k, v in files.items():
        if not args.verify_only:
            with (ROOT / k).open("xb") as f:
                f.write(v)
        a.need((ROOT / k).read_bytes() == v, "paired paths")
    print(json.dumps({k: a.sha(v) for k, v in files.items()}, sort_keys=True))
