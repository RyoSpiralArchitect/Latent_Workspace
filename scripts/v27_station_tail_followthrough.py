"""TAIL01 post-hoc checks. Only read closed, hash-pinned evidence; no model imports."""

import argparse
import csv
import hashlib
import io
import json
import math
import re
from collections import Counter, defaultdict
from decimal import Context, Decimal, localcontext
from functools import lru_cache
from pathlib import Path
from statistics import mean, median

ROOT = Path(__file__).resolve().parents[1] / "provenance/engineering/v27_station02_tail01_20261221"
SEAL = "ec841152811e3ec4e0b88e1655199b1207c53893cc83960e0df963674d1c5498"
SUPPLEMENT = "2ef74609dcf0c9fea96d12caf61e8d5e947643594be3e6777b813a00ed552b0e"
MEMORY = "CONTEXT.jsonl"
CONTEXT_SHA = "803ca66eefb99a4b5ec5ad95c4e3db3150ec08504163e34ba716ea0aac0bbd58"
DIRECTIONS = {
    "moon": (12143, 15397),
    "fish": (8774, 23552),
    "stone": (8021, 12543),
    "tree": (5486, 15421),
}
NAMES = {t: w for w, (t, _) in DIRECTIONS.items()}
ENTRIES = {1093: "parenthesis", 781: "newline", 29493: "comma"}
FORMS = ("lower", "title")


def need(ok, why):
    if not ok:
        raise ValueError(why)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def encode(x, pretty=False):
    return (
        json.dumps(
            x,
            sort_keys=True,
            allow_nan=False,
            indent=2 if pretty else None,
            separators=None if pretty else (",", ":"),
        )
        + "\n"
    ).encode()


def pinned(p, digest):
    raw = p.read_bytes()
    need(sha(raw) == digest, f"wrong evidence: {p.name}")
    return raw


def context(support, inputs):
    """Verify exact memory IDs and address/ordinal exclusions before projecting groups."""
    native = {x["key"]: x for x in inputs}
    need(len(native) == len(inputs) == 320, "prompt ledger")
    result = []
    for u in support:
        a, b = (native[k] for k in u["keys"])
        m, q, t = a["memory_ids"], a["query_ids"], b["query_ids"]
        need(
            len(m) == 41
            and len(q) == len(t) == 29
            and b["memory_ids"] == m
            and [q[22], t[22]] == [1675, 2444]
            and q[:22] + q[23:] == t[:22] + t[23:],
            "not an ordinal pair",
        )
        j = 0 if u["row"] == "upper" else 1
        slots = [[NAMES[m[i]], NAMES[m[i + 2]]] for i in (29, 37)]
        other = slots[1 - j]
        need(
            q[26] == m[27 + j * 8] != m[35 - j * 8]
            and u["words"] == slots[j]
            and (slots[j][0] in other) == u["first_repeated"]
            and slots[j][1] not in other,
            "inconsistent address",
        )
        result.append(
            dict(
                layout=u["layout"],
                memory=sha(encode(m)),
                address_id=q[26],
                masked=sha(encode(q[:26] + q[27:])),
                other=other,
            )
        )
    return b"".join(map(encode, result))


def table(rows):
    """String columns containing replies are already JSON literals, not TSV quotes."""
    f = io.StringIO()
    w = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        delimiter="\t",
        lineterminator="\n",
        quoting=csv.QUOTE_NONE,
        quotechar=None,
    )
    w.writeheader()
    for r in rows:
        w.writerow({k: format(v, ".12g") if isinstance(v, float) else v for k, v in r.items()})
    return f.getvalue().encode()


@lru_cache(maxsize=8192)
def correction(delta):
    """Portable binary64 exp then log1p for the two-spelling log-sum-exp."""
    with localcontext(Context(prec=64)):
        small = float(Decimal.from_float(delta).exp())
        # Below this point the quadratic term is too small to change the float.
        if small < 2**-54:
            return small
        return float((1 + Decimal.from_float(small)).ln())


