"""Paired decodes, literal word boundaries and four-cell readings of closed SEP01 only."""

import argparse
import csv
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_separator as main  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

ROOT = main.ROOT
MARK = {"fish": "F", "stone": "S", "none": "-", "other": "-", "eos": "E"}
ORDER = (("upper", "fish"), ("upper", "stone"), ("lower", "fish"), ("lower", "stone"))
NAMES = {
    "FSFS": "addressed",
    "SFSF": "opposite",
    "FSSF": "upper",
    "SFFS": "lower",
    "FFFF": "fish",
    "SSSS": "stone",
}


def kind(pattern):
    need(len(pattern) == 4 and set(pattern) <= set("FSE-"), "invalid square")
    return NAMES.get(pattern, "other_candidate_mix" if set(pattern) <= set("FS") else "incomplete")


def surface(suffix):
    hit = re.match(r"\s*(fish|stone)\b", suffix, re.IGNORECASE)
    return hit.group(1).lower() if hit else "none"


def difference(a, b):
    """One-based position among free decisions. Include EOS but not supplied IDs."""
    need(a["forced"] == b["forced"] and len(a["forced"]) == 2, "fixed start")
    x, y = a["token_ids"][2:], b["token_ids"][2:]
    for i, (p, q) in enumerate(zip(x, y), 1):
        if p != q:
            if p == 2 or q == 2:
                return i, "Q1_eos" if p == 2 else "Q2_eos"
            return i, "different_continuation"
    need(x == y and a["stop_reason"] == b["stop_reason"], "unaccounted truncation")
    return 0, "same_to_eos" if x[-1] == 2 else "same_to_cap"


def load():
    ev = json.loads((ROOT / "EVIDENCE.json").read_bytes())
    for name in ("RESPONSES.jsonl", "PATHS.tsv", "SCORES.json"):
        need(sha((ROOT / name).read_bytes()) == ev["products"][name], "closed evidence")
    grid, prior = main.prior_grid()
    with (ROOT / "PATHS.tsv").open(newline="", encoding="utf-8") as fp:
        paths = list(csv.DictReader(fp, delimiter="\t", quoting=csv.QUOTE_NONE))
    seq = [json.loads(x) for x in (ROOT / "RESPONSES.jsonl").read_bytes().splitlines()]
    rows = []
    for g, r, x in zip(grid, paths, seq, strict=True):
        main.match(g, x, prior)
        need(
            int(r["index"]) == x["index"] == len(rows)
            and json.loads(r["reply"]) == x["text"]
            and x["text"].startswith(json.loads(r["fixed"]))
            and int(r["top"]) == x["token_ids"][2],
            "path alignment",
        )
        text = x["text"][len(json.loads(r["fixed"])) :]
        rows.append(
            dict(
                g,
                x=x,
                r=r,
                surface=surface(text),
                initial=MARK[r["choice"]],
                ending=x["stop_reason"],
            )
        )
    need(len(rows) == 768, "all completions")
    return ev, rows


def ordinal(rows):
    output = []
    for a, b in zip(rows[::2], rows[1::2], strict=True):
        need(
            a["ask"] == 1
            and b["ask"] == 2
            and all(
                a[k] == b[k]
                for k in ("layout", "word", "separator", "platform", "memory", "second", "row")
            ),
            "question pair",
        )
        i, kind_of_diff = difference(a["x"], b["x"])
        r, s = a["r"], b["r"]
        output.append(
            dict(
                q1=a["index"],
                q2=b["index"],
                background=a["background"],
                layout=a["layout"],
                platform=a["platform"],
                row=a["row"],
                gap=a["gap"],
                second=a["second"],
                form=r["form"],
                sep=r["sep"],
                old_q2=s["prior"],
                first_divergence=i,
                reason=kind_of_diff,
                stop=a["ending"] + "->" + b["ending"],
                free_tokens=r["n_free"] + "->" + s["n_free"],
                choice=a["initial"] + b["initial"],
                mention=MARK[r["first_mention"]] + MARK[s["first_mention"]],
                literal=MARK[a["surface"]] + MARK[b["surface"]],
                target_log_ratio_change=float(s["d"]) - float(r["d"]),
                mass_change=float(s["mass"]) - float(r["mass"]),
                eos_change=float(s["p_eos"]) - float(r["p_eos"]),
            )
        )
    return output


