"""Read only closed TAIL01 records. All outcomes are conditional, never answer credit."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_tail as verify  # noqa: E402
import v27_station_tail_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens, sha  # noqa: E402

run = verify.run
ROOT = panel.ROOT
SOURCE = "109056bb933f9ff60bfd6c6787bf385dd2c0716e"
SUPPORT = "342342d79ae219ec7dff3abff47611772a44e7b80eeead9d1b261af02cdc81a5"
LABELS = ("first", "second")
FORMS = ("lower", "title")
CLASSES = ("eos", "period", "extra", "cap")
COHORTS = panel.prior.COHORTS
PROJECTION = "RESPONSES.jsonl"
TERMINAL = "99413e23737cd2805c88e7c04fed3fc51825d257d95b3474b5e6fbda2b5a9769"
AUDIT = "a22a7759a3d67577c0c9b1a1792424b572a9db0e202aaa151aab8e488b2b84f0"
COMPACT = "3f649335a9c4da2ccfc77fc4c7940b472c9b69ba48bea80b2994219320a00052"


def extract(folder, terminal):
    receipt = (folder / "FINISHED.json").read_bytes()
    record = json.loads(receipt)
    blob = (folder / "PULSES.jsonl").read_bytes()
    need(
        sha(receipt) == terminal
        and sha(blob) == record["files"]["PULSES.jsonl"]["sha256"]
        and record["completed"] == run.COUNT
        and record["source"] == SOURCE
        and record["status"] == run.STATUS,
        "native manifest",
    )
    projected = []
    for raw in blob.splitlines():
        x = json.loads(raw)
        v = verify.pilot.vector(x["first"])
        a = x["tail"][0]
        need(x["first"]["sha256"] == a["sha256"], "next digest")
        # Preserve the normalizer, named scores, step identities and literal sequence.
        projected.append(
            encoded(
                dict(
                    index=x["index"],
                    key=x["key"],
                    forced=x["forced"],
                    token_ids=x["token_ids"],
                    stop_reason=x["stop_reason"],
                    text=x["text"],
                    next_scores={k: float(v[t]) for k, t in run.TOKENS.items()},
                    tail=x["tail"],
                )
            )
        )
    need(len(projected) == run.COUNT, "all native rows")
    return b"".join(projected)


def shared(z):
    return panel.prior.projection(z)


def native_match(parent, history):
    p = parent / "furnace"
    terminal = (p / "FINISHED.json").read_bytes()
    prior_blob = (p / "PULSES.jsonl").read_bytes()
    need(
        sha(terminal) == run.TERMINAL
        and sha(prior_blob) == json.loads(terminal)["files"]["PULSES.jsonl"]["sha256"],
        "prior raw",
    )
    old = [json.loads(v) for v in prior_blob.splitlines()]
    need(len(old) == len(history) == 12480, "prior length")
    for x, r in zip(old, history, strict=True):
        need(
            [
                x["index"],
                shared(x["decision"]),
                x["token_ids"],
                x["stop_reason"],
                x["tail_ref"],
                list(map(shared, x.get("tail", []))),
                list(map(shared, x.get("lens", []))),
            ]
            == r,
            "prior extraction",
        )
    return old


def stop(ids, reason):
    if reason == "length":
        return "cap"
    if ids[1:] == [2]:
        return "eos"
    if ids[1:] == [29491, 2]:
        return "period"
    return "extra"


def score(i, x, u, old, tok, full):
    k, c, j = panel.OPS[i % 8]
    key = u["keys"][j]
    w = u["words"][k]
    forced = run.probe.IDS[w.title() if c else w]
    ids = x["token_ids"]
    tail = x["tail"]
    need(
        set(x)
        == {"key", "forced", "token_ids", "stop_reason", "tail", "text", "next_scores", "index"}
        and (x["index"], x["key"], x["forced"]) == (i, key, forced)
        and i // 8 == u["layout"]
        and ids == [forced, *[t["top"] for t in tail]]
        and tail
        and output_tokens(tok, x, 24)["text"] == x["text"],
        "ordered clean suffix",
    )
    for t in tail:
        verify.relay.decision(t)
    ref = u["refs"][i % 8]
    kind = "new"
    if ref is not None:
        y = old[ref]
        need(
            y[4] == ref and y[2:4] == [ids, x["stop_reason"]] and y[5] == list(map(shared, tail)),
            "prior tail projection",
        )
        if full is not None:
            prev = full[ref]
            need(
                prev["recipient"] == key
                and prev["tail"] == tail
                and prev["text"] == x["text"]
                and prev["token_ids"] == ids,
                "prior per-step vectors",
            )
        kind = "clean" if ref % panel.prior.WIDTH < 4 else "pulse_only"
    v = tail[0]
    z = x["next_scores"]
    need(
        set(z) == set(run.TOKENS)
        and z["eos"] == v["logits"]["eos"]
        and z["period"] == v["logits"]["."]
        and all(math.isfinite(b) and b <= v["max"] for b in z.values())
        and all(z[s] == v["max"] for s, b in run.TOKENS.items() if b == v["top"]),
        "next projection",
    )

    chance = {s: math.exp(a - v["z"]) for s, a in z.items()}
    need(sum(chance.values()) <= 1 + 1e-10, "named mass")
    chance["rest"] = max(0, 1 - sum(chance.values()))
    chance["paren"] = chance["open"] + chance["spaced_open"]
    reason = stop(ids, x["stop_reason"])
    return dict(
        i=i,
        k=k,
        c=c,
        j=j,
        forced=forced,
        stop=reason,
        share=kind,
        prior=ref,
        txt=x["text"],
        ext=reason in ("extra", "cap"),
        tie=v["ties"] > 1,
        top=ids[1],
        n=len(ids) - 1 - int(x["stop_reason"] == "eos"),
        full_length=len(ids),
        p=chance,
        logit=z,
        anchor=u["layout"],
        score_stop=v["logits"]["eos"] - v["max"],
    )


def labels(u):
    return [
        "all",
        "prior91" if u["covered"] else "prior69",
        f"gap_{u['gap']}",
        u["cohort"] + "_" + u["gap"],
        "first_" + u["words"][0],
        "second_" + u["words"][1],
        "repeat" if u["first_repeated"] else "unique",
        u["row"],
        "nd_" + u["nd"],
        "log_" + u["log"],
    ]


def line(u):
    return {
        k: u[k]
        for k in (
            "layout",
            "block",
            "log",
            "platform",
            "nd",
            "row",
            "gap",
            "cohort",
            "covered",
            "first_repeated",
        )
    }


def pairs(u, s):
    for k in (0, 1):
        for c in (0, 1):
            x, y = s[4 * k + 2 * c : 4 * k + 2 * c + 2]
            need(
                x["forced"] == y["forced"]
                and [x["j"], y["j"]] == [0, 1]
                and x["anchor"] == y["anchor"] == u["layout"],
                "aligned ordinal pair",
            )
            r = dict(
                **line(u),
                slot=k + 1,
                word=u["words"][k],
                form=FORMS[c],
                token=x["forced"],
                old_match=c in u["matched_forms"][k],
                index1=x["i"],
                index2=y["i"],
                source1=x["share"],
                source2=y["share"],
                next1=x["top"],
                next2=y["top"],
                tie1=x["tie"],
                tie2=y["tie"],
                ending1=x["stop"],
                ending2=y["stop"],
                n1=x["n"],
                n2=y["n"],
                text1=json.dumps(x["txt"]),
                text2=json.dumps(y["txt"]),
            )
            for name in (*run.TOKENS, "paren", "rest"):
                r[f"p_{name}1"] = x["p"][name]
                r[f"p_{name}2"] = y["p"][name]
            r.update(
                delta_eos=y["p"]["eos"] - x["p"]["eos"],
                changed=x["txt"] != y["txt"],
                changed_next=x["top"] != y["top"],
                tie=x["tie"] or y["tie"],
            )
            yield r


def transition(a, b):
    return Counter(x + "->" + y for x, y in zip(a, b, strict=True))


def signs(d):
    return dict(down=sum(x < 0 for x in d), zero=sum(x == 0 for x in d), up=sum(x > 0 for x in d))


def by_word(q):
    n = len(q)
    need(n > 0, "empty cell")
    values = [r["delta_eos"] for r in q]
    return dict(
        n=n,
        mean_delta=mean(values),
        median_delta=median(values),
        sign=signs(values),
        transitions=transition([r["ending1"] for r in q], [r["ending2"] for r in q]),
        tied=sum(r["tie"] for r in q),
        changed_text=sum(r["changed"] for r in q),
        changed_next=sum(r["changed_next"] for r in q),
        **{
            f"ask{j}": dict(
                endings=Counter(r[f"ending{j}"] for r in q),
                extra_or_cap=sum(r[f"ending{j}"] in ("extra", "cap") for r in q),
                ties=sum(r[f"tie{j}"] for r in q),
                mean_suffix_tokens=mean(r[f"n{j}"] for r in q),
                p={k: mean(r[f"p_{k}{j}"] for r in q) for k in (*run.TOKENS, "paren", "rest")},
            )
            for j in (1, 2)
        },
    )


def cell(rows, slot):
    return [rows[2 * slot], rows[2 * slot + 1]]


def conclusion(group, restrict=False):
    """One vote per layout for mean effect. Shared-form controls never use a new prefix."""
    n = len(group)
    stats = []
    contrasts = []
    for k in (0, 1):
        lists = [cell(q, k) for q in group]
        if restrict:
            lists = [[x for x in q if x["old_match"]] for q in lists]
        delta = [mean(x["delta_eos"] for x in q) for q in lists]
        contrasts.append(delta)
        ext = [sum(x["ending2"] in ("cap", "extra") for x in q) for q in lists]
        stats.append(
            dict(
                layouts=n,
                comparisons=sum(map(len, lists)),
                sign=signs(delta),
                mean_delta=mean(delta),
                median_delta=median(delta),
                mean_eos=[mean(mean(x[f"p_eos{j}"] for x in q) for q in lists) for j in (1, 2)],
                q2_extend_any=sum(t > 0 for t in ext),
                q2_extend_all=sum(t == len(q) for t, q in zip(ext, lists, strict=True)),
                stop_disagreement=[
                    sum(len({x[f"ending{j}"] for x in q}) > 1 for q in lists) for j in (1, 2)
                ],
            )
        )
    inter = [x - y for x, y in zip(*contrasts, strict=True)]
    return dict(n=n, slots=stats, interaction=mean(inter), median=median(inter), sign=signs(inter))


def sensitivity(group):
    lower = [q[0] for q in group]
    title = [q[1] for q in group]
    return [
        dict(
            ask=j,
            states=transition([x[f"ending{j}"] for x in lower], [x[f"ending{j}"] for x in title]),
            delta_eos=mean(
                y[f"p_eos{j}"] - x[f"p_eos{j}"] for x, y in zip(lower, title, strict=True)
            ),
        )
        for j in (1, 2)
    ]


def stratify(rows):
    need(len(rows) == 160, "whole panel")
    grouped = defaultdict(list)
    for u, group in rows:
        for name in labels(u):
            grouped[name].append(group)
    reports = {}
    for key, sub in grouped.items():
        stats = conclusion(sub)
        forms = {}
        for k in range(2):
            z = [cell(q, k) for q in sub]
            forms[LABELS[k]] = dict(
                pooled=by_word([x for q in z for x in q]),
                lower=by_word([q[0] for q in z]),
                title=by_word([q[1] for q in z]),
                case_pairs=sensitivity(z),
            )
        stats["forms"] = forms
        reports[key] = stats
    return reports, conclusion(grouped["prior91"], restrict=True)


def table(groups):
    lines = []
    import csv
    from io import StringIO

    file = StringIO()
    for u, h in groups:
        for r in h:
            lines.append(
                {
                    k: (int(v) if type(v) is bool else f"{v:.10f}" if type(v) is float else v)
                    for k, v in r.items()
                }
            )

    def safe(x):
        return not any(s in str(x) for s in ("\r", "\t", "\n"))

    need(len(lines) == 640 and all(safe(x) for q in lines for x in q.values()), "escaped table")
    writer = csv.DictWriter(
        file,
        fieldnames=list(lines[0]),
        delimiter="\t",
        lineterminator="\n",
        quoting=csv.QUOTE_NONE,
        quotechar=None,
    )
    writer.writeheader()
    writer.writerows(lines)
    return file.getvalue().encode()


def render(obj):
    return (json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def products(path, terminal, folder=None, previous=None):
    tok = run.pilot.form.tokenizer(path)
    support, old = panel.support()
    manifest = b"".join(map(encoded, support))
    need(
        sha(manifest) == SUPPORT and (ROOT / "SUPPORT.jsonl").read_bytes() == manifest,
        "frozen layout map",
    )
    end = (ROOT / "FINISHED.json").read_bytes()
    audit = (ROOT / "READBACK.json").read_bytes()
    rec = json.loads(end)
    z = json.loads(audit)
    need(
        sha(end) == z["terminal"] == terminal == TERMINAL
        and sha(audit) == AUDIT
        and rec["source"] == z["source"] == SOURCE
        and rec["completed"] == z["decisions"] == run.COUNT
        and rec["status"] == run.STATUS
        and rec["updates"] == z["updates"] == z["missing"] == 0
        and all(rec[k] == v for k, v in run.lineage().items()),
        "source and complete receipt",
    )
    full = native_match(previous, old) if previous else None
    data = extract(folder, terminal) if folder else (ROOT / PROJECTION).read_bytes()
    need(sha(data) == COMPACT, "projection drift")
    xs = list(map(json.loads, data.splitlines()))
    need(len(xs) == run.COUNT and b"".join(map(encoded, xs)) == data, "canonical rows")

    cells = [score(i, x, support[i // 8], old, tok, full) for i, x in enumerate(xs)]
    prior_count = Counter(x["share"] for x in cells)
    need(
        prior_count == dict(clean=320, pulse_only=305, new=655)
        and z["forwards"] == sum(x["full_length"] - 1 for x in cells)
        and z["next_tied"] == sum(x["tie"] for x in cells)
        and z["stops"] == Counter(x["stop_reason"] for x in xs),
        "complete decoder replay",
    )
    groups = [(u, list(pairs(u, cells[i * 8 : i * 8 + 8]))) for i, u in enumerate(support)]
    summaries, control = stratify(groups)
    info = dict(
        layouts=160,
        pairs=640,
        forced=1280,
        updates=0,
        stops=Counter(x["stop"] for x in cells),
        ties=z["next_tied"],
        previous=prior_count,
        matched_prior_control=control,
        groups=summaries,
        old_gate=z["old_gate"],
        winner=z["winner"],
        non_regression=z["non_regression"],
    )
    files = {PROJECTION: data, "PAIRS.tsv": table(groups), "SCORES.json": render(info)}
    evidence = dict(
        plan=run.DESIGN,
        source=SOURCE,
        terminal=terminal,
        prior=run.TERMINAL,
        layouts=SUPPORT,
        audit=sha(audit),
        pulses=rec["files"]["PULSES.jsonl"]["sha256"],
        products={name: sha(value) for name, value in files.items()},
    )
    files["EVIDENCE.json"] = render(evidence)
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", required=True, type=Path)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--folder", type=Path)
    ap.add_argument("--previous", type=Path)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    need(
        bool(args.folder) == bool(args.previous) and (args.verify_only or args.folder),
        "private paired inputs required for creation",
    )
    data = products(args.tokenizer, args.terminal, args.folder, args.previous)
    if not args.verify_only:
        need(not any((ROOT / f).exists() for f in data), "no replacement")
        for f, raw in data.items():
            with (ROOT / f).open("xb") as fp:
                fp.write(raw)
    need(all((ROOT / f).read_bytes() == raw for f, raw in data.items()), "portable products")
    print(data["EVIDENCE.json"].decode().strip())
