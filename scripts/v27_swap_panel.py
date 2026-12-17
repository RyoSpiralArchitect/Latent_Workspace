"""Outcome-independent crossed design and pinned parent replay; no torch import."""

import json
from pathlib import Path

import read_v27_card_overlap as prior
import v27_card_overlap as panel
from run_v27_binding_calibration import need, sha

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "provenance/engineering/v27_matched_swap01_20261217/PLAN.md"
BASE = "70dcbeb0e0d6d90356c645cfeabc4137541cb905"
PINS = (
    "9da872e048acafccdaf5ecd2ccfffc3e3fbf87ef749d21d946d2fe3e281bb34a",
    "96cb7b38cbb26331f91274c6d2fbb8d4b442fcbd8092a61c937a2ab39bf05fe8",
)
DEPTHS = (18, 19, 20, 22, 23, 24, 25, 26, 31)
ROUTES = ("inline", "workspace")
# Group: permit (none, gold, neighbor) then current pass (none, gold, neighbor).
EDGES = {
    "name": (3, 0),
    "permit.gold": (0, 1),
    "pass.gold": (3, 4),
    "permit.neighbor": (0, 2),
    "pass.neighbor": (3, 5),
}
COUNT = 4800
STATUS = "V27_MATCHED_PULSE_01_COMPLETE"


def layouts():
    for i in range(4):
        for slot in (0, 1):
            n, g = (i + slot) % 4, (i + 1 + 2 * slot) % 4
            for line in (0, 1):
                yield [
                    f"ov{i}.{n}{g}.n{name}l{line}a{slot}.{level}"
                    for name in (0, 1)
                    for level in panel.LEVELS
                ]


def operations():
    for r in range(6):
        yield "clean", 0, r, r
    for d in DEPTHS:
        for r in range(6):
            yield "self", d, r, r
        for name, (a, b) in EDGES.items():
            yield name, d, a, b
            yield name, d, b, a


def groups(raw):
    for ids in layouts():
        for route in ROUTES:
            yield route, [raw[route][i] for i in ids]


def parent(folder, tok):
    """Check both complete terminal manifests before projecting the fixed subset."""
    roots = [folder / m / "furnace" for m in ROUTES]
    prior.audit(roots[0], tok, BASE, PINS[0])
    prior.audit(roots[1], tok, BASE, PINS[1], parent=dict(former=roots[0].parent, terminal=PINS[0]))
    meta = panel.verified(tok)
    raw = {}
    for route, root, pin in zip(ROUTES, roots, PINS, strict=True):
        terminal = (root / "FINISHED.json").read_bytes()
        body = (root / "ROWS.jsonl").read_bytes()
        need(
            sha(terminal) == pin
            and sha(body) == json.loads(terminal)["files"]["ROWS.jsonl"]["sha256"],
            "parent raw",
        )
        rows = {}
        for obs, info in zip(map(json.loads, body.splitlines()), meta, strict=True):
            need(obs["id"] == info["id"], "parent order")
            rows[obs["id"]] = info | obs
        raw[route] = rows
    for route, rs in groups(raw):
        need(
            len(
                {
                    (
                        r["line"],
                        r["owner"],
                        r["other_slot"],
                        r["gold"],
                        r["neighbor"],
                        r["anchor"],
                        r["neutral"],
                    )
                    for r in rs
                }
            )
            == 1,
            "layout match",
        )
        need(
            [(r["card"], r["overlap"]) for r in rs]
            == [(k, level) for k in panel.base.CARDS for level in panel.LEVELS],
            "card order",
        )
        need(
            all(
                r["query_ids"][-1] == 4 and bool(r["memory_ids"]) == (route == "workspace")
                for r in rs
            ),
            "aligned final token",
        )
    return raw


def condition(group, op):
    route, rs = group
    name, d, r, s = op
    return dict(route=route, kind=name, depth=d, recipient=rs[r]["id"], donor=rs[s]["id"])


def lineage():
    return dict(
        plan=sha(PLAN.read_bytes()),
        parent=BASE,
        terminals=list(PINS),
        input_seal=sha(panel.PLAN.read_bytes()),
        depths=list(DEPTHS),
        planned=COUNT,
    )
