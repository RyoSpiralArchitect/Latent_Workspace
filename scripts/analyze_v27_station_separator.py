"""Score the sealed SEP01 panel offline. A given token is never counted as a choice."""

import argparse
import csv
import io
import json
import math
import re
import sys
from collections import Counter, defaultdict
from decimal import Context, Decimal, localcontext
from functools import lru_cache
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_separator as native  # noqa: E402
import v27_station_separator_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens, sha  # noqa: E402
from v27_station_tail_followthrough import correction  # noqa: E402

ROOT = panel.ROOT
run = panel.run
PANEL = "d74d95acb18d9dba2f1bd90ecce6cbbadff39221a11f2cd5c60b203a0502ca9a"
TERMINAL = "96ac8141499aaaa244e49d00f50a483a30a6d9c44c86a17a0ef7827f0962382b"
AUDIT = "ea1f97cd211356012e365763300a9db30a5c867846a32d2d42fa6978b9e03835"
COMPACT = "368a2030d41ed5e0b8bc0fe4aa9b73f41fcd6a661ecae516b9e17c22fe777b46"
EVIDENCE = "e2815161d8f15dc336c83d81b679dacd7cfcd3ccd12bda3d61510d7331d1c101"
HISTORICAL = "8ace1c56a8ddbaf58de6c21855fc0c73000deff6a2f9f8d44408b8e602314ea5"
PORTABLE = "09da25c968ed590be18af3d0cb75b9ffae5e7bc6e1edb42391a89c6c45ed5ff6"
SEPS = tuple(panel.LABELS[s] for s in run.SEPS)
IDS = {"fish": (8774, 23552), "stone": (8021, 12543)}
OTHER = {"fish": "stone", "stone": "fish"}


def rank(v, word):
    """Competition rank; better of the two spellings, counting strictly higher logits."""
    return 1 + int((v > max(v[k] for k in IDS[word])).sum())


def check_ranks(z, ranks):
    """Necessary rank constraints from the known IDs, not a full-vector replay."""
    logits = z["logits"]
    best = {w: max(logits[w], logits[w.title()]) for w in IDS}
    need(set(ranks) == set(best), "rank coverage")
    for word, value in best.items():
        n = ranks[word]
        higher = z["ties"] + sum(value < v < z["max"] for v in logits.values())
        not_higher = sum(v <= value for v in logits.values())
        need(
            type(n) is int
            and (n == 1 if value == z["max"] else 1 + higher <= n <= 32769 - not_higher),
            "native rank",
        )
    lo, hi = sorted(best, key=best.get)
    between = sum(best[lo] < v <= best[hi] for v in logits.values())
    need(
        ranks[lo] == ranks[hi] if not between else ranks[lo] >= ranks[hi] + between,
        "relative rank",
    )


def closed_evidence(*names):
    """Read secondary inputs once and bind the manifest outside the report tree."""
    raw = (ROOT / "EVIDENCE.json").read_bytes()
    need(sha(raw) == EVIDENCE, "closed manifest")
    ev = json.loads(raw)
    need(
        sha((ROOT / "FINISHED.json").read_bytes()) == ev["terminal"] == TERMINAL
        and sha((ROOT / "READBACK.json").read_bytes()) == ev["audit"] == AUDIT
        and ev["products"]["RESPONSES.jsonl"] == COMPACT,
        "closed run",
    )
    data = {name: (ROOT / name).read_bytes() for name in names}
    need(all(sha(b) == ev["products"][k] for k, b in data.items()), "closed evidence")
    return ev, data


def prior_grid():
    cells, old = panel.manifest()
    raw = b"".join(map(encoded, cells))
    need(sha(raw) == PANEL and (ROOT / "CELLS.jsonl").read_bytes() == raw, "prior grid")
    return cells, old