def lp(step, word):
    vals = step["logits"]
    hi, lo = sorted((vals[word], vals[word.title()]), reverse=True)
    return hi + correction(lo - hi) - step["z"]


def describe(xs):
    return dict(
        n=len(xs),
        mean=mean(xs),
        median=median(xs),
        min=min(xs),
        max=max(xs),
        positive=sum(i > 0 for i in xs),
        zero=sum(i == 0 for i in xs),
        negative=sum(i < 0 for i in xs),
    )


def has(text, word):
    return bool(re.search(r"\b" + re.escape(word) + r"\b", text, re.I))


def extended(row):
    return row["ending2"] in ("extra", "cap")


def by_layout(rows):
    out = defaultdict(dict)
    for x in rows:
        i = int(x["layout"])
        k = (int(x["slot"]), x["form"])
        need(k not in out[i], "duplicate condition")
        out[i][k] = x
    need(
        set(out) == set(range(160))
        and all(set(v) == {(k, c) for k in (1, 2) for c in FORMS} for v in out.values()),
        "condition grid",
    )
    return out


def continuations(grouped, support, seq):
    paths = []
    for i, u in enumerate(support):
        one, two = u["words"]
        for form in FORMS:
            pair = grouped[i][1, form]
            if not extended(pair):
                continue
            y = seq[int(pair["index2"])]
            decision, after = y["tail"][:2]
            suffix = y["text"][len(one) :]
            need(
                y["text"][: len(one)].lower() == one
                and y["text"] == json.loads(pair["text2"])
                and y["index"] == int(pair["index2"])
                and decision["top"] == int(pair["next2"]),
                "unequal continuation",
            )
            paths.append(
                dict(
                    layout=i,
                    form=form,
                    index=y["index"],
                    supplied=json.loads(pair["text1"]),
                    requested=two,
                    entry=ENTRIES[decision["top"]],
                    ending=pair["ending2"],
                    tokens=int(pair["n2"]),
                    next_tie=int(pair["tie2"]),
                    mentions_second=int(has(suffix, two)),
                    repeats_first=int(has(suffix, one)),
                    quotes_train=int('"train"' in suffix.lower()),
                    says_first_word=int(has(suffix, "first word")),
                    says_second_word=int(has(suffix, "second word")),
                    after_entry_top=after["top"],
                    after_entry_ties=after["ties"],
                    after_entry_second=int(after["top"] in DIRECTIONS[two]),
                    p_second_before=math.exp(lp(decision, two)),
                    p_second_after=math.exp(lp(after, two)),
                    reply=pair["text2"],
                )
            )
    return paths


def content(paths):
    def tally(q):
        return dict(
            n=len(q),
            unique=len({r["reply"] for r in q}),
            layouts=len({r["layout"] for r in q}),
            endings=Counter(r["ending"] for r in q),
            mentions_by_ending=Counter(r["ending"] for r in q if r["mentions_second"]),
            forms=Counter(r["form"] for r in q),
            mean_length=mean(r["tokens"] for r in q),
            tokens=Counter(r["tokens"] for r in q),
            first_tie=sum(r["next_tie"] for r in q),
            after_tie=sum(r["after_entry_ties"] > 1 for r in q),
            **{
                k: sum(r[k] for r in q)
                for k in (
                    "mentions_second",
                    "repeats_first",
                    "quotes_train",
                    "says_first_word",
                    "says_second_word",
                    "after_entry_second",
                )
            },
            target_before=describe([r["p_second_before"] for r in q]),
            target_after=describe([r["p_second_after"] for r in q]),
        )

    return {
        "all": tally(paths),
        **{name: tally([r for r in paths if r["entry"] == name]) for name in ENTRIES.values()},
    }


