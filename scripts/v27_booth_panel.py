"""Booth-01: development inputs and fixed comparison keys only. No model calls."""

import re
import sys
from collections import Counter, defaultdict
from functools import lru_cache
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_rectangle as station  # noqa: E402
from prepare_v27_selectivity_inputs import canonical, need, render, sha, tokenizer  # noqa: E402

# Neither a new training bank nor a protected benchmark. Five distinct words per
# group: before, after, sibling and two reversible bystanders. No echoes here.
GROUPS = (
    (("Alice", "David"), "JK", ("rain", "bird", "gold", "book", "star")),
    (("Lucy", "Henry"), "PV", ("lake", "glass", "salt", "hat", "cloud")),
)
AXES = ("group", "link", "tag", "name_order", "fact_order", "slot", "other_slot", "edit", "title")
KINDS = ("link", "direct", "composed")
ROUTES = ("inline", "workspace")
ORD = ("first", "second")
CAP = 24


def displays():
    for key in product(range(2), repeat=len(AXES)):
        g, link, tag, names, facts, slot, other, edit, title = key
        people, booths, words = GROUPS[g]
        if title:
            words = tuple(w.title() for w in words)
        pair = (words[edit], words[2])[:: 1 - 2 * slot]
        stable = words[3:][:: 1 - 2 * other]
        links = [
            f"Visitor {p} is assigned to booth {booths[i ^ link]}." for i, p in enumerate(people)
        ]
        lines = [f"Booth {booths[i ^ tag]}: {a}, {b}." for i, (a, b) in enumerate((pair, stable))]
        text = "\n".join(links[:: 1 - 2 * names] + lines[:: 1 - 2 * facts])
        yield key, text, (pair, stable)


def questions(key, pairs):
    g, link, tag = key[:3]
    people, booths, _ = GROUPS[g]
    for i, person in enumerate(people):
        yield ("link", i, None), f"Which booth is assigned to {person}?", booths[i ^ link]
        for j, ordinal in enumerate(ORD):
            direct = f"What is the {ordinal} word at booth {booths[i]}?"
            via = f"What is the {ordinal} word at the booth assigned to {person}?"
            yield ("direct", i, j), direct, pairs[i ^ tag][j]
            yield ("composed", i, j), via, pairs[i ^ link ^ tag][j]


def solve(text, question):
    """An independent oracle from the literal text, not the design indices."""
    links = dict(re.findall(r"^Visitor (\w+) is assigned to booth ([A-Z])\.$", text, re.M))
    facts = {k: (a, b) for k, a, b in re.findall(r"^Booth ([A-Z]): (\w+), (\w+)\.$", text, re.M)}
    need(
        len(text.splitlines()) == 4
        and len(links) == len(facts) == 2
        and set(links.values()) == facts.keys()
        and len({v.lower() for pair in facts.values() for v in pair}) == 4,
        "literal bijection and four distinct cells",
    )
    who = question.removesuffix("?").split()[-1]
    if question.startswith("Which booth"):
        return links[who]
    return facts[links.get(who, who)][ORD.index(question.split()[3])]


def flip(key, axis):
    i = AXES.index(axis)
    return key[:i] + (1 - key[i],) + key[i + 1 :]


def material(path):
    tok = tokenizer(path)

    @lru_cache(maxsize=20000)
    def ids(text):
        return tuple(tok.encode(text, add_special_tokens=False).ids)

    tasks, labels = {}, {}
    for key, text, pairs in displays():
        for qid, question, target in questions(key, pairs):
            need(target == solve(text, question), "printed answer mismatch")
            letter = qid[0] == "link"
            suffix = "the booth letter alone." if letter else "the requested word alone."
            instruction = "Use only the booth register. Answer with " + suffix
            alternate = target.lower() if letter or target.istitle() else target.title()
            forms = (target, alternate)
            for route in ROUTES:
                inline = route == "inline"
                prompt = render(instruction, question, text if inline else None)
                query = ids(prompt)
                memory = () if inline else ids("Record: " + text)
                need(
                    query[:2] == (1, 3)
                    and query[-1] == 4
                    and len(memory) <= 128
                    and len(query) + len(memory) + CAP <= 256,
                    "context bounds",
                )
                tokens = []
                for form in forms:
                    answer = ids(" " + form)
                    need(
                        len(answer) == 1
                        and ids(prompt + " " + form + "</s>") == query + answer + (2,),
                        "one-token answer and EOS",
                    )
                    tokens.append(answer[0])
                opaque = station.signature(route, query, memory)
                idx = key, qid, route
                tasks[idx] = dict(key=opaque, route=route, query_ids=query, memory_ids=memory)
                labels[idx] = dict(
                    key=opaque,
                    factors=key,
                    question_id=qid,
                    text_hash=sha(text.encode()),
                    question=question,
                    answer=target,
                    answer_ids=tokens,
                )
    return tasks, labels


# Count changed IDs in the *actual* native inputs, not the English strings.
CHANGES = dict(
    link=2,
    tag=2,
    name_order=4,
    fact_order=6,
    slot=2,
    other_slot=2,
    edit=1,
    title=4,
    names_only=2,
    contents_only=4,
)


def partner(key, axis):
    if axis == "names_only":
        return flip(flip(key, "link"), "name_order")
    if axis == "contents_only":
        return flip(flip(key, "tag"), "fact_order")
    return flip(key, axis)


