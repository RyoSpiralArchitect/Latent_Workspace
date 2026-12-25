"""Post-hoc fact transpositions in TAIL01. Compare next decisions only on equal prefixes."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_tail_followthrough as ft  # noqa: E402

ROOT = ft.ROOT
need = ft.need
SUPPLEMENT = "2ef74609dcf0c9fea96d12caf61e8d5e947643594be3e6777b813a00ed552b0e"
MASKS = "SWAP_KEYS.jsonl"
KEY_SHA = "60e1e2718e5c62f3445f167090b01cdd803d5e11db60ca3c9694e79c4c01a92b"


def signatures(support, inputs):
    native = {q["key"]: q for q in inputs}
    out = []
    for u in support:
        if u["log"] not in {"s2.1.10110101", "s2.1.10110110"}:
            continue
        a, b = [native[k] for k in u["keys"]]
        m = a["memory_ids"]
        need(
            m == b["memory_ids"]
            and m[29] == m[37] == 12143
            and {m[31], m[39]} == {8774, 8021}
            and u["platform"] in ("R", "T"),
            "not moon crossover",
        )
        blank = m.copy()
        blank[31] = blank[39] = None
        out.append(
            dict(
                layout=u["layout"],
                mem=ft.sha(ft.encode(m)),
                block=ft.sha(ft.encode(blank)),
                questions=ft.sha(ft.encode([a["query_ids"], b["query_ids"]])),
            )
        )
    need(len(out) == 64, "missing transpositions")
    return b"".join(map(ft.encode, out))


def odds(t):
    return ft.lp(t, "stone") - ft.lp(t, "fish")


def common(f, s):
    """Compare at divergence, never after. EOS and caps do not create another decision."""
    need(
        f["forced"] == s["forced"] and f["token_ids"][0] == s["token_ids"][0] == f["forced"],
        "different forced IDs",
    )
    for d, (a, b) in enumerate(zip(f["tail"], s["tail"], strict=False)):
        need(
            f["token_ids"][: d + 1] == s["token_ids"][: d + 1]
            and a["top"] == f["token_ids"][d + 1]
            and b["top"] == s["token_ids"][d + 1],
            "prefix drift",
        )
        x, y = odds(a), odds(b)
        same = a["top"] == b["top"]
        yield dict(
            free_step=d + 1,
            fish_top=a["top"],
            stone_top=b["top"],
            fish_h=x,
            stone_h=y,
            assignment=y - x,
            separates=int(y > 0 > x),
            mass_f=sum(math.exp(ft.lp(a, w)) for w in ("fish", "stone")),
            mass_s=sum(math.exp(ft.lp(b, w)) for w in ("fish", "stone")),
            tie=int(max(a["ties"], b["ties"]) > 1),
            same_top=int(same),
        )
        if not same or a["top"] == 2:
            return
    need(len(s["token_ids"]) == len(f["token_ids"]) == 24, "unexplained truncation")


def assembly(support, ctx, keys, seq):
    buckets = defaultdict(dict)
    for k in keys:
        i = k["layout"]
        u = support[i]
        need(ctx[i]["memory"] == k["mem"] and u["layout"] == i, "layout drift")
        slot = (u["platform"], u["words"][1])
        pool = buckets[k["block"]]
        need(slot not in pool and u["words"][0] == "moon", "duplicate slot")
        pool[slot] = k
    need(len(buckets) == 16, "unbalanced background")
    swaps = []
    common_steps = []
    for bg, pool in buckets.items():
        need(
            set(pool) == {(p, w) for p in ("R", "T") for w in ("fish", "stone")}
            and pool["R", "fish"]["mem"] == pool["T", "stone"]["mem"]
            and pool["T", "fish"]["mem"] == pool["R", "stone"]["mem"]
            and pool["R", "fish"]["mem"] != pool["R", "stone"]["mem"],
            "unbalanced memory",
        )
        for platform in ("R", "T"):
            f, s = (pool[platform, w] for w in ("fish", "stone"))
            i, j = f["layout"], s["layout"]
            uf, us = support[i], support[j]
            need(
                f["questions"] == s["questions"]
                and uf["log"] != us["log"]
                and all(uf[z] == us[z] for z in ("platform", "nd", "row", "gap"))
                and ctx[i]["other"][1] == "stone"
                and ctx[j]["other"][1] == "fish",
                "address or row changed",
            )
            for c, form in enumerate(ft.FORMS):
                a, b, x, y = (seq[u * 8 + 2 * c + q] for q in (0, 1) for u in (i, j))
                need(
                    {z["forced"] for z in (a, b, x, y)} == {ft.DIRECTIONS["moon"][c]}
                    and a["token_ids"] == b["token_ids"] == [x["forced"], 2],
                    "Q1 or prefix changed",
                )
                match = list(common(x, y))
                last = match[-1]
                af, bs = odds(a["tail"][0]), odds(b["tail"][0])
                n = match[0]
                equal = x["token_ids"] == y["token_ids"]
                need(
                    equal == bool(last["same_top"]) and equal == (x["text"] == y["text"]),
                    "different text and token agreement",
                )
                row = dict(
                    pair=len(swaps),
                    background=bg,
                    platform=platform,
                    gap=uf["gap"],
                    row=uf["row"],
                    nd=uf["nd"],
                    form=form,
                    fish_layout=i,
                    stone_layout=j,
                    fish_q2=x["index"],
                    stone_q2=y["index"],
                    ask1_fish=af,
                    ask1_stone=bs,
                    ask2_fish=n["fish_h"],
                    ask2_stone=n["stone_h"],
                    assignment1=bs - af,
                    assignment2=n["assignment"],
                    interaction=n["assignment"] - (bs - af),
                    sep1=int(bs > 0 > af),
                    sep2=n["separates"],
                    tied=n["tie"],
                    same_next=n["same_top"],
                    same_complete=int(equal and x["stop_reason"] == "eos"),
                    same_seen=int(equal),
                    same_long=int(equal and n["fish_top"] != 2),
                    both_stop=int(n["fish_top"] == n["stone_top"] == 2),
                    both_extend=int(n["fish_top"] != 2 and n["stone_top"] != 2),
                    first_difference=0 if equal else last["free_step"],
                    fish_stop=x["stop_reason"],
                    stone_stop=y["stop_reason"],
                    text_fish=json.dumps(x["text"]),
                    text_stone=json.dumps(y["text"]),
                )
                swaps.append(row)
                common_steps.extend(dict(pair=row["pair"], **z) for z in match)
    return swaps, common_steps


def summary(rows, steps):
    def agg(rs):
        return dict(
            n=len(rs),
            **{
                k: ft.describe([r[k] for r in rs])
                for k in ("assignment1", "assignment2", "interaction")
            },
            **{
                k: sum(r[k] for r in rs)
                for k in (
                    "sep1",
                    "sep2",
                    "tied",
                    "same_next",
                    "same_complete",
                    "same_seen",
                    "same_long",
                    "both_stop",
                    "both_extend",
                )
            },
            first_difference=Counter(r["first_difference"] for r in rs),
        )

    labels = {"all": agg(rows), "untied": agg([r for r in rows if not r["tied"]])}
    for key in ("form", "platform", "gap", "row"):
        for label in sorted({r[key] for r in rows}):
            labels[key + "_" + label] = agg([r for r in rows if r[key] == label])
    stages = {}
    for d in range(1, 24):
        s = [z for z in steps if z["free_step"] == d]
        if s:
            stages[d] = dict(
                n=len(s),
                separate=sum(z["separates"] for z in s),
                positive=sum(z["assignment"] > 0 for z in s),
                matching=sum(z["same_top"] for z in s),
                tied=sum(z["tie"] for z in s),
            )
    return dict(
        groups=labels,
        stages=stages,
        backgrounds=ft.describe(
            [
                mean(r["interaction"] for r in rows if r["background"] == b)
                for b in sorted({r["background"] for r in rows})
            ]
        ),
    )


def products(parent=None, root=ROOT):
    follow = ft.products(parent, root)
    need(
        ft.sha(follow["FOLLOWUP.json"]) == SUPPLEMENT
        and all((root / key).read_bytes() == raw for key, raw in follow.items()),
        "wrong followup",
    )

    def read(raw):
        return list(map(json.loads, raw.splitlines()))

    support = read((root / "SUPPORT.jsonl").read_bytes())
    ctx = read(follow[ft.MEMORY])
    seq = read((root / "RESPONSES.jsonl").read_bytes())
    if parent:
        stamp = json.loads((root / "FINISHED.json").read_bytes())
        keys = signatures(support, read(ft.pinned(parent / "rows.jsonl", stamp["prompts"])))
    else:
        keys = ft.pinned(root / MASKS, KEY_SHA)
    need(ft.sha(keys) == KEY_SHA, "signature drift")
    swaps, steps = assembly(support, ctx, read(keys), seq)
    files = {MASKS: keys, "SWAPS.tsv": ft.table(swaps), "COMMON.tsv": ft.table(steps)}
    stats = summary(swaps, steps)
    # Two contrasts over the same four observations, not two experiments.
    vs = json.loads(follow["FOLLOWUP.json"])["crossover"]["groups"]["all"]
    for key in ("interaction", "assignment1", "assignment2"):
        need(
            math.isclose(
                stats["groups"]["all"][key]["mean"],
                vs[key.replace("assignment", "address")]["mean"],
                abs_tol=1e-12,
            ),
            "unbalanced crossover",
        )
    stats.update(
        phase="post_hoc_same_panel",
        prior=SUPPLEMENT,
        files={k: ft.sha(v) for k, v in files.items()},
    )
    files["SWAPS.json"] = ft.encode(stats, pretty=True)
    return files


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parent", type=Path)
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    need(args.verify_only or args.parent, "private ledger required to write")
    files = products(args.parent)
    if not args.verify_only:
        need(not any((ROOT / k).exists() for k in files), "outputs already exist")
        for key, raw in files.items():
            with (ROOT / key).open("xb") as fp:
                fp.write(raw)
    need(all((ROOT / k).read_bytes() == b for k, b in files.items()), "swap replay")
    print(json.dumps({k: ft.sha(b) for k, b in files.items()}, sort_keys=True))
