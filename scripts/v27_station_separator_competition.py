"""Post hoc: split which word wins from competition with every other next ID.

Use only closed SEP01 observations and pre-existing RELAY01 clean answers.
Not a classifier or a prescription for changing decoding.
"""

import argparse
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_separator as a  # noqa: E402
import numpy as np  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

ROOT = a.ROOT
CLEAN = ROOT.parent / "v27_station02_relay01_20261221" / "CASES.tsv"
CLEAN_SHA = "b6cfcdd1b5e27b6cf34dd57e6de9201e07bc3ebda727f53c32daeec374378af7"
PRIMARY = [8774, 23552, 8021, 12543]
EXTENDED = PRIMARY + [17251, 10734]
AS = 1158


def tab(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def strongest(v, ids):
    other = v.copy()
    other[ids] = -np.inf
    oid = int(other.argmax())
    return oid, int((other == other[oid]).sum()), float(other[oid])


def probe(v, word):
    best = max(float(v[k]) for k in a.IDS[word])
    rival, ties, price = strongest(v, PRIMARY)
    wide_other = strongest(v, EXTENDED)[2]
    bare = 17251 if word == "fish" else 10734
    return dict(
        other_id=rival,
        other_ties=ties,
        other_logit=price,
        as_logit=float(v[AS]),
        bare_word_logit=float(v[bare]),
        wide_other=wide_other,
        lead=best - price,
        wide_lead=max(best, float(v[bare])) - wide_other,
    )


def sources():
    need(sha(CLEAN.read_bytes()) == CLEAN_SHA, "RELAY01 clean pin")
    clean = {}
    for x in tab(CLEAN):
        if x["site"] == "clean" and 8 <= int(x["block"]) < 40:
            i = int(x["block"]) * 2 + int(x["gap"] == "B")
            need(i not in clean, "clean uniqueness")
            clean[i] = x
    need(set(clean) == set(range(16, 80)), "natural support")
    return clean


def extract(raw, grids, seq):
    end = json.loads((ROOT / "FINISHED.json").read_bytes())
    body = (raw / "PULSES.jsonl").read_bytes()
    need(sha(body) == end["files"]["PULSES.jsonl"]["sha256"], "raw vector file")
    rows = []
    for g, x, blob in zip(grids, seq, body.splitlines(), strict=True):
        if g["separator"] != 29493:
            continue
        y = json.loads(blob)
        vec = a.native.pilot.vector(y["first"]).astype(float)
        need(
            g["index"] == x["index"] == y["index"]
            and y["tail"] == x["tail"]
            and y["first"]["sha256"] == x["tail"][0]["sha256"],
            "vector provenance",
        )
        rows.append(dict(index=g["index"], **probe(vec, g["second"])))
    return b"".join(a.encoded(r) for r in rows)


def link(grids, seq, heads, clean):
    cases = []
    for g, x in zip(grids, seq, strict=True):
        if g["separator"] != 29493:
            continue
        obs = clean[g["layout"]]
        r = heads[len(cases)]
        need(
            all(obs[k] == g[k] for k in ("platform", "log", "row", "gap", "nd"))
            and obs["one"] == "moon"
            and obs["two"] == g["second"]
            and r["index"] == g["index"] == x["index"]
            and x["key"] == g["key"]
            and x["forced"] == [g["word"], 29493],
            "clean join",
        )
        z = x["tail"][0]
        word = g["second"]
        best = max(z["logits"][word], z["logits"][word.title()])
        foil = a.OTHER[word]
        foil_best = max(z["logits"][foil], z["logits"][foil.title()])
        rival = r["other_logit"]
        need(
            z["max"] == max(best, foil_best, rival)
            and r["lead"] == best - rival
            and r["wide_lead"] == max(best, r["bare_word_logit"]) - r["wide_other"]
            and rival >= r["wide_other"] >= r["as_logit"]
            and rival >= r["bare_word_logit"],
            "competition",
        )
        if z["top"] not in PRIMARY:
            need(z["top"] == r["other_id"], "rival index")
        if r["other_id"] == AS:
            need(rival == r["as_logit"], "as score")
        cases.append(
            dict(
                index=g["index"],
                layout=g["layout"],
                background=g["background"],
                row=g["row"],
                platform=g["platform"],
                word=word,
                form="lower" if g["word"] == 12143 else "title",
                ask=g["ask"],
                natural=obs["text" + str(g["ask"])],
                clean_first=int(obs["bare1"]),
                prior=a.panel.LABELS[g["chosen"]],
                top=z["top"],
                hit=int(z["top"] in a.IDS[word]),
                other_id=r["other_id"],
                mass=sum(math.exp(a.word_logprob(z, w)) for w in a.IDS),
                as_prob=math.exp(r["as_logit"] - z["z"]),
                best_vs_other=r["lead"],
                best_vs_as=best - r["as_logit"],
                expanded_vs_other=r["wide_lead"],
                case_gap=z["logits"][word.title()] - z["logits"][word],
                end=x["stop_reason"],
            )
        )
    need(len(cases) == len(heads) == 256, "comma census")
    return cases


def summary(cases):
    result = {}
    for i, k in enumerate(("lower_Q1", "lower_Q2", "title_Q1", "title_Q2")):
        sub = cases[i::4]
        need(
            len(sub) == 64 and all((x["form"] + "_Q" + str(x["ask"])) == k for x in sub),
            "comma order",
        )
        result[k] = dict(
            top=Counter(r["top"] for r in sub),
            prior=Counter(r["prior"] for r in sub),
            hit=sum(r["hit"] for r in sub),
            capped=sum(r["end"] == "length" for r in sub),
            mean_mass=mean(r["mass"] for r in sub),
            mean_as=mean(r["as_prob"] for r in sub),
            lead=a.stats([r["best_vs_other"] for r in sub]),
            clean_first={
                name: dict(n=len(branch), hit=sum(r["hit"] for r in branch))
                for name, j in (("retained", 1), ("missed", 0))
                if (branch := [r for r in sub if r["clean_first"] == j])
            },
        )
    for first, last, k in [
        (0, 1, "question_lower"),
        (2, 3, "question_title"),
        (0, 2, "case_Q1"),
        (1, 3, "case_Q2"),
    ]:
        pairs = list(zip(cases[first::4], cases[last::4], strict=True))
        need(
            all(x["layout"] == y["layout"] and x["word"] == y["word"] for x, y in pairs),
            "layout link",
        )
        result[k] = {
            name: a.stats([y[name] - x[name] for x, y in pairs])
            for name in (
                "mass",
                "as_prob",
                "best_vs_other",
                "expanded_vs_other",
                "best_vs_as",
                "case_gap",
            )
        }
    return result


def products(folder=None):
    ev = json.loads((ROOT / "EVIDENCE.json").read_bytes())
    need(
        sha((ROOT / "FINISHED.json").read_bytes()) == ev["terminal"]
        and sha((ROOT / "RESPONSES.jsonl").read_bytes()) == ev["products"]["RESPONSES.jsonl"],
        "closed run",
    )
    grids, _ = a.prior_grid()
    seq = list(map(json.loads, (ROOT / "RESPONSES.jsonl").read_bytes().splitlines()))
    projection = "COMMA_HEAD.jsonl"
    data = extract(folder, grids, seq) if folder else (ROOT / projection).read_bytes()
    cases = link(grids, seq, list(map(json.loads, data.splitlines())), sources())
    out = dict(
        terminal=ev["terminal"],
        post_hoc=True,
        raw=ev["pulses"],
        clean=CLEAN_SHA,
        heads=sha(data),
        **summary(cases),
    )
    return {projection: data, "COMMA.tsv": a.table(cases), "COMPETITION.json": a.render(out)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    need(args.verify_only or args.folder, "raw data for extraction")
    files = products(args.folder)
    if not args.verify_only:
        need(not any((ROOT / k).exists() for k in files), "no overwrite")
        for k, v in files.items():
            with (ROOT / k).open("xb") as f:
                f.write(v)
    need(all((ROOT / k).read_bytes() == v for k, v in files.items()), "projection evidence")
    print(json.dumps({k: sha(v) for k, v in files.items()}))
