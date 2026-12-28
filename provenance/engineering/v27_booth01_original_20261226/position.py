"""Post-readout cross-checks on the closed cohort. No calls or alternative grades."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import verify_v27_booth_original as v  # noqa: E402

a = v.contrast


def word_origin(tok, x):
    """Resolve only native outside winners, never search elsewhere in the answer."""
    if x["origin"] != "outside":
        return x["origin"]
    group, assignment = x["factors"][:2]
    i = x["question_id"][1]
    names, letters, _ = a.panel.GROUPS[group]
    head = tok.decode(x["token_ids"][:1], skip_special_tokens=False)
    return {
        names[i]: "asked_name",
        names[1 - i]: "other_name",
        letters[i ^ assignment]: "assigned_letter",
        letters[1 - (i ^ assignment)]: "other_letter",
    }.get(head, "unclassified")


def summarize(pairs):
    """Use identical questions on both routes; partition every observed decision."""
    result = {m: a.flow((x[m], y[m]) for x, y in pairs) for m in ("first", "bare", "exact")}
    result["origins"] = dict(Counter(f"{x['origin']}/{y['origin']}" for x, y in pairs))
    return result


def describe(tok, data):
    """An endpoint can have a readable direct word but still lose the composed question."""
    groups = {}
    total = {}
    for r in a.ROUTES:
        total[r] = {}
        for kind in a.panel.KINDS:
            xs = [x for (_, q, t), x in data.items() if t == r and q[0] == kind]
            others = Counter(
                tok.decode([x["token_ids"][0]], skip_special_tokens=False)
                for x in xs
                if x["origin"] == "outside"
            )
            total[r][kind] = dict(
                n=len(xs),
                generated_ids=sum(len(x["token_ids"]) for x in xs),
                outside_first=dict(others),
                stops=dict(Counter(x["stop"] for x in xs)),
                immediate=sum(x["immediate_eos"] for x in xs),
                non_end_first=sum(x["token_ids"][0] != 2 for x in xs),
            )

    links = [
        (
            a.factor_cells(k, q)["name_row"],
            a.panel.GROUPS[k[0]][0][q[1]],
            tuple(data[k, q, t] for t in a.ROUTES),
        )
        for k, q, r in data
        if r == a.INLINE and q[0] == "link"
    ]
    v.need(len(links) == 1024, "link cohort")
    groups["link_by_row_name"] = a.grouped(
        links, lambda z: f"{z[0]}/{z[1]}", lambda rows: summarize([r[2] for r in rows])
    )
    questions = []
    for k, q, r in data:
        if r != a.INLINE or q[0] != "composed":
            continue
        f = a.factor_cells(k, q)
        xy = tuple(data[k, q, route] for route in a.ROUTES)
        control = {route: [data[u] for u in a.components(k, q, route)] for route in a.ROUTES}
        shared = all(c["bare"] for route in a.ROUTES for c in control[route])
        questions.append((f, xy, shared, control))
    v.need(len(questions) == 2048, "composed cohort")

    def section(rows):
        d = summarize([row[1] for row in rows])
        d["resolved_origins"] = dict(
            Counter(f"{word_origin(tok, x)}/{word_origin(tok, y)}" for _, (x, y), _, _ in rows)
        )
        d["given_both_controls_both_routes"] = summarize([row[1] for row in rows if row[2]])
        for j, r in enumerate(a.ROUTES):
            d[r] = dict(
                Counter(
                    "/".join((link["origin"], direct["origin"], xy[j]["origin"]))
                    for _, xy, _, control in rows
                    for link, direct in [control[r]]
                )
            )
        return d

    groups["ordinal"] = a.grouped(questions, lambda z: z[0]["ordinal"], section)
    groups["by_vocabulary_and_ordinal"] = a.grouped(
        questions, lambda z: f"{z[0]['group']}{z[0]['ordinal']}", section
    )
    groups["layout"] = a.grouped(
        questions,
        lambda z: "".join(str(z[0][i]) for i in ("name_row", "fact_row", "ordinal")),
        section,
    )
    return dict(scope="post hoc, descriptive only; same cohort, no calls", native=total, **groups)


def main(path):
    v.verify(path)
    tok = a.panel.tokenizer(path)
    tasks, labels = a.panel.material(path)
    h = json.loads((HERE / "EVIDENCE.json").read_bytes())["products"]["DECISIONS.jsonl"]
    data = a.load_decisions(HERE / "DECISIONS.jsonl", tasks, labels, h)
    return dict(decisions_sha256=h, **describe(tok, data))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    print(json.dumps(main(ap.parse_args().tokenizer), sort_keys=True, indent=2, allow_nan=False))
