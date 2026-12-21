"""Additional descriptive checks on RELAY01. No inference or panel expansion."""

import argparse
import csv
import io
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_relay as a  # noqa: E402

ROOT = a.ROOT
PRIOR = a.selection.prior.PLAN
PAIRS = "fb42169d7444eba1ac551730ee9b8fe07b49b4e4d998a5cf72db4a4cdf6e90d2"


def read_rows(name, digest):
    blob = (PRIOR / name).read_bytes()
    a.need(a.sha(blob) == digest, "historical table changed")
    return {s["key"]: s for s in map(json.loads, blob.splitlines())}


def context(groups, tok):
    data = (PRIOR / "PAIRS.tsv").read_bytes()
    a.need(a.sha(data) == PAIRS, "historical pairs")
    replies = read_rows("REPLIES.jsonl", a.selection.prior.REPLIES)
    metrics = read_rows("FIRST_METRICS.jsonl", a.selection.prior.FIRST)
    routes = {"inline": {}, "workspace": {}}
    for row in csv.DictReader(io.StringIO(data.decode()), delimiter="\t"):
        match = tuple(row[k] for k in ("log", "question", "target", "site", "fact_flip", "ND"))
        bucket = routes[row["route"]]
        a.need(match not in bucket, "unique historical layout")
        bucket[match] = row
    a.need(
        routes["inline"].keys() == routes["workspace"].keys() and len(routes["inline"]) == 1024,
        "physical pairing",
    )
    identity = {r["key_A"]: m for m, r in routes["workspace"].items()}
    view = defaultdict(list)
    for i, u in enumerate(groups):
        for gap_idx, gap in enumerate(a.GAPS):
            for rt, bank in routes.items():
                one = []
                for j in range(2):
                    m = identity[u["keys"][j]]
                    a.need(
                        m[0] == u["log"]
                        and m[2] == u["words"][j]
                        and m[3] == u["side"] + str(j)
                        and m[5] == u["nd"],
                        "query, slot, and physical prefix",
                    )
                    k = bank[m]["key_" + gap]
                    a.need(rt == "inline" or k == u["keys"][2 * gap_idx + j], "join both gaps")
                    reply = replies[k]
                    text = a.decode(tok, reply["token_ids"], reply["stop_reason"])
                    s = u["words"][j]
                    t = metrics[k]
                    bare = reply["stop_reason"] == "eos" and text in (s, s.title())
                    a.need(
                        int(bank[m]["bare_AB"][gap_idx]) == int(bare)
                        and reply["token_ids"][0] == t["top_id"],
                        "historical endpoints",
                    )
                    one.append(
                        dict(
                            h=t["G"] * (1 if j else -1),
                            bare=bare,
                            text=text,
                            first=a.isword(t["top_id"], s),
                            mass=t["p_target"] + t["p_neighbor"],
                        )
                    )
                c, p, w = a.axes(one[0]["h"], one[1]["h"])
                view[a.cohort(u), rt, gap].append(dict(i=i, C=c, P=p, weak=w, q=one))
    stats = []
    for (tag, rt, gap), z in sorted(view.items()):
        a.need(len(z) == 20, "route denominator")
        stats.append(
            dict(
                cohort=tag,
                route=rt,
                gap=gap,
                n=len(z),
                first=[sum(v["q"][j]["first"] for v in z) for j in (0, 1)],
                bare=[sum(v["q"][j]["bare"] for v in z) for j in (0, 1)],
                mass=[mean(v["q"][j]["mass"] for v in z) for j in (0, 1)],
                both=sum(all(x["bare"] for x in v["q"]) for v in z),
                cue_positive=sum(v["C"] > 0 for v in z),
                **{k: mean(v[k] for v in z) for k in ("C", "P", "weak")},
            )
        )
    return stats, view


def ending(ids, stop):
    if stop == "length":
        return "cap"
    if ids[1:] == [2]:
        return "eos"
    if ids[1:] == [a.p.IDS["."], 2]:
        return "period"
    return "extra"


def transitions(view):
    rows = []
    for tag in a.COHORTS:
        for rt in ("inline", "workspace"):
            z = list(zip(view[tag, rt, "A"], view[tag, rt, "B"], strict=True))
            a.need(all(x["i"] == y["i"] for x, y in z), "paired layouts")
            rows.append(
                dict(
                    cohort=tag,
                    route=rt,
                    first_bare_AB=Counter(
                        f"{int(x['q'][0]['bare'])}{int(y['q'][0]['bare'])}" for x, y in z
                    ),
                    cue_down_preference_up=sum(x["C"] > y["C"] and x["P"] < y["P"] for x, y in z),
                    same_lowered_first=sum(
                        x["q"][0]["text"].lower() == y["q"][0]["text"].lower() for x, y in z
                    ),
                )
            )
    return rows


