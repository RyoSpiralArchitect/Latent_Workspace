"""Unrun identification control: cross train-number and destination order, direct only.

No model, no export, no change to X2. Fingerprint exact counterfactual prompts
and their reference keys. No claim that separating indices resolves local echo.
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_train_flip as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

st = panel.st
PLAN = panel.NEW / "PREFIX_SPLIT.json"


def swap(record, number, letter):
    t0, t1, *facts = record.splitlines()
    n = [line.split()[1] for line in (t0, t1)]
    p = [line[-2] for line in (t0, t1)]
    need(len(facts) == len(set(n)) == len(set(p)) == 2, "two services and platforms")
    return "\n".join(
        [f"Train {n[i ^ number]} stops at platform {p[i ^ letter]}." for i in (0, 1)] + facts
    )


def propose(path):
    tok = st.tokenizer(path)
    logs = panel.prior.layouts()[0]
    old, _, manifest = panel.orders.build(path)
    need(json.loads(panel.orders.MANIFEST.read_bytes()) == manifest, "original presentations")
    existing = panel.score.index(map(json.loads, old.splitlines()))
    units, _, _ = panel.load_panel(path)
    packed = {}
    squares = []
    cells = Counter()

    def enc(text):
        return tok.encode(text, add_special_tokens=False).ids

    for u in units:
        if u["kind"] != "direct":
            continue
        r = logs[u["pilot"]]
        q, target = next(
            (q, a)
            for kind, j, s, q, a in st.questions(r)
            if kind == "direct" and (j, s) == (u["entity"], u["slot"])
        )
        lines = r["record"].splitlines()
        for f in (0, 1):
            original = "\n".join(lines[:2] + lines[2:][:: 1 - 2 * f])
            site = str(int(bool(f) == u["upper_before"])) + str(u["slot"])
            for rt in st.ROUTES:
                old_keys = u[rt][f], u[rt][2 + f]
                a = existing[old_keys[0]]
                square = {}
                for number, letter in ((0, 0), (0, 1), (1, 0), (1, 1)):
                    record = swap(original, number, letter)
                    need(
                        st.solve(record, q) == target and swap(record, number, letter) == original,
                        "invariant direct target",
                    )
                    ins = st.INST + "the requested word alone."
                    raw = st.render(ins, q, record if rt == "inline" else None)
                    query = enc(raw)
                    memory = [] if rt == "inline" else enc("Record: " + record)
                    key = st.signature(rt, query, memory)
                    task = dict(key=key, route=rt, query_ids=query, memory_ids=memory)
                    need(
                        sorted(query) == sorted(a["query_ids"])
                        and sorted(memory) == sorted(a["memory_ids"])
                        and (rt == "inline" or query == a["query_ids"])
                        and len(memory) <= 128
                        and len(memory) + len(query) + st.CAP <= 256
                        and all(
                            enc(raw + " " + t + "</s>") == query + enc(" " + t) + [2]
                            for t in (target, target.title())
                        ),
                        "exact token inventory, route and target",
                    )
                    if number == letter:
                        need(
                            key == old_keys[number] and task == existing[key],
                            "old diagonal exact match",
                        )
                    else:
                        need(key not in existing and key not in packed, "new prompt exactly once")
                        packed[key] = task
                        cells[rt + "/" + site] += 1
                    square[str(number) + str(letter)] = key
                need(len(set(square.values())) == 4, "four unique literal presentations")
                squares.append(
                    dict(
                        keys=square,
                        route=rt,
                        site=site,
                        log=u["pilot"],
                        entity=u["entity"],
                        slot=u["slot"],
                        fact_flip=f,
                        train_first_before=u["train_first_before"],
                        target=target,
                    )
                )
    need(
        len(squares) == 512
        and len(packed) == 1024
        and len(cells) == 8
        and set(cells.values()) == {128}
        and len({k for x in squares for k in x["keys"].values()}) == 2048,
        "balanced fixed-fact budget",
    )
    return dict(
        status="DESIGN_ONLY_NOT_ACQUIRED",
        model_calls=0,
        updates=0,
        planned_new=len(packed),
        new_observed=0,
        already_observed=2 * len(squares),
        unique=4 * len(squares),
        squares=len(squares),
        by_route_site=cells,
        new_prompts=sha(st.pack(packed)),
        paired_indices=sha(b"".join(map(encoded, squares))),
        parent=sha(panel.orders.MANIFEST.read_bytes()),
        generator=sha(Path(__file__).read_bytes()),
        order="pilot train order at each fixed fact order; bits: number flip, destination flip",
        fixed="all 128 direct questions x 2 fact orders x 2 routes",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    data = panel.prior.pilot.pretty(propose(a.tokenizer))
    if a.verify_only:
        need(PLAN.read_bytes() == data, "counterfactual design drift")
    print(data.decode(), end="")
