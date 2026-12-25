"""Station-02 four-order reports. Replay the literal evidence separately from private vectors."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_train as study  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

panel, prior, pilot = study.panel, study.prior, study.pilot
ROUTES, METRICS = study.ROUTES, study.METRICS
HERE = panel.NEW
TRAIN_TERMINAL = "47763320112d0b2dfda863fe6414d5187bbc67bbd9cb12e30a4e9269a4cfdc34"
TRAIN_ANSWERS = "e1b274d9e2d55d89acc8a5ba457da088b7c564236cbfc5cca003b2d4e09ea69e"
TRAIN_REPORT = "0a354c90edfa372e1559a78259399c300a77c73342cd61f0d859b2cace42cca1"


def index(blob):
    return prior.score.index(map(json.loads, blob.splitlines()))


def display(x):
    return json.dumps(x["text"], ensure_ascii=False).replace("|", "&#124;") + (
        " [cap]" if x["cap"] else ""
    )


def site(u, i):
    if u["kind"] == "link":
        return "link"
    return str(int(u["upper_before"] == bool(i % 2))) + str(u["slot"])


def native_free(tokens, labels, units, tok):
    """Every literal can be re-scored offline; no surrogate first logits."""
    need(tokens.keys() == labels.keys() and len(tokens) == 2560, "full answer census")
    replies = [tokens[k] for k in sorted(tokens)]
    obs = prior.ledger(units, labels, replies, tok)
    robust = study.lines(units, obs)

    def binary(data):
        return {k: {m: d[m] for m in METRICS} for k, d in data.items()}

    fact = {}
    for side in ("AB", "CD", "first", "second"):
        slab = study.fact_slice(units, side)
        fact[side] = dict(
            pairs=binary(prior.pair_table(slab, obs)),
            ordinal_patterns=prior.response_patterns(slab, obs),
            route_transitions=prior.transitions(slab, obs),
        )
    return obs, dict(
        answers=len(obs),
        fact=fact,
        robust=robust,
        train={
            tag: {m: prior.flip.contrast(group, obs, m) for m in METRICS}
            for tag, group in study.train_groups(units, obs).items()
        },
        order=panel.orders.evaluate(labels, replies, tok),
    )


def surface(units, obs):
    """What changed on the surface, as opposed to a shift in mass or correctness?"""
    by = defaultdict(Counter)
    pairs = defaultdict(Counter)
    selected = []
    tails = []
    for u in units:
        kind = u["kind"]
        for rt in ROUTES:
            answers = [obs[k] for k in u[rt]]
            for i, x in enumerate(answers):
                order = study.CELLS[i]
                line = "first" if u["train_first_before"] != bool(i // 2) else "second"
                for name in (
                    "all",
                    order,
                    "train_" + line,
                    "id" + str(u["id_set"]),
                    site(u, i),
                    order + "/" + site(u, i),
                ):
                    c = by[f"{kind}/{rt}/{name}"]
                    c["n"] += 1
                    for m in (*METRICS, "cap"):
                        c[m] += x[m]
                    c["case_only"] += x["bare"] and not x["literal"]
                    c["first_not_bare"] += x["first"] and not x["bare"]
                    c["bare_not_first"] += x["bare"] and not x["first"]
                    c["extra_text"] += len(x["token_ids"]) > 2 or x["cap"]
                if x["first"] and not x["bare"]:
                    tails.append(
                        dict(
                            log=u["pilot"],
                            entity=u["entity"],
                            kind=kind,
                            slot=u["slot"],
                            route=rt,
                            order=order,
                            train_position=line,
                            site=site(u, i),
                            target=x["desired"],
                            text=x["text"],
                            cap=x["cap"],
                            key=x["key"],
                        )
                    )
            for f in (0, 1):
                a, b = answers[f], answers[2 + f]
                for name in ("all", site(u, f), "AC" if not f else "BD"):
                    c = pairs[f"{kind}/{rt}/{name}"]
                    c["n"] += 1
                    c["first_id_change"] += a["first_id"] != b["first_id"]
                    c["first_status_change"] += a["first"] != b["first"]
                    c["bare_status_change"] += a["bare"] != b["bare"]
                    c["literal_status_change"] += a["literal"] != b["literal"]
                    c["changed_reply"] += a["token_ids"] != b["token_ids"]
                    c["same_first_changed_reply"] += (
                        a["first_id"] == b["first_id"] and a["token_ids"] != b["token_ids"]
                    )
                    c["case_only_reply_change"] += (
                        a["bare"] and b["bare"] and a["text"] != b["text"]
                    )
        base = [obs[u[rt][0]] for rt in ROUTES]
        if kind == "direct" and base[0]["bare"] and not base[1]["bare"]:
            selected.append(u)
    return dict(cells=by, train_only=pairs, correct_starts_with_extra=tails), selected


def selected_table(units, obs, losses):
    """Follow pilot losses without dropping new losses or swapping the cohort."""
    lookup = {(u["pilot"], u["entity"], u["slot"]): u for u in units if u["kind"] == "direct"}
    data = []
    for u in losses:
        name, j, s = u["pilot"], u["entity"], u["slot"]
        other = lookup[name, j, 1 - s]
        row = dict(log=name, entity=j, slot=s, target=obs[u["workspace"][0]]["desired"])
        for rt in ROUTES:
            row[rt] = {}
            for i, k in enumerate(study.CELLS):
                a, b = obs[u[rt][i]], obs[other[rt][i]]
                row[rt][k] = dict(
                    target=a["bare"],
                    other=b["bare"],
                    answer=a["text"],
                    sibling=b["text"],
                    pattern=pilot.ordinal_result(a, b) if not i % 2 else pilot.ordinal_result(b, a),
                )
        data.append(row)
    return data


def reading(units, obs):
    lines = [
        "# Station-02 · exact replies on all four presentations",
        "",
        "Order is relative to this record: A original, B fact lines reversed, C train",
        "lines reversed, D both. JSON string literals preserve spaces, punctuation and",
        "newlines. The marker [cap] is not model text. Each row contains four native",
        "greedy answers; [raw C+D IDs](REPLIES.jsonl) preserve EOS and stop reasons.",
        "",
    ]
    records = defaultdict(list)
    for row in prior.paired_rows(units, obs):
        records[row["log"]].append(row)
    for name, rows in records.items():
        lines.extend(
            [
                f"## {name}",
                "",
                "```text",
                rows[0]["record"],
                "```",
                "",
                "| Question | Target | Route | A | B | C | D |",
                "|---|---|---|---|---|---|---|",
            ]
        )
        for row in rows:
            for rt in ROUTES:
                cells = " | ".join(display(x) for x in row[rt])
                lines.append(f"| {row['question']} | {row['target']} | {rt} | {cells} |")
        lines.append("")
    return ("\n".join(lines).rstrip() + "\n").encode()


def sources(units, obs, tok):
    """A word repeated in the record does not identify which slot supplied it."""
    logs = prior.layouts()[0]
    result = defaultdict(Counter)
    for u in units:
        if u["kind"] == "link":
            continue
        r = logs[u["pilot"]]
        j = u["entity"] ^ r["links"] if u["kind"] == "direct" else u["entity"]
        x = u["slot"]
        _, _, _, _, here = pilot.printed_order(r, j)
        _, _, _, _, other = pilot.printed_order(r, 1 - j)
        desc = prior.score.cells.describe(here[x], here[1 - x], other[x], other[1 - x])
        for rt in ROUTES:
            for i, key in enumerate(u[rt]):
                a = obs[key]
                need(a["desired"] == desc["words"]["T"], "target from printed record")
                first = tok.decode([a["first_id"]], skip_special_tokens=False)
                for m, y in (("first", first), ("bare", a["text"] if not a["cap"] else "")):
                    sig = "".join(sym for sym, w in desc["words"].items() if y in (w, w.title()))
                    need(("T" in sig) == a[m], "text and target identity")
                    side = "outer" if site(u, i) in ("00", "11") else "inner"
                    for layer in (
                        "all",
                        study.CELLS[i],
                        side,
                        "shape/" + desc["shape"],
                        site(u, i),
                        side + "/" + desc["shape"],
                    ):
                        result[f"{u['kind']}/{rt}/{m}/{layer}"][sig or "other_or_format"] += 1
    return result


def literal_ledger(units, obs):
    """0/1 vectors refer to A,B,C,D; include all 320 questions, never a success filter."""
    cols = [
        "log",
        "question",
        "target",
        "kind",
        "entity",
        "id_set",
        "slot",
        "controls",
        "train_order",
        "site_order",
    ]
    cols += [f"{rt}_{m}" for rt in ROUTES for m in METRICS]
    rows = ["\t".join(cols)]
    for u, case in zip(units, prior.paired_rows(units, obs), strict=True):
        values = [
            case["log"],
            case["question"],
            case["target"],
            case["kind"],
            str(u["entity"]),
            str(u["id_set"]),
            "-" if u["slot"] is None else str(u["slot"]),
            case.get("controls", "-"),
            "1122" if u["train_first_before"] else "2211",
            ",".join(site(u, i) for i in range(4)),
        ]
        values += ["".join(str(int(a[m])) for a in case[rt]) for rt in ROUTES for m in METRICS]
        need(
            len(values) == len(cols) and not any("\t" in x or "\n" in x for x in values),
            "safe literal ledger",
        )
        rows.append("\t".join(values))
    return ("\n".join(rows) + "\n").encode()


def literal_evidence(tokenizer, folder):
    units, labels, delta = panel.load_panel(tokenizer)
    native = {}
    for parent, terminal, reply, keys in (
        (prior.PRIOR, pilot.TERMINAL, prior.flip.PIN, {u[rt][0] for u in units for rt in ROUTES}),
        (
            panel.HERE,
            panel.FACT_END,
            panel.FACT_ANSWERS,
            {u[rt][1] for u in units for rt in ROUTES},
        ),
        (folder, TRAIN_TERMINAL, TRAIN_ANSWERS, delta.keys()),
    ):
        blob = (parent / "REPLIES.jsonl").read_bytes()
        read = json.loads((parent / "READBACK.json").read_bytes())
        need(
            sha((parent / "FINISHED.json").read_bytes()) == read["terminal"] == terminal
            and sha(blob) == read["replies_sha256"] == reply,
            "session identity",
        )
        batch = index(blob)
        need(batch.keys() == keys and not (native.keys() & batch.keys()), "one answer per key")
        native.update(batch)
    obs, counters = native_free(native, labels, units, panel.st.tokenizer(tokenizer))
    summary, losses = surface(units, obs)
    need(len(losses) == 22 and all(u["outer_before"] for u in losses), "all initial losses")
    summary["sources"] = sources(units, obs, panel.st.tokenizer(tokenizer))
    summary["pilot_losses"] = selected_table(units, obs, losses)
    return {
        "READING.md": reading(units, obs),
        "QUESTIONS.tsv": literal_ledger(units, obs),
        "LITERALS.json": pilot.pretty(counters),
        "SURFACE.json": pilot.pretty(summary),
    }


def verify_subset(small, big):
    if isinstance(small, dict):
        need(isinstance(big, dict) and small.keys() <= big.keys(), "counter missing")
        for k in small:
            verify_subset(small[k], big[k])
    else:
        need(small == big, "literal/private disagreement")


def checked(tokenizer, folder, analysis=None):
    products = literal_evidence(tokenizer, folder)
    if analysis:
        need(sha((analysis / "REPORT.json").read_bytes()) == TRAIN_REPORT, "frozen full report")
        report = json.loads((analysis / "REPORT.json").read_bytes())
        checks = json.loads(products["LITERALS.json"])
        for key in ("robust", "order", "train"):
            verify_subset(checks[key], report[key])
        for side, block in checks["fact"].items():
            verify_subset(block, json.loads((analysis / f"FACT_{side.upper()}.json").read_bytes()))
    return products


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", required=True, type=Path)
    p.add_argument("--results", type=Path, default=HERE)
    p.add_argument("--analysis", type=Path)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    products = checked(a.tokenizer, a.results, a.analysis)
    for k, blob in products.items():
        path = a.results / k
        if not a.verify_only:
            with path.open("xb") as f:
                f.write(blob)
        need(path.read_bytes() == blob, "literal report drift")
    print(json.dumps({k: sha(v) for k, v in products.items()}, sort_keys=True))
