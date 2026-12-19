"""Paired Station pilot decomposition after complete, source-bound native replay."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, median

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_station_pilot as replay  # noqa: E402
import score_v27_station as score  # noqa: E402
import v27_station_rectangle as st  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

SOURCE = "5f44569b6e871fb0705eff7715c9ada280502898"
TERMINAL = "18b00e93f4470bd56dea0f231da07e95ddbf46505ff60269c397bd97dd0b7d87"
ROUTES = ("inline", "workspace")
METRICS = ("first", "bare", "literal")
POSITIONS = ("changed", "same_train_other_slot", "other_train_same_slot", "diagonal")


def spellings(tok, word):
    alt = word.lower() if word.isupper() else word.title()
    seq = [tok.encode(" " + x, add_special_tokens=False).ids for x in (word, alt)]
    need(all(len(x) == 1 for x in seq) and seq[0] != seq[1], "one-token pair")
    return [v[0] for v in seq]


def pool(a, b):
    return max(a, b) + math.log1p(math.exp(-abs(a - b)))


def decision(row, label, tokens):
    vec = replay.vector(row["first"])
    answer = label["answer"]
    ids = tokens[answer]
    need(ids == [label["answer_id"], label["alternate_id"]], "spelling IDs")
    a, b = (float(vec[i]) for i in ids)
    best = max(a, b)
    unmasked = vec.copy()
    unmasked[ids] = -float("inf")
    rival = int(unmasked.argmax())
    delta = best - float(vec[rival])
    return dict(
        native_first=row["token_ids"][0],
        native_ties=row["first"]["top_ties"],
        canonical=a,
        alternate=b,
        case_gap=a - b,
        against_vocab=delta,
        rival_id=rival,
        lse={k: pool(*(float(vec[i]) for i in tokens[k])) for k in st.WORDS}
        if label["kind"] != "link"
        else {},
        scores={k: max(float(vec[i]) for i in tokens[k]) for k in st.WORDS}
        if label["kind"] != "link"
        else {},
    )


def match(words, value):
    return "".join(k for k, w in words.items() if value == w) or "outside"


def clean(text, cap):
    return text.lower() if not cap and text in (text.lower(), text.title()) else None


def tallies(items):
    return dict(
        n=len(items),
        **{k: sum(x[k] for x in items) for k in (*METRICS, "cap")},
        first_only=sum(x["first"] and not x["bare"] for x in items),
        noncanonical_bare=sum(x["bare"] and not x["literal"] for x in items),
        vocab_tie=sum(x["against_vocab"] == 0 for x in items),
        native_tie=sum(x["native_ties"] > 1 for x in items),
        mean_target_vs_vocab=mean(x["against_vocab"] for x in items) if items else None,
        mean_canonical_vs_alt=mean(x["case_gap"] for x in items) if items else None,
    )


def transitions(pairs, metric):
    return dict(
        n=len(pairs),
        both=sum(a[metric] and b[metric] for a, b in pairs),
        gain=sum(not a[metric] and b[metric] for a, b in pairs),
        loss=sum(a[metric] and not b[metric] for a, b in pairs),
        neither=sum(not a[metric] and not b[metric] for a, b in pairs),
        neither_text_changed=sum(
            not a[metric] and not b[metric] and a["text"] != b["text"] for a, b in pairs
        ),
        text_changed=sum(a["text"] != b["text"] for a, b in pairs),
        token_changed=sum(a["token_ids"] != b["token_ids"] for a, b in pairs),
    )


def build(labels, rows, tok):
    gold, tables = score.loaded(labels, [replay.answer(x) for x in rows], tok)
    logical, physicals = score.records(True)
    tokens = {k: spellings(tok, k) for k in set(gold.values())}
    native = {i: k for k, ids in tokens.items() for i in ids}
    need(len(native) == 2 * len(tokens), "separate spellings")
    for row in rows:
        lab = labels[row["key"]]
        pos = score.at(lab)
        out = tables[lab["route"]][pos]
        out.update(
            decision(row, lab, tokens),
            key=row["key"],
            token_ids=row["token_ids"],
            desired=lab["answer"],
            stop_reason=row["stop_reason"],
        )
        need(
            out["first"] == (native.get(out["native_first"]) == lab["answer"]),
            "native first spelling",
        )
    need(all(set(t) == set(gold) for t in tables.values()), "complete physical census")
    questions = []
    for k, word in sorted(gold.items()):
        rec, kind, j, slot = k
        r = physicals[rec]
        questions.append(
            dict(
                id_set=r["group"],
                echo=f"{r['repeat_new']}{r['stable_echo']}",
                log=r["key"],
                record=r["record"],
                kind=kind,
                j=j,
                slot=slot,
                prompt=next(
                    q for what, i, s, q, _ in st.questions(r) if (what, i, s) == (kind, j, slot)
                ),
                desired=word,
                **{route: t[k] for route, t in tables.items()},
            )
        )
    return logical, physicals, gold, tables, native, questions


def paired(items):
    return dict(
        **{route: tallies([r[route] for r in items]) for route in ROUTES},
        paired={m: transitions([(r["inline"], r["workspace"]) for r in items], m) for m in METRICS},
    )


def strata(items, columns, func):
    out = dict(all=func(items))
    for col in columns:
        for val in sorted(set(row[col] for row in items)):
            out[f"{col}/{val}"] = func([r for r in items if r[col] == val])
    return out


def summary(items):
    result = paired(items)
    for route in ROUTES:
        out = result[route]
        out["bare_matches"] = dict(Counter(r[route]["source"] for r in items))
        out["first_matches"] = dict(Counter(r[route]["first_source"] for r in items))
        out["joint_link_direct_composed"] = sum(
            r[route]["eligible"] and r[route]["bare"] for r in items
        )
        out["word_margin"] = {}
        for letter in "NOD":
            contrasts = [
                r[route]["deltas"][letter] for r in items if r["words"]["T"] != r["words"][letter]
            ]
            out["word_margin"][letter] = dict(
                n=len(contrasts),
                equal_word_excluded=len(items) - len(contrasts),
                mean=mean(contrasts) if contrasts else None,
                positive=sum(x > 0 for x in contrasts),
                zero=sum(x == 0 for x in contrasts),
                negative=sum(x < 0 for x in contrasts),
            )
    return result


def composed(logical, gold, tables, native):
    out = []
    for echo, group, pairs in score.edits(logical, gold):
        for position, ends in zip(POSITIONS, pairs, strict=True):
            for after, (link, direct, c) in enumerate(ends):
                info = score.cells.station_cells(gold, c)
                row = dict(
                    id_set=group,
                    echo=echo,
                    position=position,
                    after=after,
                    entity=c[2],
                    slot=c[3],
                    record=c[0],
                    shape=info["shape"],
                    words=info["words"],
                )
                for route, tab in tables.items():
                    obs = tab[c]
                    known = clean(obs["text"], obs["cap"])
                    letters = match(info["words"], known)
                    need(("T" in letters) == obs["bare"], "cell vs bare")
                    values = obs["scores"]
                    row[route] = dict(
                        obs,
                        link_ok=tab[link]["bare"],
                        direct_ok=tab[direct]["bare"],
                        eligible=tab[link]["bare"] and tab[direct]["bare"],
                        link_key=tab[link]["key"],
                        direct_key=tab[direct]["key"],
                        source=letters,
                        first_source=match(info["words"], native.get(obs["native_first"])),
                        deltas={
                            k: values[gold[c]] - values[v]
                            for k, v in info["words"].items()
                            if k != "T"
                        },
                    )
                row["common"] = all(row[rt]["eligible"] for rt in ROUTES)
                out.append(row)
    need(
        len(out) == len({(r["record"], r["entity"], r["slot"]) for r in out}) == 128,
        "composed census",
    )
    return out


def printed_order(r, j):
    """Parse the literal, not the nominal entity ID. They coincide only in the pilot."""
    lines = r["record"].splitlines()
    train = st.TRAINS[r["group"]][j]
    (tr,) = [i for i, line in enumerate(lines[:2]) if line.split()[1] == train]
    letter = lines[tr][-2]
    (fact,) = [i for i, line in enumerate(lines[2:]) if line.startswith(f"Platform {letter}: ")]
    words = lines[fact + 2].split(": ")[1].removesuffix(".").split(", ")
    need(
        letter == st.PLATFORMS[r["group"]][j ^ r["links"]]
        and fact == (j ^ r["links"] ^ r["tags"] ^ r["line"])
        and len(words) == 2
        and len(set(words)) == 2,
        "printed address",
    )
    return tr, fact, train, letter, words


def gap(outer, inner, pooling):
    """Contrast the same pair of words under both requested ordinals, inner minus outer."""
    e, i = outer["desired"], inner["desired"]
    a, b = [x[pooling][i] - x[pooling][e] for x in (outer, inner)]
    bias, cue = (b + a) / 2, (b - a) / 2
    need(
        math.isclose(bias + cue, b, abs_tol=1e-10) and math.isclose(bias - cue, a, abs_tol=1e-10),
        "exact two-point identity",
    )
    return dict(outer_query=a, inner_query=b, bias=bias, cue=cue)


def ordinal_result(edge, mid):
    e, i = (x["desired"] for x in (edge, mid))
    a, b = (clean(x["text"], x["cap"]) for x in (edge, mid))
    if (a, b) == (e, i):
        return "both"
    if a == b == i:
        return "repeat_inner"
    if a == b == e:
        return "repeat_outer"
    return "inverted" if (a, b) == (i, e) else "other"


def ordinal_pairs(physicals, gold, tables):
    pairs = []
    for rec, r in physicals.items():
        for j in (0, 1):
            tr, fact, train, letter, words = printed_order(r, j)
            for ki, kind in ((1, "direct"), (2, "composed")):
                # First word of first printed platform, second of second = outer.
                outer, inner = [score.triple(r, j, s)[ki] for s in (fact, 1 - fact)]
                need(
                    gold[outer] == words[fact] and gold[inner] == words[1 - fact],
                    "physical ordinal",
                )
                item = dict(
                    id_set=r["group"],
                    record=rec,
                    log=r["key"],
                    kind=kind,
                    entity=j,
                    train=train,
                    platform=letter,
                    train_row=tr,
                    fact_row=fact,
                    echo=f"{r['repeat_new']}{r['stable_echo']}",
                    outer_word=gold[outer],
                    inner_word=gold[inner],
                )
                for rt, t in tables.items():
                    edge, mid = t[outer], t[inner]
                    item[rt] = dict(
                        outer=edge,
                        inner=mid,
                        pattern=ordinal_result(edge, mid),
                        F=gap(edge, mid, "scores"),
                        G=gap(edge, mid, "lse"),
                    )
                pairs.append(item)
    need(len(pairs) == 128, "two task types, two ordinal pairs per log")
    return pairs


def signs(values):
    return dict(
        n=len(values),
        positive=sum(x > 0 for x in values),
        zero=values.count(0),
        negative=sum(x < 0 for x in values),
        mean=mean(values) if values else None,
        median=median(values) if values else None,
    )


def pair_report(rows):
    losses = [
        r for r in rows if r["inline"]["outer"]["bare"] and not r["workspace"]["outer"]["bare"]
    ]
    report = dict(n=len(rows), outer_losses=len(losses))
    for pos in ("outer", "inner"):
        report[pos] = paired([{rt: r[rt][pos] for rt in ROUTES} for r in rows])
    for rt in ROUTES:
        rpt = report[rt] = dict(patterns=dict(Counter(r[rt]["pattern"] for r in rows)))
        repeated = [r for r in rows if r[rt]["pattern"] == "repeat_inner"]
        for metric in ("F", "G"):
            rpt[metric] = {
                col: signs([r[rt][metric][col] for r in rows])
                for col in ("outer_query", "inner_query", "bias", "cue")
            }
            for key, items in (("repeat_inner", repeated), ("outer_losses", losses)):
                rpt[metric][key] = dict(
                    cue=signs([r[rt][metric]["cue"] for r in items]),
                    outer_query=signs([r[rt][metric]["outer_query"] for r in items]),
                )
    for metric in ("F", "G"):
        report["paired_" + metric] = {
            col: signs([r["workspace"][metric][col] - r["inline"][metric][col] for r in rows])
            for col in ("outer_query", "inner_query", "bias", "cue")
        }
    return report


def word_report(rows):
    report = {}
    for pos in ("outer", "inner"):
        report[pos] = strata(
            [dict(word=r[pos + "_word"], **{rt: r[rt][pos] for rt in ROUTES}) for r in rows],
            ("word",),
            paired,
        )
    return report


def bystander(logs, ps, answers):
    """Separate correctness on both sides from switching an initially correct answer."""
    groups = defaultdict(list)
    for _, _, edits in score.edits(logs, {k: o["desired"] for k, o in answers["inline"].items()}):
        for role, (a, b) in zip(POSITIONS, edits, strict=True):
            rec, _, j, s = a[2]
            fact = printed_order(ps[rec], j)[1]
            need(printed_order(ps[b[2][0]], j)[1] == fact, "edit moved platform")
            side = "outer" if fact == s else "inner"
            for i, kind in ((1, "direct"), (2, "composed")):
                for rt, t in answers.items():
                    sample = (t[a[i]], t[b[i]])
                    groups[kind, rt, side, role].append(sample)
                    if role != "changed":
                        groups[kind, rt, side, "stable"].append(sample)
    result = {}
    for key, items in groups.items():
        need(len(items) == (24 if key[-1] == "stable" else 8), "balanced edit split")
        result["/".join(key)] = dict(
            transitions(items, "bare"),
            casefold_switch=sum(x["text"].casefold() != y["text"].casefold() for x, y in items),
            canonical_both=sum(x["literal"] and y["literal"] for x, y in items),
        )
    return result


def diagnostics(labels, rows, tok):
    logs, ps, gold, view, native, q = build(labels, rows, tok)
    triples = composed(logs, gold, view, native)
    aligned = ordinal_pairs(ps, gold, view)
    report = dict(
        source=SOURCE,
        terminal=TERMINAL,
        status="EXPLORATORY_DEVELOPMENT_ONLY",
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        questions={},
        edits=bystander(logs, ps, view),
        composed=strata(
            triples, ("id_set", "echo", "shape", "slot", "position", "common", "after"), summary
        ),
        ordinals={},
    )
    for kind in ("link", "direct", "composed"):
        cases = [r for r in q if r["kind"] == kind]
        report["questions"][kind] = strata(cases, ("id_set", "echo", "slot", "desired"), paired)
        if kind == "link":
            continue
        pairs = [r for r in aligned if r["kind"] == kind]
        report["ordinals"][kind] = dict(
            groups=strata(pairs, ("id_set", "fact_row", "echo"), pair_report),
            by_word=word_report(pairs),
            excluding_stone_as_outer_target=pair_report(
                [r for r in pairs if r["outer_word"] != "stone"]
            ),
            each_id_held_out={
                str(i): pair_report([r for r in pairs if r["id_set"] != i]) for i in range(4)
            },
            unique_four=pair_report(
                [r for r in pairs if len(set(sum(ps[r["record"]]["cells"], ()))) == 4]
            ),
        )
    for route in ROUTES:
        keys = [r[route][k]["key"] for r in aligned for k in ("outer", "inner")]
        need(
            len(keys) == len(set(keys)) == 256
            and set(keys) == {r[route]["key"] for r in q if r["kind"] != "link"},
            "each physical word question once",
        )
    return report, q, triples, aligned


def verify(root, panel, tok):
    furnace = root / "furnace"
    end = (furnace / "FINISHED.json").read_bytes()
    need(sha(end) == TERMINAL and json.loads(end)["source"] == SOURCE, "pinned native terminal")
    need(replay.g.manifest(furnace) == json.loads(end)["files"], "raw manifest")
    tasks = replay.pilot.parent(panel / "prompts", tok)
    rows = replay.shared.rows(furnace / "PULSES.jsonl")
    phases, obs = replay.replay(tasks, rows, tok)
    read = json.loads((root / "replay/READBACK.json").read_bytes())
    replies = (root / "replay/REPLIES.jsonl").read_bytes()
    need(
        read["terminal"] == TERMINAL
        and read["source"] == SOURCE
        and read["forwards"] == len(phases)
        and all(read[k] == v for k, v in obs.items())
        and sha(replies) == obs["replies_sha256"],
        "replay join",
    )
    labels = score.read_labels(panel / "offline_only/rows.jsonl", True)
    expected = score.report(labels, list(map(json.loads, replies.splitlines())), tok, True)
    expected.update(
        answers_sha256=sha(replies),
        key_sha256=sha((panel / "offline_only/rows.jsonl").read_bytes()),
        pilot=True,
    )
    need(json.loads((root / "replay/SCORES.json").read_bytes()) == expected, "frozen score replay")
    return labels, rows


def pretty(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def blindspot(report):
    """A small tracked subset. Full diagnostic rows and tables remain local."""
    return dict(
        source=SOURCE,
        terminal=TERMINAL,
        status=report["status"],
        routes={k: r["all"] for k, r in report["questions"].items()},
        edits=report["edits"],
        ordinals={k: r["groups"]["all"] for k, r in report["ordinals"].items()},
        common=report["composed"].get("common/True", summary([])),
        outside=report["composed"].get("common/False", summary([])),
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def reading(questions):
    """One line per physical platform; all replies verbatim in ordinal order."""
    from itertools import groupby

    lines = [
        "# Station-02 · all 640 original replies",
        "",
        "32 logs, two lines per log, ten independent questions per view. "
        "I = inline, W = Workspace.",
        "Read the two words in **printed** order. Slashes separate two independent replies.",
        "Every reply ended with EOS. Capitalization, punctuation and extra text are literal.",
        "Each letter comes from the train→platform question. Direct asks by platform;",
        "composed asks by train. The log is unchanged between views.",
        "",
    ]
    total = 0
    for log, rows in groupby(sorted(questions, key=lambda x: x["log"]), key=lambda x: x["log"]):
        block = {(x["kind"], x["j"], x["slot"]): x for x in rows}
        need(len(block) == 10, "ten questions per log")
        record = block["link", 0, None]["record"]
        group = block["link", 0, None]["id_set"]
        lines.extend(
            [
                f"## {log}",
                "",
                "```text",
                record,
                "```",
                "",
                "| Train → platform | Link I / W | Direct I | Direct W | Composed I | Composed W |",
                "|---|---|---|---|---|---|",
            ]
        )
        for entry in record.splitlines()[2:]:
            letter = entry.split(":")[0][-1]
            (j,) = [k for k in (0, 1) if block["link", k, None]["desired"] == letter]
            train = st.TRAINS[group][j]
            p = st.PLATFORMS[group].index(letter)
            fields = [[block["link", j, None][rt] for rt in ROUTES]]
            fields.extend(
                [
                    [block[kind, idx, s][rt] for s in (0, 1)]
                    for kind, idx in (("direct", p), ("composed", j))
                    for rt in ROUTES
                ]
            )
            cells = []
            for values in fields:
                need(
                    all(
                        v["stop_reason"] == "eos"
                        and v["text"]
                        and not any(c in v["text"] for c in ("`", "|", "\n"))
                        for v in values
                    ),
                    "literal sheet conventions",
                )
                cells.append(" / ".join(f"`{v['text']}`" for v in values))
                total += len(values)
            lines.append(f"| {train} → {letter} | " + " | ".join(cells) + " |")
        lines.append("")
    need(total == 640, "literal replies")
    return "\n".join(lines).encode()


def files(report, q, triples, pairs):
    out = {"REPORT.json": pretty(report), "PROFILE.json": pretty(blindspot(report))}
    for name, data in (("QUESTIONS", q), ("COMPOSED", triples), ("ORDINALS", pairs)):
        out[name + ".jsonl"] = b"".join(map(replay.encoded, data))
    out["READING.md"] = reading(q)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    for key in ("root", "panel", "tokenizer", "out"):
        ap.add_argument("--" + key, type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    tok = st.tokenizer(a.tokenizer)
    outputs = files(*diagnostics(*verify(a.root, a.panel, tok), tok))
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
    for name, data in outputs.items():
        if a.verify_only:
            need((a.out / name).read_bytes() == data, "analysis changed: " + name)
        else:
            with (a.out / name).open("xb") as stream:
                stream.write(data)
        print(name, sha(data))