def enumerate_tails(obs, groups, tok):
    """Collect owners only once. A shared first vector is not a shared tail."""
    stop = defaultdict(Counter)
    owners = defaultdict(dict)
    caps = []
    for group, u in enumerate(groups):
        for op, row in zip(
            a.p.operations(), obs[group * a.WIDTH : (group + 1) * a.WIDTH], strict=True
        ):
            site, d, r, _ = op
            i, x, ids, reason, ref, tail, _ = row
            g, j = divmod(r, 2)
            candidates = [k for k, s in enumerate(u["words"]) if a.isword(x[0], s)]
            a.need(len(candidates) == 1, "word outside the printed pair")
            k = candidates[0]
            f = ending(ids, reason)
            for name in ["events", *(["owners"] if i == ref else [])]:
                stop[name, j, k][f] += 1
            if f == "cap":
                caps.append((i, ref, site, d, group, r))
            if i != ref:
                continue
            a.need(
                tail and tail[0][0] == ids[1] and x[0] not in owners[group, g, k, j],
                "single tail owner",
            )
            e = tail[0]
            owners[group, g, k, j][x[0]] = dict(
                ref=ref,
                eos=math.exp(a.logits(e)["eos"] - e[3]),
                stop=f,
                text=a.decode(tok, ids, reason),
                ties=e[1],
            )
    summary = [
        dict(level=level, ask=j + 1, emitted=k + 1, n=sum(counts.values()), counts=counts)
        for (level, j, k), counts in sorted(stop.items())
    ]
    cap_info = dict(
        events=len(caps),
        distinct_tails=len({x[1] for x in caps}),
        recipients=len({x[4:] for x in caps}),
        by_site=Counter(x[2] for x in caps),
    )
    return owners, summary, cap_info


def matched(owners, groups):
    """Pair the *same* first token ID across questions, then intersect word support."""
    pairs = []
    records = defaultdict(dict)
    for i, u in enumerate(groups):
        for g in (0, 1):
            for k in (0, 1):
                left, right = (owners[i, g, k, j] for j in range(2))
                same = sorted(left.keys() & right.keys())
                if not same:
                    continue
                outcomes = {(left[t]["stop"], right[t]["stop"]) for t in same}
                a.need(len(outcomes) == 1, "case-dependent stop class within square")
                q1, q2 = next(iter(outcomes))
                records[i, g][k] = dict(
                    n=len(same),
                    q1=q1,
                    q2=q2,
                    p1=mean(left[t]["eos"] for t in same),
                    p2=mean(right[t]["eos"] for t in same),
                )
                for t in same:
                    x, y = left[t], right[t]
                    pairs.append(
                        dict(
                            block=i,
                            log=u["log"],
                            platform=u["platform"],
                            nd=u["nd"],
                            row=a.SIDES[int(u["side"])],
                            cohort=a.cohort(u),
                            gap=a.GAPS[g],
                            emitted=k + 1,
                            word=u["words"][k],
                            token=t,
                            ref1=x["ref"],
                            ref2=y["ref"],
                            eos1=x["eos"],
                            eos2=y["eos"],
                            next_ties1=x["ties"],
                            next_ties2=y["ties"],
                            end1=q1,
                            end2=q2,
                            text1=json.dumps(x["text"]),
                            text2=json.dumps(y["text"]),
                        )
                    )
    joint = {idx: z for idx, z in records.items() if len(z) == 2}
    for row in pairs:
        row["both_words"] = int((row["block"], a.GAPS.index(row["gap"])) in joint)
    a.need(len(records) == 160, "at least one common spelling per layout")
    return pairs, joint


def counts(joint):
    return [
        dict(
            emitted=k + 1,
            matched_ids=sum(z[k]["n"] for z in joint),
            stop_pair=Counter(z[k]["q1"] + "_" + z[k]["q2"] for z in joint),
            eos1=mean(z[k]["p1"] for z in joint),
            eos2=mean(z[k]["p2"] for z in joint),
        )
        for k in range(2)
    ]


