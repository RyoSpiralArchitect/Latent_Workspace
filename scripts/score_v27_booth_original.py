"""Join the original replies by their opaque keys, after complete receipt validation."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_booth_original as read  # noqa: E402
import v27_booth_endpoints as score  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

RUN = read.run
BINARY = ("first", "bare", "exact", "canonical")


def project(tok, idx, labels, row):
    k, q, route = idx
    z = read.pilot.vector(row["first"])
    out = score.score(
        tok, labels, idx, key=row["key"], token_ids=row["token_ids"], first_logits=z, supplied=()
    )
    need(out["text"] == row["text"] and row["route"] == route, "literal match")
    kind, _, pos = q
    ids = sorted(
        i
        for j in (0, 1)
        for s in ((None,) if pos is None else (0, 1))
        for i in labels[k, (kind, j, s), route]["answer_ids"]
    )
    need(len(set(ids)) == len(ids), "unique candidate IDs")
    outside = z.copy()
    outside[ids] = -np.inf
    best = int(outside.argmax())
    return dict(
        **out,
        factors=k,
        question_id=q,
        route=route,
        token_ids=row["token_ids"],
        target=labels[idx]["answer"],
        winner_set=np.flatnonzero(z == z.max()).tolist(),
        logits=[[i, float(z[i])] for i in ids],
        best_outside=[best, float(z[best])],
        first_sha256=row["first"]["sha256"],
        step2_eos_deficit=(
            row["path"][1]["peak"] - row["path"][1]["eos"] if len(row["path"]) >= 2 else None
        ),
    )


def decisions(labels, scored):
    """Fixed 24-original-response eligibility, independent of any composed/trained reply."""
    by_route = {r: [] for r in RUN.ROUTES}
    for idx, x in scored.items():
        need(idx[2] == x["route"] and x["key"] == labels[idx]["key"], "key join")
        by_route[idx[2]].append(x)
    strata = score.control_stratum(labels, by_route)
    frozen = [dict(before=k, controls_24=v) for k, v in sorted(strata.items())]
    result, edits = {}, []
    for route, rows in by_route.items():
        result[route] = view = {}
        for kind, n in (("link", 1024), ("direct", 2048), ("composed", 2048)):
            sub = [x for x in rows if x["question_id"][0] == kind]
            need(len(sub) == n, "all questions per route")
            view[kind] = family = dict(
                n=n,
                hits={ep: sum(x[ep] for x in sub) for ep in BINARY},
                ties=sum(x["ties"] > 1 for x in sub),
                origins=dict(Counter(x["origin"] for x in sub)),
                stops=dict(Counter(x["stop"] for x in sub)),
                first_non_eos=sum(x["token_ids"][0] != 2 for x in sub),
                immediate_eos=sum(x["immediate_eos"] for x in sub),
            )
            if kind == "link":
                continue
            family["edits"] = {}
            for ep in BINARY:
                table = score.edit_table(labels, rows, route=route, kind=kind, endpoint=ep)
                pairs = score.assignment_pairs(table)
                family["edits"][ep] = {
                    **{
                        field: dict(Counter(y[field] for y in table.values()))
                        for field in ("joint", "protected", "target")
                    },
                    "both_assignments": dict(Counter(pairs.values())),
                }
                for key, item in sorted(table.items()):
                    edits.append(
                        dict(
                            before=key,
                            controls_24=strata[key],
                            **item,
                            opposite=table[panel.flip(key, "link")]["joint"],
                        )
                    )
    return result, frozen, edits


def build(a):
    report = read.verify(a)
    tok = panel.tokenizer(a.tokenizer)
    tasks, labels = panel.material(a.tokenizer)
    lock = json.loads(RUN.LOCK.read_bytes())["development"]
    need(encoded(panel.audit(tasks, labels)) == encoded(lock["views"]), "label and task seals")
    index = {x["key"]: k for k, x in tasks.items()}
    scored = {}
    with (a.receipts / "PULSES.jsonl").open("rb") as stream:
        for line in stream:
            row = json.loads(line)
            idx = index[row["key"]]
            need(idx not in scored, "duplicate observation")
            scored[idx] = project(tok, idx, labels, row)
    need(scored.keys() == labels.keys(), "full unforced denominator")
    need(
        sha((a.receipts / "PULSES.jsonl").read_bytes())
        == json.loads((a.receipts / "FINISHED.json").read_bytes())["files"]["PULSES.jsonl"][
            "sha256"
        ]
        and sha((a.receipts / "FINISHED.json").read_bytes()) == a.terminal,
        "sealed observations",
    )
    views, strata, edits = decisions(labels, scored)
    return {
        "DECISIONS.jsonl": b"".join(encoded(x) for x in scored.values()),
        "STRATUM.jsonl": b"".join(map(encoded, strata)),
        "EDIT_CELLS.jsonl": b"".join(map(encoded, edits)),
        "SCORES.json": encoded(
            dict(
                views=views,
                readback=report,
                design=RUN.PIN,
                strata=dict(Counter(x["controls_24"] for x in strata)),
            )
        ),
    }


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("receipts", "prompts", "admit", "tokenizer", "out", "scores"):
        ap.add_argument("--" + name, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    files = build(args)
    if not args.verify_only:
        args.scores.mkdir(mode=0o700, exist_ok=False)
        for name, data in files.items():
            with (args.scores / name).open("xb") as f:
                f.write(data)
    need(all((args.scores / k).read_bytes() == v for k, v in files.items()), "score drift")
    print(json.dumps({k: sha(v) for k, v in files.items()}))