def match(r, x, old):
    y = old[r["control"]]
    need(
        (x["key"], x["forced"], x["index"]) == (r["key"], [r["word"], r["separator"]], r["index"])
        and y["key"] == r["key"]
        and y["token_ids"][:2] == [r["word"], r["chosen"]]
        and r["replay"] == (r["chosen"] == r["separator"]),
        "condition mismatch",
    )
    if r["replay"]:
        need(
            x["token_ids"] == y["token_ids"]
            and x["text"] == y["text"]
            and y["stop_reason"] == x["stop_reason"]
            and x["tail"] == y["tail"][1:],
            "prior suffix drift",
        )
        return len(x["tail"])
    return 0


def extract(folder, end, cells, tok):
    blob = (folder / "PULSES.jsonl").read_bytes()
    need(sha(blob) == end["files"]["PULSES.jsonl"]["sha256"], "raw digest")
    entries = []
    for r, b in zip(cells, blob.splitlines(), strict=True):
        x = json.loads(b)
        native.check(x, r["key"], (r["word"], r["separator"]), r["index"], tok)
        v = native.pilot.vector(x.pop("first"))
        x["ranks"] = {k: rank(v, k) for k in IDS}
        entries.append(encoded(x))
    return b"".join(entries)


@lru_cache(maxsize=8192)
def probability(logp):
    with localcontext(Context(prec=64)):
        return float(Decimal.from_float(logp).exp())


def word_logprob(z, w):
    hi, lo = sorted([z["logits"][w], z["logits"][w.title()]], reverse=True)
    return hi + correction(lo - hi) - z["z"]


def classify(top):
    for k, tokens in IDS.items():
        if top in tokens:
            return k
    return "eos" if top == 2 else "other"


def occurrences(text):
    return [m.group().lower() for m in re.finditer(r"\b(?:stone|fish)\b", text, re.I)]


def score(r, x, tok):
    ids = x["token_ids"]
    tail = x["tail"]
    need(
        x["route"] == "workspace"
        and tail
        and ids == x["forced"] + [z["top"] for z in tail]
        and output_tokens(tok, x, 24)["text"] == x["text"],
        "unaltered path",
    )
    for z in tail:
        native.relay.decision(z)
    z = tail[0]
    top = z["top"]
    choice = classify(top)
    check_ranks(z, x["ranks"])
    prefix = tok.decode(x["forced"], skip_special_tokens=False)
    need(x["text"].startswith(prefix), "prefix not preserved")
    suffix = x["text"][len(prefix) :]
    mentions = occurrences(suffix)
    target = r["second"]
    foil = OTHER[target]
    ln = {w: word_logprob(z, w) for w in IDS}
    q = {w: probability(v) for w, v in ln.items()}
    return dict(
        index=r["index"],
        layout=r["layout"],
        control=r["control"],
        background=r["background"],
        memory=r["memory"],
        platform=r["platform"],
        row=r["row"],
        nd=r["nd"],
        gap=r["gap"],
        ask=r["ask"],
        form="lower" if r["word"] == 12143 else "title",
        sep=panel.LABELS[r["separator"]],
        prior=panel.LABELS[r["chosen"]],
        replayed=int(r["replay"]),
        second=target,
        top=top,
        tied=int(z["ties"] > 1),
        choice=choice,
        follows=int(choice == target),
        cross=int(choice == foil),
        rank=x["ranks"][target],
        foil_rank=x["ranks"][foil],
        p_fish=q["fish"],
        p_stone=q["stone"],
        p_eos=probability(z["logits"]["eos"] - z["z"]),
        mass=sum(q.values()),
        h=ln["stone"] - ln["fish"],
        d=ln[target] - ln[foil],
        first_mention=mentions[0] if mentions else "none",
        mentions=int(target in mentions),
        mentions_other=int(foil in mentions),
        n_free=len(tail) - int(ids[-1] == 2),
        ending=x["stop_reason"],
        fixed=json.dumps(prefix),
        reply=json.dumps(x["text"]),
    )


