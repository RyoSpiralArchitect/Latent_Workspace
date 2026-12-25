"""Fixed address factorial linking the last-position state to the block-20 write."""

import v27_write_panel as old
from run_v27_binding_calibration import encoded, need, sha

prior = old.prior
panel = old.panel
PLAN = prior.ROOT / "provenance/engineering/v27_x2_path01_20261219/PLAN.md"
PREVIOUS = "3e1af4a9e705b91747e60965268403b5bd75aaea138a22bdb6e62be4ae40b2bc"
# bit 0 flips the owner, bit 1 reverses the two bystander slots
CORNERS = ("return", "owner", "slot", "other")
RESIDUALS = (15, 16, 17, 19, 20)
BLOCKS = (16, 17, 20)
EARLY = (16, 17, 19)
READ = 20
SITES = (
    *(("R", d) for d in (15, *EARLY)),
    *((s, d) for d in (16, 17) for s in old.WRITES),
    ("A", READ),
    *((s, d) for d in EARLY for s in ("K", "I")),
    ("V", 19),
)
COUNT = 72448
STATUS = "V27_X2_PATH_01_COMPLETE"


def layouts():
    for group in old.layouts():
        first, opposite = group[:6], group[6:]

        def other_owner(ids):
            return [f"ov{(int(name[2]) + 2) % 4}" + name[3:] for name in ids]

        yield first + other_owner(first) + other_owner(opposite) + opposite


def groups(raw):
    for ids in layouts():
        for route in prior.ROUTES:
            yield route, [raw[route][i] for i in ids]


def pairs():
    for i in range(24):
        yield "self", i, i
    for start in range(0, 24, 6):
        for key, (a, b) in prior.EDGES.items():
            yield key, start + a, start + b
            yield key, start + b, start + a
    for edge, mask in (("owner", 1), ("slot", 2)):
        for i in range(24):
            yield edge, i, 6 * ((i // 6) ^ mask) + i % 6


def operations():
    for i in range(24):
        yield "clean", "clean", 0, i, i
    for site, d in SITES:
        for kind, a, b in pairs():
            yield kind, site, d, a, b


def condition(group, op):
    route, rs = group
    edge, site, depth, r, s = op
    return dict(
        route=route,
        cohort=CORNERS[r // 6],
        kind=edge,
        site=site,
        depth=depth,
        recipient=rs[r]["id"],
        donor=rs[s]["id"],
    )


def check(raw):
    old.check(raw)
    seen = set()
    for route, rs in groups(raw):
        for row in rs:
            need(
                (route, row["id"]) not in seen
                and row["query_ids"][-1] == 4
                and bool(row["memory_ids"]) == (route == "workspace"),
                "path endpoint",
            )
            seen.add((route, row["id"]))
        for kind, i, j in pairs():
            a, b = rs[i], rs[j]
            need(
                all(
                    a[k] == b[k]
                    for k in ("line", "anchor", "neutral", "neighbor", "gold", "target_ids")
                ),
                "color roles",
            )
            need(
                (a["owner"] != b["owner"]) == (kind == "owner")
                and (a["other_slot"] != b["other_slot"]) == (kind == "slot")
                and (a["card"] != b["card"]) == (kind == "name")
                and (a["overlap"] != b["overlap"]) == (kind in prior.EDGES and kind != "name"),
                "one factor",
            )
            if kind == "owner":
                need(
                    all(
                        a[k].replace(a["owner"], b["owner"]) == b[k] for k in ("question", "record")
                    ),
                    "owner only",
                )
            if kind == "slot":
                line = 2 - a["line"]
                q = a["record"].splitlines()
                head, words = q[line][:-1].split(": ")
                q[line] = head + ": " + ", ".join(words.split(", ")[::-1]) + "."
                need("\n".join(q) == b["record"] and a["question"] == b["question"], "slot only")
    need(
        len(seen) == 768
        and len(set(pairs())) == 112
        and len(set(SITES)) == 20
        and len(list(operations())) * 32 == COUNT,
        "path census",
    )


def parent(folder, tok):
    raw = prior.parent(folder, tok)
    check(raw)
    return raw


def lineage():
    return old.lineage() | dict(
        plan=sha(PLAN.read_bytes()),
        previous=PREVIOUS,
        layouts=sha(encoded(list(layouts()))),
        operations=sha(encoded(list(operations()))),
        planned=COUNT,
        corners=list(CORNERS),
        sites=[list(s) for s in SITES],
    )