def squares(rows):
    blocks = defaultdict(dict)
    for z in rows:
        sub = blocks[z["background"], z["r"]["form"], z["r"]["sep"], z["ask"]]
        key = (z["row"], z["second"])
        need(key not in sub, "duplicate square corner")
        sub[key] = z
    items = []
    for (bg, form, sep, q), corners in blocks.items():
        need(set(corners) == set(ORDER), "four corners")
        cells = [corners[k] for k in ORDER]
        a, b, c, d = cells
        need(
            a["platform"] == b["platform"] != c["platform"] == d["platform"]
            and a["memory"] == d["memory"] != b["memory"] == c["memory"]
            and len({x["gap"] for x in cells}) == 1
            and a["key"] != b["key"],
            "address and content axes",
        )
        mark = "".join(x["initial"] for x in cells)
        literal = "".join(MARK[x["surface"]] for x in cells)
        mentions = "".join(MARK[x["r"]["first_mention"]] for x in cells)
        items.append(
            dict(
                background=bg,
                gap=a["gap"],
                form=form,
                sep=sep,
                ask=q,
                upper_platform=a["platform"],
                indices=",".join(str(x["index"]) for x in cells),
                replayed=sum(x["replay"] for x in cells),
                tied=sum(int(x["r"]["tied"]) for x in cells),
                capped=sum(x["ending"] == "length" for x in cells),
                tokens=mark,
                pattern=kind(mark),
                literal=literal,
                first_mentions=mentions,
                strict_h=int(all(float(x["r"]["d"]) > 0 for x in cells)),
                min_mass=min(float(x["r"]["mass"]) for x in cells),
                min_log_ratio=min(float(x["r"]["d"]) for x in cells),
                max_rank=max(int(x["r"]["rank"]) for x in cells),
            )
        )
    need(len(items) == 192, "square census")
    return items


def compare_squares(part):
    pairs = defaultdict(dict)
    for x in part:
        k = x["background"], x["form"]
        need(x["ask"] not in pairs[k], "duplicate square question")
        pairs[k][x["ask"]] = x
    need(len(pairs) == 32 and all(len(y) == 2 for y in pairs.values()), "square pairs")

    def transitions(sub):
        counts = Counter(
            (int(y[1]["pattern"] == "addressed"), int(y[2]["pattern"] == "addressed")) for y in sub
        )
        return {f"{a}->{b}": counts[a, b] for a in range(2) for b in range(2)}

    out = dict(
        all=transitions(pairs.values()),
        q2_none_replayed=transitions([y for y in pairs.values() if not y[2]["replayed"]]),
        no_tie_both=transitions(
            [y for y in pairs.values() if not y[1]["tied"] and not y[2]["tied"]]
        ),
    )
    for j in (1, 2):
        y = [a[j] for a in pairs.values()]
        hits = [r for r in y if r["pattern"] == "addressed"]
        out["Q" + str(j)] = dict(
            pattern=Counter(r["pattern"] for r in y),
            literal=Counter(kind(r["literal"]) for r in y),
            first_mentions=Counter(kind(r["first_mentions"]) for r in y),
            strict_h=sum(r["strict_h"] for r in y),
            backgrounds_with_any_hit=len({r["background"] for r in hits}),
            backgrounds_with_both=sum(
                v == 2 for v in Counter(r["background"] for r in hits).values()
            ),
            by_form=Counter(r["form"] for r in hits),
            no_caps=sum(not r["capped"] for r in y),
        )
    return out


def metrics(rows, sub):
    out = dict(
        first_change=Counter(t["first_divergence"] for t in sub),
        reason=Counter(t["reason"] for t in sub),
        stop=Counter(t["stop"] for t in sub),
    )
    for k in ("mass_change", "target_log_ratio_change", "eos_change"):
        v = [x[k] for x in sub]
        out[k] = dict(mean=mean(v), median=median(v), positive=sum(z > 0 for z in v))
    for j in (1, 2):
        a = [x for x in rows if x["ask"] == j]
        hits = [x for x in a if x["surface"] == x["second"]]
        out[f"Q{j}"] = dict(
            literal=Counter(x["surface"] for x in a),
            literal_follows=len(hits),
            literal_extra=sum(x["r"]["choice"] != x["second"] for x in hits),
            token_only=sum(
                x["r"]["choice"] == x["second"] and x["surface"] != x["second"] for x in a
            ),
        )
    return out


def products():
    ev, rows = load()
    pairs = ordinal(rows)
    sq = squares(rows)
    out = dict(terminal=ev["terminal"], ordinal_pairs=len(pairs), squares=len(sq), backgrounds=16)
    for s in main.SEPS:
        a = [t for t in pairs if t["sep"] == s]
        p = [t for t in sq if t["sep"] == s]
        need(len(p) == 64 and len(a) == 128, "balanced comparisons")
        out[s] = dict(
            pairs=metrics([x for x in rows if x["r"]["sep"] == s], a), squares=compare_squares(p)
        )
    return {
        "SQUARES.tsv": main.table(sq),
        "ORDINAL.tsv": main.table(pairs),
        "SECONDARY.json": main.render(out),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    outputs = products()
    if not args.verify_only:
        need(not any((ROOT / k).exists() for k in outputs), "would overwrite secondary evidence")
        for k, v in outputs.items():
            with (ROOT / k).open("xb") as f:
                f.write(v)
    need(
        all((ROOT / k).read_bytes() == v for k, v in outputs.items()), "different secondary reading"
    )
    print(json.dumps({k: sha(v) for k, v in outputs.items()}))
