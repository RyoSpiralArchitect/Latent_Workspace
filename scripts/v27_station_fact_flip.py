"""Offline Station-02 fact-line reversal slice. No inference, retry or authorization."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_v27_station as score  # noqa: E402
import v27_station_orders as orders  # noqa: E402
import v27_station_rectangle as st  # noqa: E402
from analyze_v27_station_pilot import METRICS, ROUTES, TERMINAL, printed_order  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

PIN = "f92c900eb589d75010925ded783143ed87d378246f6b53277e4df598fec69b9b"


def load_panel(tokenizer):
    """The old pilot plus exactly one fact-only twin, already in the four-order grid."""
    inputs, solutions, meta = orders.build(tokenizer)
    need(meta == json.loads(orders.MANIFEST.read_bytes()), "frozen four-order design")
    tasks = score.index(map(json.loads, inputs.splitlines()))
    labels = score.index(map(json.loads, solutions.splitlines()))
    _, pilot = score.records(True)
    reverse = {}
    for group in orders.layouts().values():
        for layout in group.values():
            before = pilot[layout["pilot"]]["record"].splitlines()
            if layout["record"].splitlines() == before[:2] + before[2:][::-1]:
                reverse[layout["pilot"]] = layout
    need(len(reverse) == len(pilot) == 32, "one reversed record per pilot log")
    key = {(r["route"], *score.at(r)): k for k, r in labels.items()}
    units = []
    for rec, r in pilot.items():
        twin = reverse[rec]
        for kind, j, s, question, word in st.questions(r):
            who = j ^ r["links"] if kind == "direct" else j
            tr, fact, train, letter, words = printed_order(r, who)
            need(
                printed_order(twin, who) == (tr, 1 - fact, train, letter, words)
                and st.solve(twin["record"], question) == word,
                "fact line only",
            )
            unit = dict(
                kind=kind,
                pilot=r["key"],
                entity=j,
                slot=s,
                id_set=r["group"],
                outer_before=None if kind == "link" else fact == s,
            )
            for route in ROUTES:
                a, b = [key[route, rid, kind, j, s] for rid in (rec, st.physical(twin))]
                p, q = tasks[a], tasks[b]
                need(
                    a != b
                    and labels[a]["answer"] == labels[b]["answer"] == word
                    and (
                        p["query_ids"] == q["query_ids"]
                        if route == "workspace"
                        else p["memory_ids"] == q["memory_ids"] == []
                    ),
                    "fresh, fixed question and answer",
                )
                unit[route] = [a, b]
            units.append(unit)
    prior = {u[rt][0]: tasks[u[rt][0]] for u in units for rt in ROUTES}
    delta = {u[rt][1]: tasks[u[rt][1]] for u in units for rt in ROUTES}
    need(
        len(units) == 320 and len(prior) == len(delta) == 640 and not prior.keys() & delta.keys(),
        "budget",
    )
    pins = json.loads((st.HERE / "STATION_02.json").read_bytes())["pilot"]
    need(
        sha(st.pack(prior)) == pins["prompts"]
        and sha(st.pack({k: labels[k] for k in prior})) == pins["answer_key"],
        "pilot identities",
    )
    return units, {k: labels[k] for k in prior | delta}, delta


def contrast(units, obs, metric):
    """Fixed physical question. Always subtract outer from inner, not pilot from fresh."""
    counts = {rt: Counter() for rt in ROUTES}
    joint = Counter()
    for u in units:
        values = []
        for rt in ROUTES:
            keys = u[rt] if u["outer_before"] is not False else u[rt][::-1]
            if not all(k in obs for k in keys):
                counts[rt]["missing"] += 1
                continue
            a, b = (int(obs[k][metric]) for k in keys)
            counts[rt][f"{a}{b}"] += 1
            values.append(b - a)
        if len(values) == 2:
            joint[values[1] - values[0]] += 1
    complete = sum(joint.values())
    return dict(
        planned=len(units),
        by_route={k: dict(v) for k, v in counts.items()},
        paired=complete,
        missing_any=len(units) - complete,
        difference_histogram={str(k): v for k, v in joint.items()},
        mean_delta=sum(k * v for k, v in joint.items()) / complete if complete else None,
    )


def table(units, labels, replies, tok):
    data = score.index(replies)
    need(data.keys() <= labels.keys(), "unknown key")
    obs = {k: score.parse(r, labels[k], tok) for k, r in data.items()}
    groups = defaultdict(list)
    for u in units:
        base = u["kind"]
        groups[base].append(u)
        groups[f"{base}/id{u['id_set']}"].append(u)
        if base != "link":
            groups[f"{base}/slot{u['slot']}"].append(u)
            groups[base + ("/outer_first" if u["outer_before"] else "/inner_first")].append(u)
    return {k: {m: contrast(group, obs, m) for m in METRICS} for k, group in groups.items()}


def prepare(tokenizer, replies):
    units, labels, delta = load_panel(tokenizer)
    raw = replies.read_bytes()
    need(sha(raw) == PIN, "use only the verified base pilot")
    previous = list(map(json.loads, raw.splitlines()))
    need(
        score.index(previous).keys() == (labels.keys() - delta.keys()), "only pilot already present"
    )
    missing = table(units, labels, previous, st.tokenizer(tokenizer))
    need(
        all(
            v["paired"] == 0 and v["mean_delta"] is None
            for g in missing.values()
            for v in g.values()
        ),
        "no reversal yet",
    )
    return (
        units,
        delta,
        dict(
            status="PROPOSED_FACT_ONLY_NOT_ACQUIRED",
            source_terminal=TERMINAL,
            pilot_replies=PIN,
            order_manifest=sha(orders.MANIFEST.read_bytes()),
            fresh_prompts=sha(st.pack(delta)),
            pending=len(delta),
            pilot=len(previous),
            remaining_after_if_run=2560 - len(delta) - len(previous),
            matched_per_route=dict(Counter(u["kind"] for u in units)),
            matches=sha(b"".join(map(encoded, units))),
            observed_fact_pairs=0,
            model_calls=0,
            training_updates=0,
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tokenizer", "replies", "out"):
        p.add_argument("--" + k, required=True, type=Path)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    units, delta, manifest = prepare(a.tokenizer, a.replies)
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
    for name, blob in {
        "prompts/rows.jsonl": st.pack(delta),
        "offline_only/matches.jsonl": b"".join(map(encoded, units)),
        "PLAN.json": (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(),
    }.items():
        path = a.out / name
        if a.verify_only:
            need(path.read_bytes() == blob, "fact proposal drift")
        else:
            if path.parent != a.out:
                path.parent.mkdir(mode=0o700, exist_ok=False)
            with path.open("xb") as f:
                f.write(blob)
    print(json.dumps(manifest, sort_keys=True))
