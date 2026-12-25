"""Offline RELAY01: align both ordinals, crossed depths and actual clean tails."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_relay as replay  # noqa: E402
import v27_station_relay_inputs as selection  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens, sha  # noqa: E402

p, run = replay.p, replay.run
ROOT = run.PLAN.parent
WIDTH = len(list(p.operations()))
ORDER = tuple(p.IDS)
GAPS = ("A", "B")
SIDES = ("upper", "lower")
COHORTS = ("index", "same_above", "other_lower", "other_upper")
PROBES = "OBSERVATIONS.jsonl"
TERMINAL = "b17de12b894febe2ee098f73f823c99f584a043336b262178e880f22ebcb8db9"
SOURCE = "644ee6eecf0b9a4bebdeefda751591a0531d50f3"
COMPACT = "7a64d38da8c419be52375612fb4ee5d94f7e571a20aa2086007e0488fcf023f3"
AUDIT = "50912d6480d12898de1e2bc5d87a0a36773f46f20718c2473a7521a3d6ad4ba7"


def cohort(u):
    return (("same_above", "index") if u["lower_loss"] else ("other_upper", "other_lower"))[
        int(u["side"])
    ]


def projection(x):
    return [x["top"], x["ties"], x["max"], x["z"], *[x["logits"][k] for k in ORDER]]


def extract(raw, terminal):
    need(sha((raw / "FINISHED.json").read_bytes()) == terminal, "sealed terminal")
    record = json.loads((raw / "FINISHED.json").read_bytes())
    blob = (raw / "PULSES.jsonl").read_bytes()
    need(
        record["completed"] == run.COUNT
        and record["status"] == run.STATUS
        and record["files"]["PULSES.jsonl"]["sha256"] == sha(blob)
        and record["plan"] == run.DESIGN
        and record["updates"] == 0,
        "sealed observations",
    )
    out = []
    for i, row in enumerate(map(json.loads, blob.splitlines())):
        need(row["index"] == i, "execution order")
        observed = [
            i,
            projection(row["decision"]),
            row["token_ids"],
            row["stop_reason"],
            row["tail_ref"],
        ]
        views = [list(map(projection, row.get(k, []))) for k in ("tail", "lens")]
        out.append(encoded(observed + views))
    need(len(out) == run.COUNT, "complete panel")
    return b"".join(out)


def logits(x):
    return dict(zip(ORDER, x[4:], strict=True))


def validate(x):
    need(
        isinstance(x, list)
        and len(x) == 4 + len(ORDER)
        and type(x[0]) is int
        and 0 <= x[0] < 32768
        and type(x[1]) is int
        and 1 <= x[1] <= 32768
        and all(type(u) in (float, int) and math.isfinite(u) for u in x[2:]),
        "decision columns",
    )
    k, ties, top, z = x[:4]
    w = logits(x)
    need(
        top <= z <= top + math.log(32768) + 1e-12
        and max(w.values()) <= top
        and all(w[name] == top for name, i in p.IDS.items() if i == k)
        and sum(math.exp(a - z) for a in w.values()) <= 1 + 1e-10
        and replay.greedy_consistent(k, ties, top, z, w),
        "vocabulary consistency",
    )


def pooled(w, s):
    a, b = w[s], w[s.title()]
    return max(a, b) + math.log1p(math.exp(-abs(a - b)))


def margin(x, words):
    w = logits(x)
    a, b = [pooled(w, s) for s in words]
    return b - a, math.exp(a - x[3]) + math.exp(b - x[3])


def axes(h1, h2):
    cue = (h2 - h1) / 2
    pref = (h2 + h1) / 2
    return cue, pref, cue - abs(pref)


def isword(k, s):
    return k in (p.IDS[s], p.IDS[s.title()])


def decode(tok, ids, stop):
    return output_tokens(tok, dict(token_ids=ids, stop_reason=stop), 24)["text"]


def inspect_block(tok, rows, start):
    need(len(rows) == WIDTH, "missing pulse")
    traces = {}
    tails = {}
    for n, ((site, d, r, j), row) in enumerate(zip(p.operations(), rows, strict=True), start):
        i, x, ids, stop, ref, tail, lens = row
        need(
            i == n
            and ids
            and ids[0] == x[0]
            and all(type(u) is int and 0 <= u < 32768 for u in ids),
            "pulse identity",
        )
        for score in [x, *tail, *lens]:
            validate(score)
        key = r, x[0]
        if key not in tails:
            need(ref == i and ids[1:] == [a[0] for a in tail], "tail reference")
            tails[key] = i, ids, stop, tail
        need(
            (ref, ids, stop) == tails[key][:3] and (ref == n or not tail), "recipient-specific tail"
        )
        if site == "clean":
            need(
                len(lens) == 33
                and x == lens[-1]
                and (r < 2 or lens[:5] == traces["clean", 0, j ^ 2]["lens"][:5]),
                "lens mismatch",
            )
        else:
            need(lens == [], "hybrid lens")
            if site == "self" or d == 4 and site in ("memory", "end", "query"):
                need(x == traces["clean", 0, j if site == "memory" else r]["x"], "identity")
            other = {"ask_rest": "ask_end", "query": "memory", "facts": "service"}.get(site)
            if other:
                need(x == traces[other, d, j]["x"], "complement")
        traces[site, d, r] = dict(
            x=x,
            ids=ids,
            stop=stop,
            ref=ref,
            tail=tails[key][3],
            lens=lens,
            text=decode(tok, ids, stop),
        )
    return traces


def item(x, words, j, rep=None):
    h, mass = margin(x, words)
    k, ties, peak, z = x[:4]
    target = words[j]
    w = logits(x)
    score = dict(
        h=h,
        mass=mass,
        top=isword(k, target),
        neighbor=isword(k, words[j ^ 1]),
        lower=k == p.IDS[target],
        tie=ties > 1,
        peak=math.exp(peak - z),
        case=w[target] - w[target.title()],
        target=math.exp(pooled(w, target) - z),
        gap=max(w[target], w[target.title()]) - max(w[words[1 - j]], w[words[1 - j].title()]),
    )
    if rep is not None:
        text = rep["text"]
        score.update(
            bare=rep["stop"] == "eos" and text in (target, target.title()),
            bare_wrong=rep["stop"] == "eos" and text in (words[1 - j], words[1 - j].title()),
            literal=rep["ids"] == [p.IDS[target], 2],
            cap=rep["stop"] == "length",
            end2=rep["ids"][1:] == [2],
            period=rep["ids"][1:] == [p.IDS["."], 2],
            id=k,
            text=text,
            eos=None,
            dot=None,
        )
        if rep["tail"]:
            nxt = rep["tail"][0]
            score.update(
                eos=math.exp(logits(nxt)["eos"] - nxt[3]), dot=math.exp(logits(nxt)["."] - nxt[3])
            )
    return score


def pair(t, words, site, d, g):
    one = []
    for j in (0, 1):
        lens = site == "lens"
        v = t["clean", 0, 2 * g + j] if lens else t[site, d, 2 * g + j]
        one.append(item(v["lens"][d] if lens else v["x"], words, j, None if lens else v))
    a, b = one
    cue, pref, weak = axes(a["h"], b["h"])
    return dict(a=a, b=b, C=cue, P=pref, weak=weak)


def check_history(block, traces, metrics, replies):
    for r, k in enumerate(block["keys"]):
        a = metrics[k]
        b = replies[k]
        t = traces["clean", 0, r]
        ans = block["words"][r % 2]
        v = t["x"]
        w = logits(v)
        h, m = margin(v, block["words"])
        need(
            (v[:2], t["ids"], t["stop"])
            == ([a["top_id"], a["ties"]], b["token_ids"], b["stop_reason"])
            and (w[ans], w[ans.title()]) == (a["canonical"], a["alternate"])
            and a["neighbor"] == block["words"][1 - r % 2]
            and math.isclose(h if r % 2 else -h, a["G"], abs_tol=1e-10, rel_tol=0)
            and math.isclose(m, a["p_target"] + a["p_neighbor"], abs_tol=1e-10, rel_tol=0),
            "clean vs prior choices and mass",
        )


def aggregates(obs):
    need(len(obs) == 20, "stratum denominator")
    a, b = [[q[j] for q in obs] for j in ("a", "b")]

    def both(k):
        return sum(x[k] and y[k] for x, y in zip(a, b, strict=True))

    ss = dict(
        n=len(obs),
        C=mean(q["C"] for q in obs),
        P=mean(q["P"] for q in obs),
        weak=mean(q["weak"] for q in obs),
        positive_C=sum(q["C"] > 0 for q in obs),
        negative_C=sum(q["C"] < 0 for q in obs),
        both_H=sum(q["weak"] > 0 for q in obs),
        top_both=both("top"),
        top_flip=both("neighbor"),
    )
    for i, answers in enumerate((a, b), 1):
        for k in ("h", "gap", "case", "target", "mass", "peak"):
            ss[k + str(i)] = mean(x[k] for x in answers)
        for k in ("top", "tie", "neighbor", "lower"):
            ss[k + str(i)] = sum(x[k] for x in answers)
        ss["other" + str(i)] = len(answers) - ss["top" + str(i)] - ss["neighbor" + str(i)]
    if "bare" not in a[0]:
        return ss
    ss.update(bare_both=both("bare"), literal_both=both("literal"), bare_flip=both("bare_wrong"))
    for i, answers in enumerate((a, b), 1):
        for k in ("bare", "bare_wrong", "literal", "end2", "period", "cap"):
            ss[k + str(i)] = sum(x[k] for x in answers)
        vs = [x for x in answers if x["eos"] is not None]
        ss["next_n" + str(i)] = len(vs)
        for k in ("eos", "dot"):
            ss[k + str(i)] = mean(x[k] for x in vs) if vs else None
    return ss


def compare(obs, base, opposite, ask):
    out = aggregates(obs)
    triples = list(zip(obs, base, opposite, strict=True))
    for k in ("C", "P", "weak"):
        deltas = [x[k] - y[k] for x, y, z in triples]
        out["d" + k] = mean(deltas)
        out["up_" + k] = sum(d > 0 for d in deltas)
        out["down_" + k] = sum(d < 0 for d in deltas)
    for i, j in enumerate(("a", "b"), 1):
        for k in ("top", "bare"):
            out[f"{k}_gain{i}"] = sum(x[j][k] and not y[j][k] for x, y, z in triples)
            out[f"{k}_loss{i}"] = sum(not x[j][k] and y[j][k] for x, y, z in triples)
        out[f"emitted_donor{i}"] = sum(
            x[j]["id"] == (y["b" if j == "a" else "a"] if ask else z[j])["id"]
            for x, y, z in triples
        )
        out[f"changed_id{i}"] = sum(x[j]["id"] != y[j]["id"] for x, y, z in triples)
    for k in ("top", "bare"):
        out[f"{k}_repair_keep"] = sum(
            not y["a"][k] and x["a"][k] and y["b"][k] and x["b"][k] for x, y, z in triples
        )
        out[f"{k}_gain_pair"] = sum(
            not (y["a"][k] and y["b"][k]) and x["a"][k] and x["b"][k] for x, y, z in triples
        )
        out[f"{k}_loss_pair"] = sum(
            y["a"][k] and y["b"][k] and not (x["a"][k] and x["b"][k]) for x, y, z in triples
        )
    out["cue_down_pref_up"] = sum(x["C"] < y["C"] and x["P"] > y["P"] for x, y, z in triples)
    return out


def tsv(data):
    head = list(data[0])

    def fmt(s):
        if s is None:
            return "NA"
        if type(s) is float:
            return f"{s:.9f}"
        return str(s)

    lines = ["\t".join(head)]
    for x in data:
        need(list(x) == head, "rectangular")
        line = "\t".join(map(fmt, x.values()))
        need(
            line.count("\t") == len(head) - 1 and "\n" not in line and "\r" not in line, "plain TSV"
        )
        lines.append(line)
    return ("\n".join(lines) + "\n").encode()


def calculate(path, blob):
    tok = run.base.pilot.form.tokenizer(path)
    _, groups = selection.inputs(path)
    need(
        sha(run.PLAN.read_bytes()) == run.DESIGN
        and sha((ROOT / "GROUPS.jsonl").read_bytes()) == run.SELECTION
        and b"".join(map(encoded, groups)) == (ROOT / "GROUPS.jsonl").read_bytes(),
        "exact historical selection",
    )
    prior = selection.prior.PLAN

    def index(name):
        return {x["key"]: x for x in map(json.loads, (prior / name).read_bytes().splitlines())}

    metrics = index("FIRST_METRICS.jsonl")
    replies = index("REPLIES.jsonl")
    raw = list(map(json.loads, blob.splitlines()))
    need(len(raw) == run.COUNT and b"".join(map(encoded, raw)) == blob, "canonical projection")
    panel = defaultdict(list)
    cases = []
    kinds = [(s, d) for s, d, r, j in p.operations() if not r]
    for i, u in enumerate(groups):
        start = i * WIDTH
        t = inspect_block(tok, raw[start : start + WIDTH], start)
        check_history(u, t, metrics, replies)
        c = cohort(u)
        for g, gap in enumerate(GAPS):
            for site, d in kinds:
                pair_score = pair(t, u["words"], site, d, g)
                panel[c, gap, site, d].append(pair_score)
                if site == "self":
                    need(pair_score == panel[c, gap, "clean", 0][-1], "self pair")
                    continue
                if site == "clean" or c == "index":
                    x = pair_score
                    cases.append(
                        dict(
                            block=i,
                            cohort=c,
                            log=u["log"],
                            platform=u["platform"],
                            nd=u["nd"],
                            row=SIDES[int(u["side"])],
                            one=u["words"][0],
                            two=u["words"][1],
                            gap=gap,
                            site=site,
                            depth=d,
                            text1=json.dumps(x["a"]["text"]),
                            text2=json.dumps(x["b"]["text"]),
                            id1=x["a"]["id"],
                            id2=x["b"]["id"],
                            H1=x["a"]["h"],
                            H2=x["b"]["h"],
                            C=x["C"],
                            P=x["P"],
                            weak=x["weak"],
                            eos1=x["a"]["eos"],
                            eos2=x["b"]["eos"],
                            bare1=int(x["a"]["bare"]),
                            bare2=int(x["b"]["bare"]),
                        )
                    )
            for d in range(33):
                panel[c, gap, "lens", d].append(pair(t, u["words"], "lens", d, g))
    donors = {(s, d, r): j for s, d, r, j in p.operations()}
    curves = []
    lenses = []
    contrast = []
    for c in COHORTS:
        for g, gap in enumerate(GAPS):
            orig = panel[c, gap, "clean", 0]
            opposite = panel[c, GAPS[g ^ 1], "clean", 0]
            contrast.append(
                dict(cohort=c, recipient=gap, **compare(opposite, orig, opposite, False))
            )
            for site, d in kinds:
                # Identity, other ordinal and other gap have different clean references.
                a, b = (donors[site, d, 2 * g + j] for j in (0, 1))
                need(b == (a ^ 1) and (not a % 2 or a // 2 == g), "paired donor geometry")
                source = panel[c, GAPS[a // 2], "clean", 0]
                stats = compare(panel[c, gap, site, d], orig, source, bool(a % 2))
                curves.append(dict(cohort=c, recipient=gap, site=site, depth=d, **stats))
            for d in range(33):
                stats = aggregates(panel[c, gap, "lens", d])
                need(d != 32 or stats.items() <= aggregates(orig).items(), "endpoint scores")
                lenses.append(dict(cohort=c, gap=gap, depth=d, **stats))
    need(len(curves) == 312 and len(lenses) == 264 and len(cases) == 1440, "curve denominators")
    owners = [r for r in raw if r[0] == r[4]]
    info = dict(
        groups=len(groups),
        cohorts=dict(Counter(map(cohort, groups))),
        inputs=len(groups) * 4,
        decisions=len(raw),
        lens=sum(len(r[6]) for r in raw),
        tails=len(owners),
        tail_steps=sum(len(r[5]) for r in owners),
        stops=dict(Counter(r[3] for r in raw)),
        tied=sum(r[1][1] > 1 for r in raw),
        tied_tail_steps=sum(x[1] > 1 for r in owners for x in r[5]),
        top_counts=dict(Counter(str(r[1][0]) for r in raw)),
        by_kind={k: n * len(groups) for k, n in Counter(x[0] for x in p.operations()).items()},
        gap_contrast=contrast,
        updates=0,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )
    return {
        "SCORES.json": (
            json.dumps(info, indent=2, sort_keys=True, allow_nan=False) + "\n"
        ).encode(),
        "CURVES.tsv": tsv(curves),
        "LENS.tsv": tsv(lenses),
        "CASES.tsv": tsv(cases),
    }


def products(path, folder, raw, terminal, source):
    rec = (folder / "FINISHED.json").read_bytes()
    end = json.loads(rec)
    report = (folder / "READBACK.json").read_bytes()
    a = json.loads(report)
    need(
        sha(rec) == a["terminal"] == terminal == TERMINAL
        and end["source"] == a["source"] == source == SOURCE
        and sha(report) == AUDIT
        and all(end[k] == val for k, val in run.lineage().items())
        and end["status"] == run.STATUS
        and end["completed"] == run.COUNT
        and a["missing"] == 0
        and a["updates"] == end["updates"] == 0,
        "receipt",
    )
    blob = extract(raw, terminal) if raw else (folder / PROBES).read_bytes()
    need(sha(blob) == COMPACT, "observation digest")
    files = {PROBES: blob, **calculate(path, blob)}
    s = json.loads(files["SCORES.json"])
    need(
        a["forwards"] == s["decisions"] + s["tail_steps"]
        and a["unique_tails"] == s["tails"]
        and all(
            a[k] == s[k]
            for k in ("stops", "by_kind", "decisions", "old_gate", "winner", "non_regression")
        ),
        "native denominators",
    )
    evidence = dict(
        source=source,
        terminal=terminal,
        audit=sha(report),
        parent=run.TERMINAL,
        plan=run.DESIGN,
        groups=run.SELECTION,
        pulses=end["files"]["PULSES.jsonl"]["sha256"],
        columns=["top_id", "ties", "max", "logsumexp", *ORDER],
        products={k: sha(x) for k, x in files.items()},
    )
    files["EVIDENCE.json"] = (json.dumps(evidence, indent=2, sort_keys=True) + "\n").encode()
    return files


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--raw", type=Path)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    need(args.verify_only or args.raw, "create only from sealed original")
    data = products(args.tokenizer, ROOT, args.raw, args.terminal, args.source)
    if not args.verify_only:
        need(all(not (ROOT / k).exists() for k in data), "no replacement")
        for k, v in data.items():
            with (ROOT / k).open("xb") as out:
                out.write(v)
    need(all((ROOT / k).read_bytes() == v for k, v in data.items()), "report drift")
    print(data["EVIDENCE.json"].decode().strip())
