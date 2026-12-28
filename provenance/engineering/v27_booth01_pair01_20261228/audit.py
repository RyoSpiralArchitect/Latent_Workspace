"""Independent check from decoded, answer-free prompts and raw generations.

No project imports, design indices, label files, model or accelerator required.
The route and display text are the join keys. Run without -O.
"""

import argparse
import base64
import hashlib
import json
import re
import zlib
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import chain, product
from pathlib import Path

import numpy as np
from tokenizers import Tokenizer

if not __debug__:
    raise RuntimeError("run without -O")

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27_booth01_original_20261226"
ROUTES = ("inline", "workspace")
KINDS = ("link", "direct", "composed")
BODIES = ("O", "I", "W")
CHANGES = (("I", "W"), ("O", "W"), ("O", "I"))
STATES = ("00", "01", "10", "11")
VARIABLE = {"bird": "rain", "Bird": "Rain", "glass": "lake", "Glass": "Lake"}
VARYING = set(VARIABLE) | set(VARIABLE.values())


def read(path):
    return json.loads(path.read_bytes())


def rows(path):
    with path.open("rb") as f:
        for line in f:
            yield json.loads(line)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def key(value):
    return hashlib.sha256(json.dumps(value, separators=(",", ":")).encode()).hexdigest()


def parse(tok, prompt):
    # Derive location, target, sibling and opposite answers from text alone.
    text = tok.decode(prompt["query_ids"], skip_special_tokens=False)
    pre, query = text.removesuffix("[/INST]").split("\n\nQuestion: ")
    register = (
        tok.decode(prompt["memory_ids"], skip_special_tokens=False)
        if prompt["memory_ids"]
        else pre.split("\n\n")[1]
    )
    people = tuple(
        re.findall(
            r"^Visitor (\w+) is assigned to booth ([A-Z])\.$",
            register.removeprefix("Record: "),
            re.M,
        )
    )
    facts = tuple(re.findall(r"^Booth ([A-Z]): (\w+), (\w+)\.$", register, re.M))
    assert len(people) == len(facts) == len(dict(people)) == 2
    assert {t[0] for t in facts} == set(dict(people).values()) and len(
        set(dict(people).values())
    ) == 2
    subject = query.removesuffix("?").split()[-1]
    booth = dict(people).get(subject, subject)
    v = next(i for i, (_, t) in enumerate(people) if t == booth)
    f = next(i for i, (t, _, _) in enumerate(facts) if t == booth)
    if query.startswith("Which booth"):
        kind = "link"
        pos = None
        forms = {"target": booth, "opposite": people[1 - v][1]}
    else:
        pos = {"first": 0, "second": 1}[query.split()[3]]
        kind = "direct" if subject == booth else "composed"
        forms = dict(
            target=facts[f][1 + pos],
            sibling=facts[f][2 - pos],
            other_same=facts[1 - f][1 + pos],
            other_crossed=facts[1 - f][2 - pos],
        )
    return ((people, facts), kind, subject, pos), str(v) + str(f), forms