def exchanges(data, view):
    groups = defaultdict(dict)
    keys = ("background", "platform") if view == "swap" else ("memory",)
    for r in data:
        pair = groups[tuple(r[k] for k in (*keys, "form", "sep", "ask"))]
        need(r["second"] not in pair, "duplicated destination")
        pair[r["second"]] = r
    need(len(groups) == 384, "incomplete exchange grid")
    rows = []
    for k, x in groups.items():
        f, s = x["fish"], x["stone"]
        need(
            all(f[j] == s[j] for j in ("gap", "background", "form", "ask", "sep"))
            and (f["memory"] == s["memory"]) == (view == "address")
            and (f["platform"] == s["platform"]) == (view == "swap")
            and (f["row"] == s["row"]) == (view == "swap"),
            "bad crossed pair",
        )
        rows.append(
            dict(
                view=view,
                background=f["background"],
                gap=f["gap"],
                group=f["platform"] if view == "swap" else f["memory"],
                row=f["row"] if view == "swap" else "both",
                form=f["form"],
                sep=f["sep"],
                ask=f["ask"],
                fish_index=f["index"],
                stone_index=s["index"],
                fish_top=f["top"],
                stone_top=s["top"],
                chosen=int(f["replayed"]) + int(s["replayed"]),
                tied=int(f["tied"] or s["tied"]),
                follows=int(f["follows"] and s["follows"]),
                cross=int(f["cross"] and s["cross"]),
                separates=int(f["h"] < 0 < s["h"]),
                separation=s["h"] - f["h"],
                mass=(f["mass"] + s["mass"]) / 2,
                worst_rank=max(f["rank"], s["rank"]),
                both_mention=int(f["mentions"] and s["mentions"]),
                both_first_mention=int(
                    f["first_mention"] == "fish" and s["first_mention"] == "stone"
                ),
                cap_either=int("length" in (f["ending"], s["ending"])),
            )
        )
    return rows


def stats(a):
    return dict(
        mean=mean(a),
        median=median(a),
        min=min(a),
        max=max(a),
        positive=sum(x > 0 for x in a),
        negative=sum(x < 0 for x in a),
        zero=sum(x == 0 for x in a),
    )


def outcomes(rows):
    return dict(
        n=len(rows),
        choices=Counter(x["choice"] for x in rows),
        **{
            k: sum(r[k] for r in rows)
            for k in ("tied", "follows", "cross", "mentions", "mentions_other", "replayed")
        },
        h_favors=sum(r["d"] > 0 for r in rows),
        top10=sum(r["rank"] <= 10 for r in rows),
        immediate=sum(r["top"] == 2 for r in rows),
        mentions_only_later=sum(r["mentions"] and not r["follows"] for r in rows),
        **{
            k: stats([r[k] for r in rows])
            for k in ("rank", "mass", "p_fish", "p_stone", "p_eos", "n_free", "d")
        },
        stops=Counter(r["ending"] for r in rows),
    )


def tally(p):
    return dict(
        n=len(p),
        **{
            k: sum(t[k] for t in p)
            for k in (
                "separates",
                "follows",
                "cross",
                "both_mention",
                "both_first_mention",
                "cap_either",
                "tied",
            )
        },
        selection=Counter(t["chosen"] for t in p),
        **{k: stats([t[k] for t in p]) for k in ("separation", "mass", "worst_rank")},
    )


def compare(a, b):
    """Transitions from a to b. Data must be joined on identical physical assignments."""
    need(
        len(a) == len(b) > 0
        and all(
            all(x[k] == y[k] for k in ("background", "form", "view", "group", "gap", "row"))
            for x, y in zip(a, b, strict=True)
        ),
        "align conditions",
    )

    def moves(key):
        return Counter(f"{x[key]}->{y[key]}" for x, y in zip(a, b, strict=True))

    return dict(
        n=len(a),
        **{k: moves(k) for k in ("follows", "separates", "both_first_mention")},
        **{
            k: stats([y[k] - x[k] for x, y in zip(a, b, strict=True)])
            for k in ("mass", "separation", "worst_rank")
        },
    )