def paired(rows):
    """Not additional samples: same layouts, paired over a nuisance factor."""

    def transitions(x, y):
        return dict(
            n=len(x),
            extension=Counter(
                f"{int(extended(a))}->{int(extended(b))}" for a, b in zip(x, y, strict=True)
            ),
            endings=Counter(f"{a['ending2']}->{b['ending2']}" for a, b in zip(x, y, strict=True)),
            next_ids=Counter(f"{a['next2']}->{b['next2']}" for a, b in zip(x, y, strict=True)),
            text_diff=sum(a["text2"] != b["text2"] for a, b in zip(x, y, strict=True)),
            next_diff=sum(a["next2"] != b["next2"] for a, b in zip(x, y, strict=True)),
            eos_diff=describe(
                [float(b["p_eos2"]) - float(a["p_eos2"]) for a, b in zip(x, y, strict=True)]
            ),
        )

    out = {}
    for factor, v, w, keys in [
        ("gap", "A", "B", ("block", "form")),
        ("row", "upper", "lower", ("log", "platform", "nd", "gap", "form")),
        ("form", "lower", "title", ("layout",)),
    ]:

        def half(label):
            take = [x for x in rows if x[factor] == label and x["slot"] == "1"]
            z = {tuple(x[k] for k in keys): x for x in take}
            need(len(z) == len(take) == 160, "unpaired factor")
            return z

        a, b = half(v), half(w)
        need(
            a.keys() == b.keys() and all(a[k]["word"] == b[k]["word"] for k in a),
            "paired factor mismatch",
        )
        masks = {"all": list(a)}
        if factor == "gap":
            for name in ("index", "same_above", "other_lower", "other_upper"):
                masks[name] = [k for k in a if a[k]["cohort"] == name]
        if factor != "form":
            for name in FORMS:
                masks[name] = [k for k in a if a[k]["form"] == name]
        out[factor] = {
            tag: transitions([a[k] for k in ids], [b[k] for k in ids]) for tag, ids in masks.items()
        }
    return out


def motion(support, ctx, seq):
    rows = []
    for u, h in zip(support, ctx, strict=True):
        i = u["layout"]
        one, two = u["words"]
        foil = h["other"][1]
        need(
            h["layout"] == i
            and two not in h["other"]
            and (one in h["other"]) == u["first_repeated"],
            "foil mismatch",
        )
        for k in (0, 1):
            for c, form in enumerate(FORMS):
                start = i * 8 + 4 * k + 2 * c
                pair = seq[start : start + 2]
                need(
                    [a["key"] for a in pair] == u["keys"]
                    and all(
                        a["index"] == start + j and a["forced"] == u["prefixes"][2 * k + c]
                        for j, a in enumerate(pair)
                    ),
                    "wrong recipient or prefix",
                )
                x, y = (a["tail"][0] for a in pair)

                def delta(word):
                    return lp(y, word) - lp(x, word)

                def m(t):
                    return math.exp(lp(t, one)) + math.exp(lp(t, two))

                rows.append(
                    dict(
                        layout=i,
                        slot=k + 1,
                        form=form,
                        index1=start,
                        index2=start + 1,
                        word1=one,
                        word2=two,
                        other_second=foil,
                        alias=int(foil == one),
                        immediate_both=int(x["top"] == y["top"] == 2),
                        next_tied=int(max(x["ties"], y["ties"]) > 1),
                        mass1=m(x),
                        mass2=m(y),
                        log_odds1=lp(x, two) - lp(x, one),
                        log_odds2=lp(y, two) - lp(y, one),
                        d_one=delta(one),
                        d_two=delta(two),
                        d_other=delta(foil),
                        d_pair=delta(two) - delta(one),
                        d_address=delta(two) - delta(foil),
                    )
                )
    return rows