def distance(x, y):
    return sum(a != b for a, b in zip(x, y, strict=True))


def role(key, qid):
    kind, subject, pos = qid
    if kind == "link":
        return "link"
    _, link, tag, _, _, slot = key[:6]
    booth = subject ^ (link if kind == "composed" else 0)
    if booth != tag:
        return "bystander"
    return "edited" if slot == pos else "sibling"


def changes(axis, kind, location):
    if axis in ("link", "names_only"):
        return kind != "direct"
    if axis in ("tag", "contents_only"):
        return kind != "link"
    if axis == "slot":
        return location in ("edited", "sibling")
    if axis == "other_slot":
        return location == "bystander"
    return axis == "edit" and location == "edited"


def edges(tasks, labels, route):
    for (key, qid, view), t in tasks.items():
        if route != view:
            continue
        name = qid[0]
        place = role(key, qid)
        a = labels[key, qid, route]
        for axis, n in CHANGES.items():
            dest = partner(key, axis)
            if key > dest:
                continue
            b = labels[dest, qid, route]
            u = tasks[dest, qid, route]
            moves = changes(axis, name, place)
            need(
                a["question"] == b["question"]
                and distance(t["query_ids"], u["query_ids"]) == (n if route == "inline" else 0)
                and distance(t["memory_ids"], u["memory_ids"]) == (n if route == "workspace" else 0)
                and (a["answer"].lower() != b["answer"].lower()) == moves
                and (a["answer"] != b["answer"]) == (moves or (axis == "title" and name != "link")),
                "fixed-question edge",
            )
            yield axis, name, place, moves, t["key"], u["key"]
        if qid[2] == 0:
            alt = name, qid[1], 1
            u = tasks[key, alt, route]
            need(
                distance(t["query_ids"], u["query_ids"]) == 1
                and t["memory_ids"] == u["memory_ids"]
                and a["answer"].lower() != labels[key, alt, route]["answer"].lower(),
                "ordinal-only edge",
            )
            yield "ordinal", name, place, True, t["key"], u["key"]


def ceilings(tasks, labels, route):
    """Best deterministic case-insensitive lookup from each restricted view."""
    counts = defaultdict(lambda: defaultdict(Counter))
    for (key, qid, view), t in tasks.items():
        if view != route:
            continue
        q, m = t["query_ids"], t["memory_ids"]
        a = labels[key, qid, route]
        question = tasks[key, qid, "workspace"]["query_ids"]
        for kind, visible in (
            ("question", question),
            ("question_plus_bag", (question, tuple(sorted(q + m)))),
            ("no_ordinal", (a["text_hash"], qid[:2])),
            ("full", (q, m)),
        ):
            counts[kind, qid[0]][visible][a["answer"].lower()] += 1
    return {
        view: {kind: sum(max(c.values()) for c in counts[view, kind].values()) for kind in KINDS}
        for view in ("question", "question_plus_bag", "no_ordinal", "full")
    }


def digest(rows):
    return sha(b"".join(canonical(r) + b"\n" for r in rows))


def audit(tasks, labels):
    """Seal the complete grid and comparison graph before observing a response."""
    expected = {
        (key, qid, route)
        for key, text, pairs in displays()
        for qid, _, _ in questions(key, pairs)
        for route in ROUTES
    }
    need(set(tasks) == expected == set(labels) and len(tasks) == 10240, "complete input grid")
    keys = {t["key"] for t in tasks.values()}
    need(len(keys) == len(tasks), "unique native inputs")
    for (key, qid, route), t in tasks.items():
        y = labels[key, qid, route]
        need(
            set(t) == {"route", "key", "memory_ids", "query_ids"}
            and t["route"] == route
            and y["factors"] == key
            and y["question_id"] == qid
            and t["key"] == y["key"] == station.signature(route, t["query_ids"], t["memory_ids"])
            and bool(t["memory_ids"]) == (route == "workspace"),
            "native alignment",
        )
        if route == "workspace":
            other = labels[key, qid, "inline"]
            need(y | {"key": other["key"]} == other, "same answer across routes")
    rows = {}
    for route in ROUTES:
        order = sorted((k for k in expected if k[2] == route), key=lambda k: tasks[k]["key"])
        comparisons = sorted(edges(tasks, labels, route))
        counts = Counter(x[0] for x in comparisons)
        need(counts == {**dict.fromkeys(CHANGES, 2560), "ordinal": 2048}, "comparison grid")
        ceilings_by_view = ceilings(tasks, labels, route)
        need(
            ceilings_by_view["full"] == dict(link=1024, direct=2048, composed=2048)
            and ceilings_by_view["question"]
            == ceilings_by_view["question_plus_bag"]
            == dict.fromkeys(KINDS, 512)
            and ceilings_by_view["no_ordinal"] == dict.fromkeys(KINDS, 1024),
            "shortcut ceilings",
        )
        rows[route] = dict(
            task_sha256=digest(tasks[k] for k in order),
            labels_sha256=digest(labels[k] for k in order),
            edges_sha256=digest(comparisons),
            lookup=ceilings_by_view,
            edges=counts,
            changed=Counter(axis for axis, _, _, moves, *_ in comparisons if moves),
            max_context_with_cap=max(
                len(tasks[k]["query_ids"]) + len(tasks[k]["memory_ids"]) + CAP for k in order
            ),
        )
    return rows