def crossed(rows):
    need(len(rows) == 384 and len({x["view"] for x in rows}) == 1, "exchange grid")
    out = {}
    for sep in SEPS:
        q = [r for r in rows if r["sep"] == sep]
        a, b = q[0::2], q[1::2]
        need(
            len(a) == len(b) == 64
            and all(x["ask"] == 1 and y["ask"] == 2 for x, y in zip(a, b, strict=True)),
            "question order",
        )
        splits = defaultdict(list)
        for i, (x, y) in enumerate(zip(a, b, strict=True)):
            for k in ("gap", "form", "row"):
                splits[k + "_" + x[k]].append(i)
            if x["view"] == "swap":
                splits["platform_" + x["group"]].append(i)
            if not x["tied"] and not y["tied"]:
                splits["untied"].append(i)
            splits["Q2_chosen_" + str(y["chosen"])].append(i)

        def sub(ix):
            p = [a[i] for i in ix]
            s = [b[i] for i in ix]
            return dict(
                n=len(ix),
                Q1=sum(x["follows"] for x in p),
                Q2=sum(x["follows"] for x in s),
                change=sum(y["follows"] - x["follows"] for x, y in zip(p, s, strict=True)),
                h_change=mean(y["separation"] - x["separation"] for x, y in zip(p, s, strict=True)),
            )

        bg = defaultdict(list)
        for i, x in enumerate(a):
            bg[x["background"]].append(i)
        need(len(bg) == 16 and all(len(v) == 4 for v in bg.values()), "background census")
        bk = {k: sub(ix) for k, ix in bg.items()}
        out[sep] = dict(
            Q1=tally(a),
            Q2=tally(b),
            shift=compare(a, b),
            strata={k: sub(ix) for k, ix in splits.items()},
            backgrounds=bk,
            net_per_background=stats([x["change"] for x in bk.values()]),
        )
    for alt in ("paren", "newline"):
        for j in (1, 2):

            def restrict(s):
                return [x for x in rows if x["ask"] == j and x["sep"] == s]

            out[f"{alt}_to_comma_Q{j}"] = compare(restrict(alt), restrict("comma"))
    return out


def table(rows):
    f = io.StringIO()
    w = csv.DictWriter(
        f,
        fieldnames=list(rows[0]),
        quoting=csv.QUOTE_NONE,
        delimiter="\t",
        quotechar=None,
        lineterminator="\n",
    )
    w.writeheader()
    for x in rows:
        w.writerow({k: format(v, ".12g") if isinstance(v, float) else v for k, v in x.items()})
    return f.getvalue().encode()


