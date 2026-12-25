"""Answer-key geometry. One emitted word can have multiple source cells.

T=target, N=same object/other ordinal, O=other object/same ordinal,
D=other object/other ordinal. These are possible *literal* sources, not
attribution of computation. No model, schedule modification or run authority.
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_crossed_bank as x2
import v27_station_rectangle as st
from prepare_v27_selectivity_inputs import need


def describe(t, n, o, d):
    need(t != n and o != d, "words must differ within each object")
    cells = dict(T=t, N=n, O=o, D=d)
    signatures = {k: "".join(i for i, w in cells.items() if w == v) for k, v in cells.items()}
    shape = "+".join(sorted({x for x in signatures.values() if len(x) > 1})) or "distinct"
    return dict(shape=shape, words=cells, sources=signatures)


def binding(r):
    _, p, o, f = x2.x1.parse(r)
    other = f[1 - p][1:]
    need(other[r["slot"]] == o, "other address")
    return describe(r["target"], r["neighbor"], o, other[1 - r["slot"]])


def profiles():
    rect = defaultdict(dict)
    for row in x2.design():
        key = row["group"], row["layout"]
        idx = (row["edited"] != row["subject"], row["side"])
        need(idx not in rect[key], "duplicate")
        rect[key][idx] = binding(row)
    slots = [(False, 0), (False, 1), (True, 0), (True, 1)]
    cards = [[d[s] for s in slots] for d in rect.values()]
    need(len(cards) == 64 and all(len(r) == 4 for r in rect.values()), "64 rectangles")

    def unique(r):
        return r["sources"]["T"] == "T"

    return dict(
        rows=dict(Counter(x["shape"] for q in cards for x in q)),
        rectangles=dict(Counter(" / ".join(x["shape"] for x in q) for q in cards)),
        edited_both_unique=sum(unique(a) and unique(b) for a, b, _, _ in cards),
        stable_both_unique=sum(unique(a) and unique(b) for _, _, a, b in cards),
        opposite_both=sum(x["words"]["D"] == x["words"]["T"] for q in cards for x in q),
    )


def station_cells(gold, key):
    rec, kind, j, s = key
    need(kind == "composed", "composed only")
    return describe(
        *(gold[rec, kind, j ^ di, s ^ ds] for di, ds in ((0, 0), (0, 1), (1, 0), (1, 1)))
    )


def station(answers, obs=None):
    """Per physical body/route. A missed prompt has no source; never count it as an error."""
    groups = defaultdict(Counter)
    for key in answers:
        if key[1] != "composed":
            continue
        info = station_cells(answers, key)
        g = groups[info["shape"]]
        g["n"] += 1
        if obs is None:
            continue
        if key not in obs:
            g["missing"] += 1
            continue
        out = obs[key]
        words = info["words"]
        source = "".join(
            k for k, w in words.items() if out["text"] in (w, w.title()) and not out["cap"]
        )
        need(("T" in source) == bool(out["bare"]), "bare target disagreement")
        g[source or "other_or_format"] += 1
    return {k: dict(v) for k, v in groups.items()}


def inputs():
    logs = {st.physical(r): r for r in st.records()}
    small = {st.physical(r) for r in st.records() if st.pilot(r)}
    answers = {}
    for rec, r in logs.items():
        for kind, j, s, q, a in st.questions(r):
            need(st.solve(r["record"], q) == a, "printed answer")
            answers[rec, kind, j, s] = a
    return dict(
        schema=1,
        model_calls=0,
        x2=profiles(),
        pilot=station({k: v for k, v in answers.items() if k[0] in small}),
        full=station(answers),
    )


if __name__ == "__main__":
    print(json.dumps(inputs(), indent=2, sort_keys=True))
