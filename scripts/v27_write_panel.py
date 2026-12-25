"""Frozen last-position write study: two crossed panels, no labels used to select rows."""

import v27_swap_panel as prior
from run_v27_binding_calibration import encoded, need, sha

panel = prior.panel
PLAN = prior.ROOT / "provenance/engineering/v27_writes01_20261218/PLAN.md"
RESIDUALS = (5, 8, 12, 14, 16, 17, 18, 19, 20, 21, 22, 26, 30, 31, 32)
BLOCKS = (18, 19, 20, 21, 22, 31, 32)
WRITES = ("A", "AC", "M", "AM")
SITES = tuple(("R", d) for d in RESIDUALS) + tuple((k, d) for d in BLOCKS for k in WRITES)
COUNT = 60928
STATUS = "V27_WRITES_01_COMPLETE"
COHORTS = ("return", "other")


def layouts():
    # Half 2 keeps all four color roles. Only owner and other-card slot change.
    for i in range(4):
        for slot in (0, 1):
            n, g = (i + slot) % 4, (i + 1 + 2 * slot) % 4
            for line in (0, 1):
                yield [
                    f"ov{owner}.{n}{g}.n{name}l{line}a{at}.{level}"
                    for owner, at in ((i, slot), ((i + 2) % 4, 1 - slot))
                    for name in (0, 1)
                    for level in panel.LEVELS
                ]


def groups(raw):
    for ids in layouts():
        for route in prior.ROUTES:
            yield route, [raw[route][i] for i in ids]


def operations():
    for j in range(12):
        yield "clean", "clean", 0, j, j
    for site, depth in SITES:
        for j in range(12):
            yield "self", site, depth, j, j
        for off in (0, 6):
            for key, (a, b) in prior.EDGES.items():
                yield key, site, depth, a + off, b + off
                yield key, site, depth, b + off, a + off
        for j in range(12):
            yield "layout", site, depth, j, (j + 6) % 12


def condition(group, op):
    route, rs = group
    kind, site, depth, r, s = op
    return dict(
        route=route,
        cohort=COHORTS[r // 6],
        kind=kind,
        site=site,
        depth=depth,
        recipient=rs[r]["id"],
        donor=rs[s]["id"],
    )


def check(raw):
    seen = set()
    for route, rs in groups(raw):
        for a, b in zip(rs[:6], rs[6:], strict=True):
            need(
                all(
                    a[k] == b[k]
                    for k in ("gold", "neighbor", "neutral", "anchor", "line", "card", "overlap")
                )
                and a["owner"] != b["owner"]
                and a["other_slot"] != b["other_slot"],
                "cross-layout match",
            )
        for r in rs:
            key = (route, r["id"])
            need(
                key not in seen
                and r["query_ids"][-1] == 4
                and bool(r["memory_ids"]) == (route == "workspace"),
                "unique aligned endpoints",
            )
            seen.add(key)
    need(len(seen) == 384 and len(list(operations())) * 32 == COUNT, "fixed census")


def parent(folder, tok):
    raw = prior.parent(folder, tok)
    check(raw)
    return raw


def lineage():
    return dict(
        plan=sha(PLAN.read_bytes()),
        parent=prior.BASE,
        terminals=list(prior.PINS),
        input_seal=sha(panel.PLAN.read_bytes()),
        layouts=sha(encoded(list(layouts()))),
        operations=sha(encoded(list(operations()))),
        planned=COUNT,
        cohort_size=8,
    )