def measures(rows, support):
    groups = defaultdict(list)
    for i, u in enumerate(support):
        x, y = rows[2 * i : 2 * i + 2]
        need(
            x["layout"] == y["layout"] == i and x["form"] == "lower" and y["form"] == "title",
            "spelling pair",
        )
        names = ["all", "prior91" if u["covered"] else "prior69", "log_" + u["log"]]
        if u["gap"] == "B" and u["cohort"] == "index":
            names.append("index_B")
        if x["immediate_both"] and y["immediate_both"]:
            names.append("both_stop")
        if not (x["next_tied"] or y["next_tied"]):
            names.append("untied")
        for tag in names:
            groups[tag].append((x, y))
            if not x["alias"]:
                groups["distinct_" + tag].append((x, y))

    def tally(p):
        q = [r for pair in p for r in pair]
        return dict(
            layouts=len(p),
            max_pair_mass=max(max(r["mass1"], r["mass2"]) for r in q),
            by_form=describe([r["d_pair"] for r in q]),
            **{
                k: describe([(x[k] + y[k]) / 2 for x, y in p])
                for k in ("d_one", "d_two", "d_other", "d_pair", "d_address")
            },
        )

    return {key: tally(p) for key, p in groups.items()}


def crossover(support, ctx, seq):
    """Two requested platforms on exactly the same IDs. Match by memory, not ND."""
    pool = defaultdict(list)
    for u, h in zip(support, ctx, strict=True):
        pool[h["memory"]].append((u, h))
    need(Counter(map(len, pool.values())) == {1: 96, 2: 32}, "memory groups")
    rows = []
    for digest, items in pool.items():
        if len(items) == 1:
            continue
        (f, hf), (s, hs) = sorted(items, key=lambda x: x[0]["words"][1])
        need(
            f["words"] == ["moon", "fish"]
            and s["words"] == ["moon", "stone"]
            and hf["other"] == s["words"]
            and hs["other"] == f["words"]
            and hf["masked"] == hs["masked"]
            and hf["address_id"] != hs["address_id"]
            and f["log"] == s["log"]
            and f["gap"] == s["gap"]
            and f["row"] != s["row"]
            and {f["platform"], s["platform"]} == {"R", "T"},
            "not an address crossover",
        )
        for c, form in enumerate(FORMS):
            # Fish query first and stone query second within each ordinal.
            q = [seq[8 * u["layout"] + 2 * c + j] for j in (0, 1) for u in (f, s)]
            need({y["forced"] for y in q} == {DIRECTIONS["moon"][c]}, "fixed moon token")
            a, b, x, y = [r["tail"][0] for r in q]

            def log_odds(t):
                return lp(t, "stone") - lp(t, "fish")

            def mass(t):
                return math.exp(lp(t, "fish")) + math.exp(lp(t, "stone"))

            af, as_, bf, bs = map(log_odds, (a, b, x, y))
            rows.append(
                dict(
                    memory=digest,
                    log=f["log"],
                    gap=f["gap"],
                    form=form,
                    fish_address=f["platform"],
                    stone_address=s["platform"],
                    fish_layout=f["layout"],
                    stone_layout=s["layout"],
                    fish_ask1=af,
                    stone_ask1=as_,
                    fish_ask2=bf,
                    stone_ask2=bs,
                    address1=as_ - af,
                    address2=bs - bf,
                    interaction=(bs - bf) - (as_ - af),
                    separates1=int(as_ > 0 > af),
                    separates2=int(bs > 0 > bf),
                    brighter_fish=int(af > bf),
                    brighter_stone=int(bs > as_),
                    max_mass1=max(mass(a), mass(b)),
                    max_mass2=max(mass(x), mass(y)),
                    tied=int(any(z["ties"] > 1 for z in [a, b, x, y])),
                    fish_next=x["top"],
                    stone_next=y["top"],
                    fish_q2=json.dumps(q[2]["text"]),
                    stone_q2=json.dumps(q[3]["text"]),
                )
            )
    return rows