def audit_body(tok, inputs, raw, compact, name, expected):
    trace = raw / "PULSES.jsonl"
    closed = read(raw / "FINISHED.json")
    assert closed["completed"] == 10240 and closed["updates"] == 0
    assert digest(trace) == closed["files"]["PULSES.jsonl"]["sha256"]
    assert digest(raw / "FINISHED.json") == expected["terminal"]
    decisions = compact / (name + "DECISIONS.jsonl")
    replies = compact / (name + "REPLIES.jsonl")
    assert digest(replies) == expected["replies_sha256"]

    @lru_cache(maxsize=48)
    def token(word):
        alt = word[0].swapcase() + word[1:]
        values = []
        for w in (word, alt):
            (item,) = tok.encode(" " + w, add_special_tokens=False).ids
            assert tok.decode([item], skip_special_tokens=False) == w
            values.append(item)
        return values

    answers = {}
    totals = Counter()
    diff = 0.0
    prompts = chain.from_iterable(rows(inputs / (r + ".jsonl")) for r in ROUTES)
    merged = zip(prompts, rows(trace), rows(replies), rows(decisions), strict=True)
    for n, (p, x, reply, s) in enumerate(merged):
        r = ROUTES[n // 5120]
        ref = p["key"]
        assert n == x["index"] and p["route"] == r == s["route"] == x["route"]
        assert ref == x["key"] == reply["key"] == s["key"]
        identity, layout, words = parse(tok, p)
        assert (r, identity) not in answers
        assert words["target"] == s["target"] and identity[1] == s["question_id"][0]
        ids = x["token_ids"]
        assert len(x["path"]) == len(ids) and 1 <= len(ids) <= 24 and 2 not in ids[:-1]
        assert s["token_ids"] == reply["token_ids"] == ids
        eos = ids[-1] == 2
        assert eos or len(ids) == 24
        assert x["stop_reason"] == reply["stop_reason"] == ("eos" if eos else "length")
        assert s["stop"] == ("eos" if eos else "cap")
        text = tok.decode(ids[:-1] if eos else ids, skip_special_tokens=False)
        assert x["text"] == text == s["text"]
        blob = zlib.decompress(base64.b64decode(x["first"]["vector"], validate=True))
        sha = hashlib.sha256(blob).hexdigest()
        assert sha == x["first"]["sha256"] == s["first_sha256"]
        assert x["first"]["native_dtype"] == "torch.bfloat16"
        vec = np.frombuffer(blob, dtype="<f4").astype(float)
        assert vec.shape == (32768,) and np.isfinite(vec).all()
        maxima = np.flatnonzero(vec == vec.max()).tolist()
        assert ids[0] == x["first"]["argmax_id"] == maxima[0]
        assert s["winner_set"] == maxima and s["ties"] == x["first"]["top_ties"] == len(maxima)
        for j, t in enumerate(x["path"]):
            assert t["prefix"] == key([r, p["query_ids"] + ids[:j], p["memory_ids"]])
            assert t["chosen"] == ids[j] and t["peak"] >= t["eos"]
            if not j:
                assert t["prefix"] == ref and t["vector_sha256"] == sha and t["ties"] == len(maxima)
                assert t["peak"] == vec.max() and t["eos"] == vec[2]
            if j == 1:
                assert t["peak"] - t["eos"] == s["step2_eos_deficit"]
            if ids[j] == 2:
                assert t["peak"] == t["eos"]
            totals["step_ties"] += int(t["ties"] > 1)
        origins = {i: k for k, word in words.items() for i in token(word)}
        assert sorted(origins) == [i for i, _ in s["logits"]]
        assert all(vec[i] == v for i, v in s["logits"])
        outside = vec.copy()
        outside[list(origins)] = -np.inf
        assert s["best_outside"] == [int(outside.argmax()), float(outside.max())]
        target, peer, *_ = map(token, words.values())
        mass = float(np.exp(np.logaddexp.reduce(vec[target + peer]) - np.logaddexp.reduce(vec)))
        assert mass == s["pair_mass"]
        assert s["margin"] == np.logaddexp(*vec[target]) - np.logaddexp(*vec[peer])
        assert s["requested_case_gap"] == vec[target[0]] - vec[target[1]]
        assert s["best_vs_outside"] == max(vec[target]) - outside.max()
        shifted = np.exp(vec - vec.max())
        d = abs(float(shifted[target + peer].sum() / shifted.sum()) - mass)
        diff = max(diff, d)
        totals["alternative_difference_over_1e_12"] += int(d > 1e-12)
        origin = origins.get(ids[0], "outside")
        assert origin == s["origin"]
        bare = eos and text in [tok.decode([t], skip_special_tokens=False) for t in target]
        flags = dict(
            first=origin == "target",
            exact_first=ids[0] == target[0],
            bare=bare,
            exact=eos and text == words["target"],
            canonical=ids == [target[0], 2],
            immediate_eos=eos and len(ids) == 2,
        )
        assert all(s[k] is v for k, v in flags.items())
        answers[r, identity] = dict(
            **flags,
            layout=layout,
            word=words["target"],
            origin=origin,
            cap=not eos,
            tied=len(maxima) > 1,
            key=ref,
        )
        totals.update(
            steps=len(ids), first_ties=int(len(maxima) > 1), caps=int(not eos), logits=len(vec)
        )
    assert len(answers) == 10240 and totals["steps"] == expected["forwards"]
    assert totals["caps"] == expected["stops"].get("length", 0)
    assert totals["step_ties"] == expected["steps_with_ties"]
    assert totals["first_ties"] == 10240 - expected["native_top_ties"]["1"]
    return answers, dict(
        **totals,
        alternative_max_abs=diff,
        verified=len(answers),
        decisions_sha256=digest(decisions),
        terminal=expected["terminal"],
    )


def fold(display):
    people, facts = display
    # Change bird to rain, glass to lake. Keep the people and fact lines in order.
    return people, tuple((code, VARIABLE.get(a, a), VARIABLE.get(b, b)) for code, a, b in facts)


def unlink(display):
    people, facts = display
    return tuple(s[0] for s in people), facts


def grouped(keys, f, n, size):
    groups = defaultdict(list)
    for k in keys:
        groups[f(k)].append(k)
    assert len(groups) == n and all(len(g) == size for g in groups.values())
    return groups


def mapped(data, fn):
    return {m: {r: fn(o, r) for r in ROUTES} for m, o in data.items()}


def flags(keys, predicate):
    return {k for k in keys if predicate(k)}


def counts(table):
    return {r: {m: len(d[r]) for m, d in table.items()} for r in ROUTES}


def compare(keys, values, observed):
    assert observed["n"] == len(keys)
    assert counts(values) == {r: observed[r]["counts"] for r in ROUTES}
    for x, y in CHANGES:
        src, dest = values[x], values[y]
        for r in ROUTES:
            left, right = src[r], dest[r]
            assert left | right <= set(keys)
            assert observed[r]["flows"][x + "_to_" + y] == dict(
                n=len(keys),
                gain=len(right - left),
                loss=len(left - right),
                both=len(left & right),
                neither=len(set(keys) - left - right),
                reference=len(left),
                comparison=len(right),
            )
        diffs = Counter(
            (k in dest["workspace"])
            - (k in src["workspace"])
            - (k in dest["inline"])
            + (k in src["inline"])
            for k in keys
        )
        assert observed[x + "_to_" + y + "_interaction"] == dict(
            net=sum(k * v for k, v in diffs.items()),
            distribution={str(i): diffs[i] for i in range(-2, 3)},
        )


def ordinal_check(data, items, r, kind, ordinal):
    pairs = grouped(items, lambda k: k[:3], 1024, 2)
    for k in pairs:
        pairs[k].sort(key=lambda case: case[3])
    layout = grouped(pairs, lambda k: data["O"][r, pairs[k][0]]["layout"], 4, 256)
    for pattern, subset in [("all", list(pairs)), *layout.items()]:
        result = ordinal[r][kind]
        table = result["all"] if pattern == "all" else result["by_layout"][pattern]
        for metric in ("first", "bare"):
            for x, y in CHANGES:

                def marks(m, k):
                    return "".join(str(int(data[m][r, i][metric])) for i in pairs[k])

                hits = Counter((marks(x, k), marks(y, k)) for k in subset)
                values = table[metric][x + "_to_" + y]
                assert values["n"] == len(subset)
                assert values["table"] == {i: {j: hits[i, j] for j in STATES} for i in STATES}


def exchange_check(data, items, results, check):
    edges = grouped(items, lambda k: (unlink(k[0]), k[2], k[3]), 1024, 2)

    def good(o, j):
        for display, _, person, position in edges[j]:
            letter = dict(display[0])[person]
            for r in ROUTES:
                if (
                    not o[r, (display, "link", person, None)]["bare"]
                    or not o[r, (display, "direct", letter, position)]["bare"]
                ):
                    return False
        return True

    eligible = flags(edges, lambda j: good(data["O"], j))
    assert len(eligible) == 523
    for name, subset in [
        ("all", set(edges)),
        ("fixed_eligible", eligible),
        ("fixed_other", set(edges) - eligible),
    ]:
        for metric in ("first", "bare"):
            passed = mapped(
                data, lambda o, r: flags(subset, lambda j: all(o[r, k][metric] for k in edges[j]))
            )
            if check:
                compare(subset, passed, results["exchanges"][name][metric])
            if metric == "bare" and name == "fixed_eligible":
                out = counts(passed)
                assert out["inline"]["O"] == 239 and out["workspace"]["O"] == 391
    return out


def check_scores(data, folder):
    check = folder is not None
    results = read(folder / "ADDRESS.json") if check else {}
    ordinal = read(folder / "ORDINAL.json") if check else {}
    form = read(folder / "FORMS.json") if check else {}
    raw = data["O"]
    keys = {k for r, k in raw if r == "inline"}
    assert len(keys) == 5120 and all(set(o) == set(product(ROUTES, keys)) for o in data.values())
    controls = grouped([k for k in keys if k[1] != "composed"], lambda k: fold(k[0]), 256, 12)
    doubles = grouped(controls, unlink, 128, 2)
    cover = {
        m: flags(controls, lambda j: all(o[r, i]["bare"] for i in controls[j] for r in ROUTES))
        for m, o in data.items()
    }
    bound = {m: flags(doubles, lambda j: set(doubles[j]) <= v) for m, v in cover.items()}
    assert len(cover["O"]) == 34 and len(bound["O"]) == 9
    if check:
        for name, value in (("24", cover), ("48", bound)):
            assert {m: len(s) for m, s in value.items()} == results["coverage"][name]["totals"]
    summary = dict(
        controls={m: len(s) for m, s in cover.items()},
        both_controls={m: len(s) for m, s in bound.items()},
    )
    for kind in KINDS:
        items = {k for k in keys if k[1] == kind}
        assert len(items) == (1024 if kind == "link" else 2048)
        if check:
            for m, r in product(BODIES, ROUTES):
                section = form[r][kind]["all"][m]
                assert section["n"] == len(items)
                for label in ("first", "bare", "canonical", "exact_first", "exact"):
                    assert section["hits"][label] == sum(data[m][r, i][label] for i in items)
                assert section["origins"] == Counter(data[m][r, i]["origin"] for i in items)
                assert section["cap"] == sum(data[m][r, i]["cap"] for i in items)
                assert section["ties"] == sum(data[m][r, i]["tied"] for i in items)
            if kind != "link":
                for route in ROUTES:
                    ordinal_check(data, items, route, kind, ordinal)
        if kind == "composed":
            summary["fixed_523"] = exchange_check(data, items, results, check)
        for metric in ("first", "bare", "canonical", "exact"):
            successes = mapped(data, lambda o, r: flags(items, lambda j: o[r, j][metric]))
            if check:
                compare(items, successes, results["decisions"][kind][metric])
            if kind == "link":
                continue

            def collapse(view):
                return mapped(
                    data, lambda o, r: flags(view, lambda j: all(o[r, i][metric] for i in view[j]))
                )

            def reordered(k):
                (a, b), _, subject, pos = k
                return tuple(sorted(a)), tuple(sorted(b)), subject, pos

            order = grouped(items, reordered, 512, 4)
            if check:
                compare(order, collapse(order), results["decisions"][kind]["all_four"][metric])
            edits = grouped(items, lambda k: fold(k[0]), 256, 8)
            assert edits.keys() == controls.keys()
            results_here = results["edits"][kind][metric] if check else None
            for field, variable, size in (
                ("protected", False, 6),
                ("target", True, 2),
                ("joint", None, 8),
            ):
                sub = {
                    j: [
                        i
                        for i in chunk
                        if variable is None or (raw["inline", i]["word"] in VARYING) == variable
                    ]
                    for j, chunk in edits.items()
                }
                assert all(len(seq) == size for seq in sub.values())
                wins = collapse(sub)
                if check:
                    compare(edits, wins, results_here[field])
            # Both assignments are the same physical booth rows with the two
            # visitor-to-letter mappings exchanged. Never count them twice.
            complete = {j: edits[a] + edits[b] for j, (a, b) in doubles.items()}
            double = collapse(complete)
            if check:
                compare(doubles, double, results_here["double"])
                for label, groups, frozen in (
                    ("original_24", edits, cover["O"]),
                    ("original_48", complete, bound["O"]),
                ):
                    for value in (0, 1):
                        keep = {j: g for j, g in groups.items() if (j in frozen) == bool(value)}
                        compare(keep, collapse(keep), results_here[label][str(value)])
            if kind == "composed" and metric == "bare":
                summary.update(joint=counts(wins), double=counts(double))
    assert [summary["joint"][r]["O"] for r in ROUTES] == [37, 73]
    assert [summary["double"][r]["O"] for r in ROUTES] == [0, 8]
    return summary


def build(args):
    tok = Tokenizer.from_file(str(args.tokenizer))
    original = args.original
    assert (
        digest(OLD / "EVIDENCE.json")
        == "86ecce345e6e618825639bf7b6e7f329261e1bc7a807eed206d941625183d793"
    )
    original_pin = read(OLD / "EVIDENCE.json")["products"]
    assert digest(OLD / "READBACK.json") == original_pin["READBACK.json"]
    assert digest(OLD / "DECISIONS.jsonl") == original_pin["DECISIONS.jsonl"]
    assert digest(args.tokenizer) == read(OLD / "FINISHED.json")["tokenizer"]
    data = {}
    evidence = {}
    data["O"], evidence["O"] = audit_body(
        tok, original / "inputs/prompts", original / "furnace", OLD, "", read(OLD / "READBACK.json")
    )
    if args.pair:
        compact = HERE / "compact"
        analysis = HERE / "analysis"
        seal = read(analysis / "VERIFIED.json")
        assert digest(compact / "READBACK.json") == seal["input_sha256"]
        assert all(digest(analysis / f) == v for f, v in seal["outputs"].items())
        report = read(compact / "READBACK.json")
        assert digest(args.pair / "furnace/FINISHED.json") == report["terminal"] == args.terminal
        for r in ROUTES:
            path = Path("inputs/prompts") / (r + ".jsonl")
            assert (args.pair / path).read_bytes() == (original / path).read_bytes()
        for m in BODIES[1:]:
            data[m], evidence[m] = audit_body(
                tok,
                args.pair / "inputs/prompts",
                args.pair / "furnace" / m,
                compact,
                m + "_",
                report["reports"][m],
            )
            assert evidence[m]["decisions_sha256"] == report["files"][m + "_DECISIONS.jsonl"]
    stats = check_scores(data, analysis if args.pair else None)
    return dict(
        raw=evidence,
        counts=stats,
        terminal=args.terminal,
        analysis_sha256=digest(analysis / "VERIFIED.json") if args.pair else None,
        scope=(
            "Decoded text and full first vectors; later steps verify saved "
            "prefixes, choices and witnesses only."
        ),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--original", type=Path, required=True)
    ap.add_argument("--pair", type=Path)
    ap.add_argument("--terminal")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if bool(args.pair) != bool(args.terminal) or (args.write and not args.pair):
        ap.error("supply the closed pair and terminal together; no writes for O-only check")
    blob = json.dumps(build(args), indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.pair:
        out = HERE / "CROSSCHECK.json"
        if args.write:
            with out.open("x") as f:
                f.write(blob)
        assert out.read_bytes() == blob.encode()
    print(blob, end="")