def render(d):
    return (json.dumps(d, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def summarize(data, steps):
    by = {}
    for s in SEPS:
        for q in (1, 2):
            rows = [x for x in data if x["sep"] == s and x["ask"] == q]
            need(len(rows) == 128, "cell coverage")
            by[f"{s}_Q{q}"] = dict(
                all=outcomes(rows),
                **{
                    name: outcomes(sub)
                    for v, name in ((1, "replayed"), (0, "new"))
                    if (sub := [x for x in rows if x["replayed"] == v])
                },
            )
    swaps = exchanges(data, "swap")
    addr = exchanges(data, "address")
    need(
        len({r["control"] for r in data}) == 256
        and sum(x["replayed"] for x in data) == 104
        and steps == 1513,
        "require exact prior paths",
    )
    summary = dict(
        cases=len(data),
        controls=256,
        replayed=104,
        new=664,
        replay_steps=steps,
        cells=by,
        swaps=crossed(swaps),
        addresses=crossed(addr),
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        updates=0,
        missing=0,
    )
    for s in SEPS:
        for j in ("Q1", "Q2"):
            need(
                math.isclose(
                    summary["swaps"][s][j]["separation"]["mean"],
                    summary["addresses"][s][j]["separation"]["mean"],
                    abs_tol=1e-12,
                ),
                "two readings of the same square",
            )
    return summary, swaps, addr


def compare_scores(computed, archived):
    """Pin both versions, then verify the full, documented one-ULP delta."""
    need(sha(computed) == PORTABLE and sha(archived) == HISTORICAL, "score digests")
    old = json.loads(archived)
    new = json.loads(computed)
    for path in (
        "addresses/newline/Q2/mass/mean",
        "swaps/newline/Q2/mass/mean",
        "cells/comma_Q2/all/mass/mean",
        "cells/comma_Q2/all/mass/median",
        "cells/paren_Q2/all/mass/median",
    ):
        a, b = old, new
        *parts, leaf = path.split("/")
        for k in parts:
            a, b = a[k], b[k]
        x, y = a.pop(leaf), b.pop(leaf)
        need(x != y and math.nextafter(x, y) == y, "score rounding")
    need(render(old) == render(new), "other score changes")


def products(tok, terminal, folder=None, historical=None):
    cells, old = prior_grid()
    fin = (ROOT / "FINISHED.json").read_bytes()
    read = (ROOT / "READBACK.json").read_bytes()
    status = json.loads(fin)
    audit = json.loads(read)
    need(
        sha(fin) == terminal == audit["terminal"] == TERMINAL
        and sha(read) == AUDIT
        and status["source"] == audit["source"] == panel.SOURCE
        and status["status"] == run.STATUS
        and status["completed"] == audit["decisions"] == 768
        and status["updates"] == audit["updates"] == audit["missing"] == 0
        and audit["old_gate"] == "FAIL"
        and audit["winner"] == "none"
        and audit["non_regression"] == "NOT_ESTABLISHED"
        and all(status[k] == v for k, v in run.lineage().items()),
        "sealed complete study",
    )
    name = "RESPONSES.jsonl"
    blob = extract(folder, status, cells, tok) if folder else (ROOT / name).read_bytes()
    need(sha(blob) == COMPACT, "closed responses")
    obs = list(map(json.loads, blob.splitlines()))
    need(
        len(obs) == audit["decisions"]
        and b"".join(map(encoded, obs)) == blob
        and Counter(x["stop_reason"] for x in obs) == audit["stops"]
        and sum(len(x["tail"]) for x in obs) == audit["forwards"],
        "full ledger",
    )
    data = []
    steps = 0
    for r, x in zip(cells, obs, strict=True):
        steps += match(r, x, old)
        data.append(score(r, x, tok))
    need(sum(r["tied"] for r in data) == audit["next_tied"], "preserve ties")
    info, swaps, addr = summarize(data, steps)
    archived = (historical or ROOT / "SCORES.json").read_bytes()
    compare_scores(render(info), archived)
    files = {
        name: blob,
        "PATHS.tsv": table(data),
        "SWAPS.tsv": table(swaps),
        "ADDRESSES.tsv": table(addr),
        "SCORES.json": archived,
    }
    ev = dict(
        terminal=terminal,
        prior=run.TERMINAL,
        source=panel.SOURCE,
        plan=run.DESIGN,
        audit=sha(read),
        cells=PANEL,
        pulses=status["files"]["PULSES.jsonl"]["sha256"],
        products={k: sha(v) for k, v in files.items()},
    )
    files["EVIDENCE.json"] = render(ev)
    need(sha(files["EVIDENCE.json"]) == EVIDENCE, "closed manifest")
    return files


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--terminal", required=True)
    p.add_argument("--folder", type=Path)
    p.add_argument("--historical-scores", type=Path, help="Original SCORES.json for reconstruction")
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    need(a.verify_only or (a.folder and a.historical_scores), "need raw and original scores")
    files = products(
        run.pilot.form.tokenizer(a.tokenizer), a.terminal, a.folder, a.historical_scores
    )
    if not a.verify_only:
        need(not any((ROOT / n).exists() for n in files), "no overwrite")
        for n, d in files.items():
            with (ROOT / n).open("xb") as f:
                f.write(d)
    need(all((ROOT / n).read_bytes() == d for n, d in files.items()), "report mismatch")
    print(files["EVIDENCE.json"].decode().strip())
    print("Portable scores:", PORTABLE, "vs original:", HISTORICAL)
