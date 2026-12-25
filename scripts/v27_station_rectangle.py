"""Station-02: input-only development cross for X2; no model or training data creation."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import v27_crossed_bank as x2  # noqa: E402
from prepare_v27_selectivity_inputs import canonical, need, render, sha, tokenizer  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_x2_design01_20261219"
TRAINS = (("602", "158"), ("637", "213"), ("364", "541"), ("587", "326"))
PLATFORMS = ("CB", "RT", "FG", "MW")
WORDS = ("tree", "stone", "fish", "moon")
ORD = ("first", "second")
ROUTES = ("inline", "workspace")
DIMS = (
    "links",
    "tags",
    "line",
    "changed_slot",
    "stable_slot",
    "stable_echo",
    "repeat_new",
    "after",
)
INST = "Use only the station log. Answer with "
CAP = 24


def records():
    for g in range(4):
        letters = PLATFORMS[g]
        trains = TRAINS[g]
        old, new, stable, filler = WORDS[g:] + WORDS[:g]
        for bits in product((0, 1), repeat=len(DIMS)):
            link, tag, line, t, s, k, e, z = bits
            # k controls duplication of the stable answer, e which side of the edit repeats.
            # These are independent of both true ordinals and of the displayed fact order.
            a = ((old, new)[z], stable if k else filler)[:: 1 - 2 * t]
            b = (stable, (old, new)[e])[:: 1 - 2 * s]
            letters_by_train = [letters[j ^ link] for j in range(2)]
            links = [
                f"Train {n} stops at platform {letter}."
                for n, letter in zip(trains, letters_by_train, strict=True)
            ]
            facts = [f"Platform {letters[i ^ tag]}: {p}, {q}." for i, (p, q) in enumerate((a, b))]
            log = "\n".join(links[:: 1 - 2 * (g % 2)] + facts[:: 1 - 2 * line])
            yield dict(
                group=g,
                **dict(zip(DIMS, bits, strict=True)),
                record=log,
                cells=(a, b),
                key="s2." + str(g) + "." + "".join(map(str, bits)),
            )


def questions(r):
    letters = PLATFORMS[r["group"]]
    trains = TRAINS[r["group"]]
    for j, train in enumerate(trains):
        yield (
            "link",
            j,
            None,
            f"Which platform does train {train} stop at?",
            letters[j ^ r["links"]],
        )
        for pos, ord in enumerate(ORD):
            lit = f"What is the {ord} word at platform {letters[j]}?"
            joined = f"What is the {ord} word at the platform where train {train} stops?"
            yield "direct", j, pos, lit, r["cells"][j ^ r["tags"]][pos]
            yield "composed", j, pos, joined, r["cells"][j ^ r["tags"] ^ r["links"]][pos]


def solve(record, question):
    """Solve the printed log, independently of all generation indices."""
    lines = record.splitlines()
    need(len(lines) == 4, "literal record")
    dest = dict(
        re.fullmatch(r"Train (\d+) stops at platform ([A-Z])\.", x).groups() for x in lines[:2]
    )
    facts = {
        letter: (a, b)
        for letter, a, b in (
            re.fullmatch(r"Platform ([A-Z]): ([a-z]+), ([a-z]+)\.", x).groups() for x in lines[2:]
        )
    }
    need(len(dest) == len(facts) == 2 and set(dest.values()) == facts.keys(), "bijection")
    train = re.search(r"train (\d+)", question)
    letter = dest[train[1]] if train else question[-2]
    if question.startswith("Which "):
        return letter
    ordinal = re.search(r"the (first|second) word", question)[1]
    return facts[letter][ORD.index(ordinal)]


def physical(r):
    return sha(r["record"].encode())


def inputs():
    for r in records():
        for kind, j, s, q, gold in questions(r):
            need(solve(r["record"], q) == gold, "literal oracle")
            yield r, kind, j, s, q, gold


def signature(route, q, m):
    return sha(canonical([route, q, m]))


def material(tokenizer_path):
    tok = tokenizer(tokenizer_path)

    @lru_cache(maxsize=65536)
    def enc(s):
        return tok.encode(s, add_special_tokens=False).ids

    tasks = {}
    labels = {}
    for r, kind, j, s, q, gold in inputs():
        link = kind == "link"
        inst = INST + ("the single platform letter only." if link else "the requested word alone.")
        title = gold.lower() if link else gold.title()
        for route in ROUTES:
            inline = route == "inline"
            prompt = render(inst, q, r["record"] if inline else None)
            query = enc(prompt)
            memory = [] if inline else enc("Record: " + r["record"])
            key = signature(route, query, memory)

            need(query[:2] == [1, 3] and query[-1] == 4, "opaque prompt key or delimiter")
            need(
                len(memory) <= 128 and len(query) + len(memory) + CAP <= 256,
                "fixed context plus generation cap",
            )
            for word in (gold, title):
                ids = enc(" " + word)
                need(
                    len(ids) == 1 and enc(prompt + " " + word + "</s>") == query + ids + [2],
                    "response token",
                )
            task = dict(key=key, route=route, query_ids=query, memory_ids=memory)
            answer = dict(
                key=key,
                route=route,
                record=physical(r),
                kind=kind,
                entity=j,
                slot=s,
                answer=gold,
                answer_id=enc(" " + gold)[0],
                alternate_id=enc(" " + title)[0],
            )
            need(
                tasks.setdefault(key, task) == task and labels.setdefault(key, answer) == answer,
                "inconsistent reuse",
            )
    need(len(tasks) == len(labels) == 15360, "complete unique render")
    return tasks, labels


def twin(key, field):
    index = DIMS.index(field)
    head, bits = key.rsplit(".", 1)
    return head + "." + bits[:index] + str(1 - int(bits[index])) + bits[index + 1 :]


def structure():
    rows = {r["key"]: r for r in records()}
    counts = Counter(r["record"] for r in rows.values())
    need(len(rows) == 1024 and Counter(counts.values()) == {1: 512, 2: 256}, "physical logs")
    need(all(counts[r["record"]] == 1 + r["stable_echo"] for r in rows.values()), "alias stratum")
    edit_ids = set()
    cells = Counter()
    swaps = Counter()
    byword = Counter()
    for rid, r in rows.items():
        for field in DIMS:
            t = rows[twin(rid, field)]
            need(
                t["record"] != r["record"] and all(r[k] == t[k] for k in DIMS if k != field),
                "single axis",
            )
        if r["after"]:
            continue
        other = rows[twin(rid, "after")]
        edit_ids.add(frozenset((physical(r), physical(other))))
        a, b = r["cells"]
        c, d = other["cells"]
        i = r["changed_slot"]
        j = r["stable_slot"]

        need(
            a[i] != c[i] and a[i ^ 1] == c[i ^ 1] and b == d and len({a[i], c[i], b[j]}) == 3,
            "literal edit",
        )
        need(
            ((a[i] in b), (c[i] in b)) in ((True, False), (False, True))
            and (b[j] in a) == (b[j] in c) == r["stable_echo"],
            "echo independently set",
        )
        cell = f"{int(c[i] in b)}{int(b[j] in a)}"
        cells[cell] += 1
        byword[f"{cell}:{a[i]}>{c[i]}"] += 1
        swaps[f"{cell}:{i}{j}"] += 1
    need(
        len(cells) == 4
        and set(cells.values()) == {128}
        and len(byword) == len(swaps) == 16
        and set(byword.values()) == set(swaps.values()) == {32},
        "balanced edit cohorts",
    )
    need(len(edit_ids) == 512, "unique physical edit pairs")
    return dict(
        logical_records=1024,
        physical_records=768,
        reused_records=256,
        edits=512,
        cells=dict(cells),
        directions=dict(byword),
        slots=dict(swaps),
    )


def check_separation():
    def ids(text):
        return set(re.findall(r"\d+", text))

    def seen(rows):
        return (
            set.union(*(ids(r["record"]) for r in rows)),
            {r["record"] for r in rows},
            {r["question"] for r in rows},
            {r["target"] for r in rows},
        )

    live = seen([dict(record=r["record"], question=q, target=g) for r, _, _, _, q, g in inputs()])
    for bank in (x2, x2.x1):
        train = seen(list(map(json.loads, (bank.HERE / "X.jsonl").read_bytes().splitlines())))
        need(not any(a & b for a, b in zip(live, train, strict=True)), "overlap with X training")


def pack(rows):
    return b"".join(canonical(v) + b"\n" for k, v in sorted(rows.items()))


def verify_views(tasks, labels):
    census = Counter()
    qmax = mmax = both = 0
    evidence = defaultdict(lambda: defaultdict(Counter))
    for key, v in tasks.items():
        lab = labels[key]
        route = v["route"]
        q = v["query_ids"]
        m = v["memory_ids"]
        need(
            set(v) == {"key", "route", "query_ids", "memory_ids"}
            and lab["key"] == v["key"] == key == signature(route, q, m)
            and (not m) == (route == "inline")
            and lab["route"] == route,
            "split prompt lanes",
        )
        census[route + ":" + lab["kind"]] += 1
        qmax = max(qmax, len(q))
        mmax = max(mmax, len(m))
        both = max(both, len(q) + len(m))
        if lab["kind"] == "composed":
            evidence[route][tuple(sorted(q + m))][lab["answer"]] += 1

    need(
        census
        == {
            r + ":" + k: n
            for r in ROUTES
            for k, n in (("link", 1536), ("direct", 3072), ("composed", 3072))
        },
        "route census",
    )
    return dict(
        views=dict(census),
        unique_prompts=len(tasks),
        max_query=qmax,
        max_memory=mmax,
        max_combined=both,
        composed_full_token_bag_ceiling={
            r: sum(max(v.values()) for v in counts.values()) for r, counts in evidence.items()
        },
    )


def input_twins(tasks, labels):
    """Check actual token edits, not just source-level row names."""
    rows = {r["key"]: r for r in records()}
    ids = {k: physical(r) for k, r in rows.items()}
    lookup = {
        (x["route"], x["record"], x["kind"], x["entity"], x["slot"]): tasks[k]
        for k, x in labels.items()
    }
    counts = defaultdict(Counter)
    expected = {"line": {2, 4, 6}, "after": {1}, "stable_echo": {1}, "repeat_new": {1}}
    for k, r in rows.items():
        for kind, j, s, _, _ in questions(r):
            for route in ROUTES:
                a = lookup[route, ids[k], kind, j, s]
                for field in DIMS:
                    if r[field]:
                        continue
                    b = lookup[route, ids[twin(k, field)], kind, j, s]
                    if route == "workspace":
                        need(a["query_ids"] == b["query_ids"], "unchanged query for record edit")
                    lane = "query_ids" if route == "inline" else "memory_ids"
                    n = sum(x != y for x, y in zip(a[lane], b[lane], strict=True))
                    need(n in expected.get(field, {2}), "native token edit size")
                    counts[f"{route}:{field}"][str(n)] += 1
                if s == 0:
                    c = lookup[route, ids[k], kind, j, 1]
                    need(
                        a["memory_ids"] == c["memory_ids"]
                        and sum(x != y for x, y in zip(a["query_ids"], c["query_ids"], strict=True))
                        == 1,
                        "single ordinal",
                    )
    need(
        len(counts) == 16 and all(sum(c.values()) == 5120 for c in counts.values()),
        "logical comparisons",
    )
    return dict(counts)


def pilot(r):
    """Four complete 2x2 edit controls, one frame per ID set. Not an axis test."""
    i, j = r["group"] % 2, r["group"] // 2
    return (r["links"], r["tags"], r["line"], r["changed_slot"], r["stable_slot"]) == (
        i,
        j,
        i ^ j,
        i,
        j,
    )


def subset(tasks, labels):
    records_used = {physical(r) for r in records() if pilot(r)}
    selected = {k: v for k, v in labels.items() if v["record"] in records_used}
    need(len(records_used) == 32 and len(selected) == 640, "pilot budget")
    return pack({k: tasks[k] for k in selected}), pack(selected)


def build(path, *, pilot_only=False):
    shape = structure()
    check_separation()
    tasks, labels = material(path)
    view = verify_views(tasks, labels)
    view["logical_input_twins"] = input_twins(tasks, labels)
    small, small_keys = subset(tasks, labels)
    p, keys = pack(tasks), pack(labels)
    return (
        small if pilot_only else p,
        small_keys if pilot_only else keys,
        dict(
            schema="v27-station-02-development-only",
            **shape,
            **view,
            generator=sha(Path(__file__).read_bytes()),
            tokenizer=sha(path.read_bytes()),
            prompts=sha(p),
            answer_key=sha(keys),
            pilot=dict(
                prompts=sha(small),
                answer_key=sha(small_keys),
                records=32,
                edits=16,
                unique_prompts=640,
            ),
            generation_cap=CAP,
            model_calls=0,
            training_updates=0,
            calibration="NOT_RUN",
            status="INPUTS_ONLY",
        ),
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--export", type=Path)
    ap.add_argument(
        "--pilot",
        action="store_true",
        help="Export only the prelisted 32-record development subset",
    )
    ap.add_argument("--freeze-inputs", action="store_true")
    args = ap.parse_args()
    p, keys, info = build(args.tokenizer, pilot_only=args.pilot)
    data = (json.dumps(info, indent=2, sort_keys=True) + "\n").encode()
    manifest = HERE / "STATION_02.json"
    if args.freeze_inputs:
        with manifest.open("xb") as f:
            f.write(data)
    need(manifest.read_bytes() == data, "frozen station design")
    if args.export:
        args.export.mkdir(exist_ok=False)
        for sub, raw in (("prompts", p), ("offline_only", keys)):
            folder = args.export / sub
            folder.mkdir()
            with (folder / "rows.jsonl").open("xb") as f:
                f.write(raw)
    print(json.dumps(info, sort_keys=True))