def cross_summary(rows):
    def tally(t):
        return dict(
            n=len(t),
            memories=len({x["memory"] for x in t}),
            **{k: describe([r[k] for r in t]) for k in ("address1", "address2", "interaction")},
            **{
                k: sum(r[k] for r in t)
                for k in ("tied", "separates1", "separates2", "brighter_fish", "brighter_stone")
            },
            max_mass1=max(x["max_mass1"] for x in t),
            max_mass2=max(x["max_mass2"] for x in t),
            same_next=sum(r["fish_next"] == r["stone_next"] for r in t),
            same_text=sum(r["fish_q2"] == r["stone_q2"] for r in t),
            immediate_both=sum(r["fish_next"] == r["stone_next"] == 2 for r in t),
            extend_both=sum(r["fish_next"] != 2 and r["stone_next"] != 2 for r in t),
        )

    need(
        len(rows) == 64
        and all(rows[i]["memory"] == rows[i + 1]["memory"] for i in range(0, 64, 2)),
        "crossover pairs",
    )
    buckets = {"all": tally(rows), "untied": tally([r for r in rows if not r["tied"]])}
    for key in ("log", "form", "gap"):
        for label in sorted({r[key] for r in rows}):
            buckets[key + "_" + label] = tally([r for r in rows if r[key] == label])
    return dict(
        memories=describe(
            [mean(x["interaction"] for x in rows[i : i + 2]) for i in range(0, 64, 2)]
        ),
        groups=buckets,
    )


def products(parent=None, root=ROOT):
    e = json.loads(pinned(root / "EVIDENCE.json", SEAL))
    term = json.loads(pinned(root / "FINISHED.json", e["terminal"]))
    audit = json.loads(pinned(root / "READBACK.json", e["audit"]))
    need(audit["terminal"] == e["terminal"] and audit["missing"] == 0, "incomplete")

    def records(b):
        return list(map(json.loads, b.splitlines()))

    support = records(pinned(root / "SUPPORT.jsonl", e["layouts"]))
    raw = {k: pinned(root / k, d) for k, d in e["products"].items()}
    seq = records(raw["RESPONSES.jsonl"])
    pairs = list(
        csv.DictReader(
            io.StringIO(raw["PAIRS.tsv"].decode()), delimiter="\t", quoting=csv.QUOTE_NONE
        )
    )
    need(len(support) == 160 and len(pairs) == 640 and len(seq) == 1280, "incomplete panel")
    projection = (
        context(support, records(pinned(parent / "rows.jsonl", term["prompts"])))
        if parent
        else pinned(root / MEMORY, CONTEXT_SHA)
    )
    need(sha(projection) == CONTEXT_SHA, "wrong context projection")
    ctx = records(projection)
    groups = by_layout(pairs)
    paths = continuations(groups, support, seq)
    motions = motion(support, ctx, seq)
    cross = crossover(support, ctx, seq)
    files = {
        MEMORY: projection,
        "CONTINUATIONS.tsv": table(paths),
        "MOTION.tsv": table(motions),
        "ADDRESSES.tsv": table(cross),
    }
    natural = [
        (k, x[f"ending{j}"])
        for j in (1, 2)
        for x in pairs
        if x[f"source{j}"] == "clean"
        for k in [f"ask{j}_word{x['slot']}"]
    ]
    info = dict(
        evidence=SEAL,
        phase="post_hoc_conditional_only",
        files={k: sha(b) for k, b in files.items()},
        natural=Counter(k + "_" + s for k, s in natural),
        content=content(paths),
        paired=paired(pairs),
        crossover=cross_summary(cross),
        motion={str(k): measures([r for r in motions if r["slot"] == k], support) for k in (1, 2)},
    )
    files["FOLLOWUP.json"] = encode(info, pretty=True)
    need(sha(files["FOLLOWUP.json"]) == SUPPLEMENT, "follow-up summary drift")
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
    need(all((ROOT / k).read_bytes() == b for k, b in files.items()), "follow-up drift")
    print(json.dumps({k: sha(b) for k, b in files.items()}, sort_keys=True))
