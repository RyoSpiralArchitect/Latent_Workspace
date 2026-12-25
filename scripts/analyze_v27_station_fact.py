"""Pair the same original-model question at both fact positions, offline only."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_pilot as pilot  # noqa: E402
import read_v27_station_pilot as native  # noqa: E402
import run_v27_station_fact as fresh  # noqa: E402
import score_v27_station as score  # noqa: E402
import v27_station_fact_flip as flip  # noqa: E402
import v27_station_ordinal_square as decomposition  # noqa: E402
import v27_station_rectangle as st  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

SOURCE = "469820c4d73416127d32f4b0ea63f824a5159495"
PRIOR = st.ROOT / "provenance/engineering/v27_station02_pilot01_20261219"
ROUTES = st.ROUTES
ORDERS = ("pilot", "reversed")


def probability(vector, ids):
    """Two spellings vs the entire vocabulary, not a binary renormalization."""
    import numpy as np

    v = vector.astype(np.float64)
    need(np.isfinite(v).all() and len(set(ids)) == 2, "finite two-case probability")
    z = np.exp(v - v.max())
    return float(z[list(ids)].sum() / z.sum())


def layouts():
    """Physical logs for each session. Use printed IDs, not the pilot layout shortcut."""
    a, _ = score.records(True)
    all_logs = {r["key"]: r for r in st.records()}
    b = {}
    for k, old in a.items():
        key = st.twin(k, "line")
        new = all_logs[key]
        lines = old["record"].splitlines()
        need(
            new["record"].splitlines() == [lines[i] for i in (0, 1, 3, 2)], "only fact lines change"
        )
        for j in (0, 1):
            tr, f, n, letter, words = pilot.printed_order(old, j)
            need(
                pilot.printed_order(new, j) == (tr, 1 - f, n, letter, words),
                "same content on flipped row",
            )
        b[key] = new
    return a, b


def native_metrics(row, lab, ids, neighbor):
    vec = native.vector(row["first"])
    target = lab["answer"]
    ti = ids[target]
    need([lab["answer_id"], lab["alternate_id"]] == ti, "target case IDs")
    a, b = (float(vec[i]) for i in ti)
    info = dict(
        top_id=row["first"]["argmax_id"],
        ties=row["first"]["top_ties"],
        canonical=a,
        alternate=b,
        p_target=probability(vec, ti),
    )
    if neighbor is not None:
        ni = ids[neighbor]
        c, d = (float(vec[i]) for i in ni)
        info.update(
            F=max(a, b) - max(c, d),
            G=pilot.pool(a, b) - pilot.pool(c, d),
            neighbor=neighbor,
            p_neighbor=probability(vec, ni),
        )
    return info


def ledger(panel, labels, replies, tok, vectors=None):
    """Join by opaque keys only. Synthetic tests may omit vectors and observations."""
    out = {}
    data = score.index(replies)
    need(data.keys() <= labels.keys(), "not a panel response")
    if vectors is not None:
        need(vectors.keys() == data.keys(), "no unpaired vectors")
    ids = {w: pilot.spellings(tok, w) for w in {r["answer"] for r in labels.values()}}
    by_cell = {(v["route"], *score.at(v)): v for v in labels.values()}
    for u in panel:
        for rt in ROUTES:
            for key in u[rt]:
                if key not in data:
                    continue
                item = labels[key]
                ans = score.parse(data[key], item, tok)
                ans.update(
                    key=key,
                    desired=item["answer"],
                    token_ids=data[key]["token_ids"],
                    stop_reason=data[key]["stop_reason"],
                )
                if vectors is not None:
                    row = vectors[key]
                    need(
                        row["route"] == rt and native.answer(row) == data[key], "exact vector join"
                    )
                    neighbor = None
                    if item["kind"] != "link":
                        n = by_cell[
                            rt, item["record"], item["kind"], item["entity"], 1 - item["slot"]
                        ]
                        neighbor = n["answer"]
                        need(neighbor != item["answer"], "within-platform words differ")
                    ans.update(native_metrics(row, item, ids, neighbor))
                out[key] = ans
    need(set(out) == set(data), "complete physical mapping")
    return out


def ordered_keys(u, rt):
    keys = u[rt]
    return keys if u["outer_before"] is not False else keys[::-1]


def paired_continuous(units, obs, field):
    """Positive = larger when inner; for link controls it means larger after the flip."""
    values = {r: [] for r in ROUTES}
    for u in units:
        if not all(k in obs and field in obs[k] for rt in ROUTES for k in u[rt]):
            continue
        for rt in ROUTES:
            a, b = ordered_keys(u, rt)
            values[rt].append(obs[b][field] - obs[a][field])
    delta = [b - a for a, b in zip(*values.values(), strict=True)]
    return dict(
        paired=len(delta),
        missing=len(units) - len(delta),
        **{rt: pilot.signs(v) for rt, v in values.items()},
        difference=pilot.signs(delta),
    )


def eligibility(units, obs):
    lookup = {(u["pilot"], u["kind"], u["entity"], u["slot"]): u for u in units}
    orig = layouts()[0]
    flags = {}
    for u in units:
        if u["kind"] != "composed":
            continue
        name, j = u["pilot"], u["entity"]
        link = lookup[name, "link", j, None]
        direct = lookup[name, "direct", j ^ orig[name]["links"], u["slot"]]
        controls = [k for item in (link, direct) for rt in ROUTES for k in item[rt]]
        flags[name, j, u["slot"]] = (
            "unknown"
            if not all(k in obs for k in controls)
            else "matched"
            if all(obs[k]["bare"] for k in controls)
            else "outside"
        )
    return flags


def pair_table(units, obs):
    """Every group uses a physically oriented comparison, never chronological sorting."""
    origins = layouts()[0]
    groups = defaultdict(list)
    flags = eligibility(units, obs)
    for u in units:
        kind = u["kind"]
        groups[kind].append(u)
        groups[f"{kind}/id{u['id_set']}"].append(u)
        if kind == "link":
            continue
        j, s = u["entity"], u["slot"]
        r = origins[u["pilot"]]
        who = j ^ r["links"] if kind == "direct" else j
        _, fact, _, _, words = pilot.printed_order(r, who)
        need((fact == s) == u["outer_before"], "direction derived from print")
        shape = score.cells.describe(
            words[s],
            words[1 - s],
            *[r["cells"][1 - (who ^ r["tags"] ^ r["links"])][i] for i in (s, 1 - s)],
        )["shape"]
        direction = "outer_first" if u["outer_before"] else "inner_first"
        for tag in (
            direction,
            f"slot{s}",
            f"shape/{shape}",
            f"word/{words[s]}",
            f"echo/{r['repeat_new']}{r['stable_echo']}",
            f"{direction}/slot{s}",
            f"id{r['group']}/{direction}",
        ):
            groups[kind + "/" + tag].append(u)
        if kind == "composed":
            groups[kind + "/" + flags[u["pilot"], j, s]].append(u)
    for tag in ("matched", "outside", "unknown"):
        groups["composed/" + tag]
    result = {}
    for name, subset in groups.items():
        fields = (
            ["p_target"] if name.split("/")[0] == "link" else ["F", "G", "p_target", "p_neighbor"]
        )
        result[name] = dict(
            **{m: flip.contrast(subset, obs, m) for m in pilot.METRICS},
            **{f: paired_continuous(subset, obs, f) for f in fields},
        )
    return result


def order_scores(layer, labels, obs):
    by_record = {st.physical(x): x for x in layer.values()}
    scope = {k: v for k, v in labels.items() if v["record"] in by_record}
    truth = {score.at(lab): lab["answer"] for lab in scope.values()}
    need(len(scope) == 640 and len(truth) == 320, "one order")
    views = {
        rt: {score.at(lab): obs[k] for k, lab in scope.items() if lab["route"] == rt and k in obs}
        for rt in ROUTES
    }
    return dict(
        routes={rt: score.evaluate(layer, by_record, truth, tab) for rt, tab in views.items()},
        inline_to_workspace=score.compare(by_record, *views.values()),
    )


def response_patterns(units, obs):
    """Two ordinal requests for the same platform in both layouts: 64 blocks per kind."""
    grouped = defaultdict(dict)
    for u in units:
        if u["kind"] != "link":
            grouped[(u["kind"], u["pilot"], u["entity"])][u["slot"]] = u
    out = {k: {rt: Counter() for rt in ROUTES} for k in ("direct", "composed")}
    for (kind, _, _), pair in grouped.items():
        need(
            set(pair) == {0, 1} and pair[0]["outer_before"] != pair[1]["outer_before"], "two slots"
        )
        for rt in ROUTES:
            ctr = out[kind][rt]
            if not all(k in obs for u in pair.values() for k in u[rt]):
                ctr["missing"] += 1
                continue

            def pattern(order):
                x, y = sorted(pair.values(), key=lambda u: u["outer_before"] == bool(order))
                a, b = (obs[u[rt][order]] for u in (x, y))
                return pilot.ordinal_result(a, b)

            ctr[pattern(0) + "->" + pattern(1)] += 1
    need(
        all(sum(c.values()) == 64 for by_route in out.values() for c in by_route.values()),
        "complete block budget",
    )
    return out


def transitions(units, obs):
    results = {}
    for kind in ("link", "direct", "composed"):
        items = [u for u in units if u["kind"] == kind]
        for i, side in enumerate(("pilot", "reversed") if kind == "link" else ("outer", "inner")):
            pairs = []
            for u in items:
                a, b = (ordered_keys(u, rt)[i] for rt in ROUTES)
                if a in obs and b in obs:
                    pairs.append((obs[a], obs[b]))
            results[kind + "/" + side] = dict(
                planned=len(items),
                observed=len(pairs),
                missing=len(items) - len(pairs),
                **{m: pilot.transitions(pairs, m) for m in pilot.METRICS},
            )
    return results


def physical_tables(units, obs):
    def census(keys):
        observed = [obs[key] for key in keys if key in obs]
        vectors = [x for x in observed if "ties" in x]
        return dict(
            planned=len(keys),
            observed=len(observed),
            missing=len(keys) - len(observed),
            **{m: sum(x[m] for x in observed) for m in (*pilot.METRICS, "cap")},
            noncanonical_bare=sum(x["bare"] and not x["literal"] for x in observed),
            first_bare_disagree=sum(x["first"] != x["bare"] for x in observed),
            native_vectors=len(vectors),
            top_ties=dict(Counter(str(x["ties"]) for x in vectors)),
            neighbor_ties=sum(x["F"] == 0 for x in vectors),
        )

    result = {}
    for k in ("direct", "composed"):
        for rt in ROUTES:
            for i, order in enumerate(ORDERS):
                table = defaultdict(list)
                by_id = defaultdict(list)
                for u in units:
                    if u["kind"] != k:
                        continue
                    slot = u["slot"]
                    row = slot if u["outer_before"] != bool(i) else 1 - slot
                    table[f"{row}{slot}"].append(u[rt][i])
                    by_id[f"id{u['id_set']}/{row}{slot}"].append(u[rt][i])
                need(len(table) == 4 and all(len(x) == 32 for x in table.values()), "four cells")
                need(len(by_id) == 16 and all(len(x) == 8 for x in by_id.values()), "id cells")
                result[f"{k}/{rt}/{order}"] = {name: census(keys) for name, keys in table.items()}
                result[f"{k}/{rt}/{order}/by_id"] = {n: census(keys) for n, keys in by_id.items()}
    return result


def analyze(units, labels, replies, tok, vectors=None):
    obs = ledger(units, labels, replies, tok, vectors)
    by_order = {
        order: order_scores(layer, labels, obs)
        for order, layer in zip(ORDERS, layouts(), strict=True)
    }
    main = pair_table(units, obs)
    frozen = flip.table(units, labels, replies, tok)
    need(
        all(main[k][metric] == value for k, sub in frozen.items() for metric, value in sub.items()),
        "preregistered counters",
    )
    return dict(
        planned=len(labels),
        observed=len(obs),
        missing=len(labels) - len(obs),
        vector_observations=len(vectors) if vectors is not None else 0,
        status="INCOMPLETE" if len(obs) < len(labels) else "PAIRED_DESCRIPTIVE_ONLY",
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        by_order=by_order,
        pairs=main,
        physical=physical_tables(units, obs),
        ordinal_patterns=response_patterns(units, obs),
        route_transitions=transitions(units, obs),
    ), obs


def session(root, protocol, source, terminal, prompts, tok):
    def read(name):
        return json.loads((root / name).read_bytes())

    data = root / "furnace"
    need(
        sha((data / "FINISHED.json").read_bytes()) == terminal and read("exit.json")["exit"] == 0,
        "terminal and clean dispatch",
    )
    end = read("furnace/FINISHED.json")
    start = read("furnace/STARTED.json")
    need(
        end
        == dict(
            source=source,
            tree=native.g.git("rev-parse", source + "^{tree}"),
            files=native.g.manifest(data),
            updates=0,
            status=protocol.STATUS,
            completed=640,
            **protocol.lineage(),
        )
        and start["source"] == source
        and start["policy"] == fresh.pilot.POLICY
        and start["window"] == sha((root / "admit.json").read_bytes())
        and start["no_retry"]
        and start["cut"] == 4,
        "receipt identity",
    )
    rows = native.shared.rows(data / "PULSES.jsonl")
    phases, replayed = native.replay(protocol.parent(prompts, tok), rows, tok)
    report = read("replay/READBACK.json")
    need(
        report["source"] == source
        and report["terminal"] == terminal
        and report["forwards"] == len(phases)
        and all(report[k] == v for k, v in replayed.items())
        and replayed["first_dtypes"] == {"torch.bfloat16": 640}
        and sha((root / "replay/REPLIES.jsonl").read_bytes()) == replayed["replies_sha256"],
        "previously validated observations",
    )
    adm = read("furnace/ADMISSION.json")
    contract = {k: adm[k] for k in ("runtime", "limits", "repository", "snapshot")}
    contract.update(
        gpu=adm["resources"]["uuid"],
        device_bytes=adm["resources"]["total"],
        body=read("furnace/BODY.json"),
        original_graph=read("furnace/BODY_BEFORE.json"),
        policy=start["policy"],
        cut=start["cut"],
    )
    return rows, contract


def verify_study(a):
    need(a.terminal != pilot.TERMINAL, "independent new terminal")
    tok = st.tokenizer(a.tokenizer)
    units, labels, delta = flip.load_panel(a.tokenizer)
    need(
        sha(st.pack(delta)) == fresh.PROMPTS
        and sha(b"".join(map(encoded, units))) == json.loads(fresh.PLAN.read_bytes())["matches"],
        "exact frozen twins",
    )
    base, meta = session(
        a.pilot, native.pilot, pilot.SOURCE, pilot.TERMINAL, a.pilot / "pilot/prompts", tok
    )
    last = labels.keys() - delta.keys()
    need(
        {r["key"] for r in base} == last
        and sha((a.pilot / "replay/REPLIES.jsonl").read_bytes()) == flip.PIN,
        "sealed pilot replies",
    )
    rev = []
    if not a.baseline_only:
        rev, other = session(a.run, fresh, SOURCE, a.terminal, a.run / "proposal/prompts", tok)
        need(meta == other, "original-only session parity")
        need({r["key"] for r in rev} == delta.keys(), "all and only reversed prompts")
        last = labels.keys()
    entries = score.index(base + rev)
    need(
        entries.keys() == last,
        "complete union",
    )
    report, obs = analyze(units, labels, [native.answer(r) for r in entries.values()], tok, entries)
    before = report["by_order"]["pilot"]
    old = json.loads((PRIOR / "SCORES.json").read_bytes())
    need(all(v == old[k] for k, v in before.items()), "unchanged pilot scores")
    report.update(
        execution=None if a.baseline_only else SOURCE,
        terminal=a.terminal,
        pilot_terminal=pilot.TERMINAL,
        contract=meta,
    )
    return units, obs, report


def slot_response(units, obs):
    """Hold the platform and record fixed and change just the requested ordinal."""
    source = {(u["kind"], u["pilot"], u["entity"], u["slot"]): u for u in units}
    results = {}
    for kind in ("direct", "composed"):
        for i, order in enumerate(ORDERS):
            outer_items = [u for u in units if u["kind"] == kind and u["outer_before"] != bool(i)]
            need(len(outer_items) == 64, "one outer ordinal per platform")
            values = []
            for item in outer_items:
                other = source[kind, item["pilot"], item["entity"], 1 - item["slot"]]
                if not all(
                    u[rt][i] in obs and "G" in obs[u[rt][i]] for u in (item, other) for rt in ROUTES
                ):
                    continue
                pair = {}
                for rt in ROUTES:
                    a, b = (obs[u[rt][i]] for u in (item, other))
                    need(
                        a["desired"] == b["neighbor"] and b["desired"] == a["neighbor"],
                        "same word across ordinal switch",
                    )
                    pair[rt] = dict(
                        both=a["bare"] and b["bare"],
                        outer=a["bare"],
                        inner=b["bare"],
                        p_outer_when_asked=a["p_target"],
                        p_outer_other_question=b["p_neighbor"],
                        change=a["p_target"] - b["p_neighbor"],
                        first_gap=a["F"],
                        F_cue=(a["F"] + b["F"]) / 2,
                        G_cue=(a["G"] + b["G"]) / 2,
                        pattern=pilot.ordinal_result(a, b),
                    )
                values.append(pair)

            def stats(subset):
                return {
                    rt: dict(
                        n=len(subset),
                        both=sum(x[rt]["both"] for x in subset),
                        **{
                            m: pilot.signs([x[rt][m] for x in subset])
                            for m in (
                                "p_outer_when_asked",
                                "p_outer_other_question",
                                "change",
                                "F_cue",
                                "G_cue",
                                "first_gap",
                            )
                        },
                    )
                    for rt in ROUTES
                }

            results[kind + "/" + order] = dict(
                planned=64,
                missing=64 - len(values),
                all=stats(values),
                lost_outer=stats(
                    [x for x in values if x["inline"]["outer"] and not x["workspace"]["outer"]]
                ),
            )
    return results


def physical_probabilities(units, obs):
    stats = defaultdict(list)
    for u in units:
        for rt in ROUTES:
            for idx, key in enumerate(u[rt]):
                if key not in obs or "p_target" not in obs[key]:
                    continue
                side = (
                    "link"
                    if u["kind"] == "link"
                    else ("outer" if u["outer_before"] != bool(idx) else "inner")
                )
                stats["/".join((ORDERS[idx], u["kind"], rt, side))].append(obs[key]["p_target"])
    return {k: dict(n=len(v), mean=mean(v)) for k, v in stats.items()}


def paired_rows(units, obs):
    logs = layouts()[0]
    flags = eligibility(units, obs)
    result = []
    for u in units:
        name, j, s = u["pilot"], u["entity"], u["slot"]
        q, ans = next(
            (q, a)
            for kind, x, y, q, a in st.questions(logs[name])
            if (kind, x, y) == (u["kind"], j, s)
        )
        row = dict(
            log=name,
            question=q,
            kind=u["kind"],
            slot=s,
            record=logs[name]["record"],
            target=ans,
            outer_before=u["outer_before"],
        )
        if u["kind"] == "composed":
            row["controls"] = flags[name, j, s]
        for rt in ROUTES:
            row[rt] = [obs.get(k) for k in u[rt]]
        result.append(row)
    return result


def reading(cases):
    lines = [
        "# Fact-only matched answers",
        "",
        "Pilot record shown. Reverse **only** the last two lines for the second reply.",
        "Each reply is a separate prompt; EOS is suppressed. Target cases allow two spellings.",
        "I: inline. W: Workspace. Brackets mark length stops or missing observations.",
        "",
    ]
    previous = None
    for c in cases:
        if c["log"] != previous:
            previous = c["log"]
            lines.extend(
                [
                    "## " + previous,
                    "",
                    "```text",
                    c["record"],
                    "```",
                    "",
                    "| Question | Target | Pilot position | I pilot | I reversed | W "
                    "pilot | W reversed |",
                    "|---|---|---|---|---|---|---|",
                ]
            )

        def literal(x):
            if x is None:
                return "[missing]"
            val = (
                json.dumps(x["text"], ensure_ascii=False)
                .replace("|", "&#124;")
                .replace("`", "&#96;")
            )
            return "`" + val + "`" + (" [length]" if x["cap"] else "")

        side = {True: "outer", False: "inner", None: "—"}[c["outer_before"]]
        vals = [c["question"], c["target"], side] + [literal(x) for rt in ROUTES for x in c[rt]]
        lines.append("| " + " | ".join(vals) + " |")
    return ("\n".join(lines) + "\n").encode()


def outputs(units, obs, report):
    details = paired_rows(units, obs)
    squares = decomposition.complete_units(units, obs)
    need(
        len(squares) == 128 and all(row[rt] is not None for row in squares for rt in ROUTES),
        "all margins and first choices for both orders",
    )
    data = report | dict(
        ordinal_squares=decomposition.summaries(squares),
        probability=physical_probabilities(units, obs),
        ordinal_sensitivity=slot_response(units, obs),
    )
    return {
        "READING.md": reading(details),
        "REPORT.json": pilot.pretty(data),
        "SQUARES.jsonl": b"".join(map(encoded, squares)),
        "JOINED.jsonl": b"".join(map(encoded, details)),
    }


def prior_losses(units, obs):
    """Follow baseline direct losses unconditionally, including losses that disappear."""
    logs = layouts()[0]
    slot = {(u["pilot"], u["entity"], u["slot"]): u for u in units if u["kind"] == "direct"}
    result = []
    for (name, j, s), u in slot.items():
        if not u["outer_before"]:
            continue
        old = [obs.get(u[rt][0]) for rt in ROUTES]
        if None in old or not old[0]["bare"] or old[1]["bare"]:
            continue
        other = slot[name, j, 1 - s]
        d = logs[name]
        _, _, _, platform, words = pilot.printed_order(d, j ^ d["links"])
        row = dict(log=name, platform=platform, words=list(words), asked=s + 1, desired=words[s])
        for idx, order in enumerate(ORDERS):
            row[order] = {}
            for rt in ROUTES:
                a, b = (obs.get(x[rt][idx]) for x in (u, other))
                if a is None or b is None or "F" not in a or "F" not in b:
                    row[order][rt] = None
                else:
                    need(a["desired"] == words[s] == b["neighbor"], "follow the same word")
                    row[order][rt] = dict(
                        answers=[x["text"] for x in ((a, b) if s == 0 else (b, a))],
                        target_correct=a["bare"],
                        other_correct=b["bare"],
                        target_inner=bool(idx),
                        target_p=a["p_target"],
                        target_p_other=b["p_neighbor"],
                        F=a["F"],
                        G=a["G"],
                        ties=a["ties"],
                        pattern=pilot.ordinal_result(a, b)
                        if not idx
                        else pilot.ordinal_result(b, a),
                    )
        result.append(row)
    return result


def loss_reading(losses):
    lines = [
        "# Pilot direct losses, followed as a fixed set",
        "",
        "Select where inline answered the outer word correctly and Workspace did not "
        "on the pilot only.",
        "W answers shown in first / second question order. Requested word stays "
        "fixed; it becomes inner after reversal.",
        "P is first-token mass on both spellings of that word in the full vocabulary, in percent.",
        "The two pilot columns ask for its neighbor and for the word itself. F is "
        "best spelling minus best neighbor.",
        "An em dash is unobserved. Reversal responses are never used to choose these rows.",
        "",
        "| Log | Platform words | Wanted | Pilot W | P other (%) | P asked (%) | F | "
        "Top ties | Reversed W | P asked (%) | F |",
        "|---|---|---|---|---:|---:|---:|---:|---|---:|---:|",
    ]

    def answers(d):
        return " / ".join(
            json.dumps(t, ensure_ascii=False).replace("|", "&#124;") for t in d["answers"]
        )

    for case in losses:
        a, b = case["pilot"]["workspace"], case["reversed"]["workspace"]
        fields = [
            case["log"],
            case["platform"] + ": " + ", ".join(case["words"]),
            case["desired"],
            answers(a),
            f"{100 * a['target_p_other']:.6g}",
            f"{100 * a['target_p']:.6g}",
            f"{a['F']:+g}",
            str(a["ties"]),
        ]
        fields += (
            ["—"] * 3 if b is None else [answers(b), f"{100 * b['target_p']:.6g}", f"{b['F']:+g}"]
        )
        lines.append("| " + " | ".join(fields) + " |")
    return ("\n".join(lines) + "\n").encode()


def evidence_files(units, obs, report, baseline):
    losses = prior_losses(units, obs)
    need(
        len(losses) == 22
        and all((r["reversed"][rt] is None) == baseline for rt in ROUTES for r in losses),
        "registered loss cohort and acquisition state",
    )
    files = {"PILOT_LOSSES.md": loss_reading(losses), "PILOT_LOSSES.json": pilot.pretty(losses)}
    audit = decomposition.baseline_losses(units, obs, layouts()[0], score.cells.describe)
    need(audit["all"]["n"] == len(losses), "pilot alias census")
    files["PILOT_ALIASES.json"] = pilot.pretty(audit)
    if not baseline:
        return files | outputs(units, obs, report)
    need(
        report["status"] == "INCOMPLETE"
        and report["missing"] == 640
        and all(report["pairs"][k]["bare"]["paired"] == 0 for k in ("link", "direct", "composed")),
        "never infer the missing half",
    )
    baseline_data = {
        k: report[k]
        for k in (
            "pilot_terminal",
            "planned",
            "observed",
            "missing",
            "vector_observations",
            "status",
            "old_gate",
            "winner",
            "non_regression",
        )
    }
    baseline_data.update(
        fresh_observations=0,
        pairs={k: report["pairs"][k]["bare"] for k in ("link", "direct", "composed")},
        probability=physical_probabilities(units, obs),
        ordinal_sensitivity={
            k: x for k, x in slot_response(units, obs).items() if k.endswith("/pilot")
        },
    )
    return files | {"BASELINE.json": pilot.pretty(baseline_data)}


def save(path, files, check):
    if check:
        need(
            not path.is_symlink()
            and set(path.iterdir()) == {path / name for name in files}
            and all(
                not (path / k).is_symlink() and (path / k).read_bytes() == b
                for k, b in files.items()
            ),
            "analysis replay differs",
        )
    else:
        path.mkdir(mode=0o700, exist_ok=False)
        for name, data in files.items():
            with (path / name).open("xb") as f:
                f.write(data)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("pilot", "out", "tokenizer"):
        p.add_argument("--" + k, type=Path, required=True)
    p.add_argument("--run", type=Path)
    p.add_argument("--terminal")
    p.add_argument("--verify-only", action="store_true")
    p.add_argument("--baseline-only", action="store_true")
    a = p.parse_args()
    need(
        (a.run is None) == (a.terminal is None) == a.baseline_only,
        "provide both new pins or baseline-only",
    )
    units, obs, report = verify_study(a)
    files = evidence_files(units, obs, report, a.baseline_only)
    save(a.out, files, a.verify_only)
    print(
        json.dumps(
            dict(
                status=report["status"],
                direct=report["pairs"]["direct"]["bare"],
                files={k: sha(v) for k, v in files.items()},
            ),
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