def coverage(joint, groups):
    support = []
    for tag in a.COHORTS:
        for g in range(2):
            z = [x for (i, idx), x in joint.items() if idx == g and a.cohort(groups[i]) == tag]
            support.append(
                dict(
                    cohort=tag,
                    gap=a.GAPS[g],
                    eligible=len(z),
                    total=20,
                    details=counts(z) if z else None,
                )
            )
    words = {}
    for w in sorted({u["words"][0] for u in groups}):
        subset = [x for (i, g), x in joint.items() if groups[i]["words"][0] == w]
        words[w] = dict(n=len(subset), details=counts(subset) if subset else None)
    return dict(
        total=160,
        eligible=len(joint),
        missing=160 - len(joint),
        logs=len({groups[i]["log"] for i, g in joint}),
        pooled=counts(list(joint.values())),
        by_first_word=words,
        by_layout=support,
    )


def protect(groups, obs, tok):
    """Apply each gap exchange to both positions; count trades on matched rows."""
    grid = {}
    all_sites = []
    for i, u in enumerate(groups):
        for (site, d, r, _), row in zip(
            a.p.operations(), obs[i * a.WIDTH : (i + 1) * a.WIDTH], strict=True
        ):
            if r < 2 or site.startswith("ask") or site == "self":
                continue
            if not i and r == 2:
                all_sites.append((site, d))
            word = u["words"][r % 2]
            x, ids, stop = row[1:4]
            bare = stop == "eos" and a.decode(tok, ids, stop) in (word, word.title())
            h, _ = a.margin(x, u["words"])
            grid[i, site, d, r] = dict(bare=bare, tie=x[1] > 1, H=h, case=ids[0] == a.p.IDS[word])
    upper = {
        (u["log"], u["platform"], u["nd"]): i for i, u in enumerate(groups) if u["side"] == "0"
    }
    matches = [
        (i, upper[u["log"], u["platform"], u["nd"]])
        for i, u in enumerate(groups)
        if a.cohort(u) == "index"
    ]
    a.need(
        len(matches) == 20
        and all(
            a.cohort(groups[j]) == "same_above" and groups[i]["words"] == groups[j]["words"]
            for i, j in matches
        ),
        "physical relocation",
    )
    rows = []
    for s, d in all_sites:
        tally = Counter()
        for i, j in matches:
            prev = [grid[h, "clean", 0, r]["bare"] for h in (i, j) for r in (2, 3)]
            new = [grid[h, s, d, r]["bare"] for h in (i, j) for r in (2, 3)]
            a.need(prev[:2] == [False, True], "lower recipient")
            x, y = (grid[i, s, d, r] for r in (2, 3))
            gain = all(new[:2])
            damage = any(u and not v for u, v in zip(prev[2:], new[2:], strict=True))
            tally.update(
                dict(
                    n=1,
                    lower_pair=gain,
                    upper_pair=all(new[2:]),
                    upper_harm=damage,
                    gain_with_harm=gain and damage,
                    no_new_loss=gain and not damage,
                    all_four=all(new),
                    lower_no_top_tie=gain and not x["tie"] and not y["tie"],
                    lower_pooled_and_bare=gain and x["H"] < 0 < y["H"],
                    lower_literal_both=gain and x["case"] and y["case"],
                )
            )
        rows.append(dict(site=s, depth=d, **tally))
    return rows


def products(path):
    tok = a.run.base.pilot.form.tokenizer(path)
    raw = (ROOT / a.PROBES).read_bytes()
    groups = (ROOT / "GROUPS.jsonl").read_bytes()
    a.need(
        a.sha(raw) == a.COMPACT and a.sha(groups) == a.run.SELECTION,
        "post-run analysis inputs",
    )
    u = list(map(json.loads, groups.splitlines()))
    rows = list(map(json.loads, raw.splitlines()))
    old, view = context(u, tok)
    owners, summary, caps = enumerate_tails(rows, u, tok)
    pairs, joint = matched(owners, u)
    report = dict(
        scope="post-acquisition development diagnostics",
        prior_pairs=PAIRS,
        observations=a.sha(raw),
        historical=old,
        transitions=transitions(view),
        tails=summary,
        caps=caps,
        matched=coverage(joint, u),
        protected=protect(u, rows, tok),
        tail_sha256=a.sha(a.tsv(pairs)),
    )
    return {
        "CONTEXT.json": (
            json.dumps(report, ensure_ascii=True, sort_keys=True, indent=2, allow_nan=False) + "\n"
        ).encode(),
        "TAILS.tsv": a.tsv(pairs),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    data = products(args.tokenizer)
    for k, v in data.items():
        if not args.verify_only:
            with (ROOT / k).open("xb") as f:
                f.write(v)
        a.need((ROOT / k).read_bytes() == v, "portable sensitivity receipt")
    print(json.dumps({k: a.sha(v) for k, v in data.items()}, sort_keys=True))
