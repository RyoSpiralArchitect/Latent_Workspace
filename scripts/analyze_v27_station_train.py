"""Offline only: complete the Station-02 factorial without reissuing a single prompt."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_fact as prior  # noqa: E402
import read_v27_station_train as reader  # noqa: E402
import run_v27_station_train as train  # noqa: E402
import v27_station_train_flip as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

SOURCE = "549880e15321a2c016e1eac5eab5b4fc40a6ec1a"
ROUTES, METRICS = prior.ROUTES, prior.pilot.METRICS
native, fresh, pilot = prior.native, prior.fresh, prior.pilot
CELLS = "ABCD"
KINDS = ("link", "direct", "composed")


def at(u, a, b):
    """Select two keys per route; do not derive physical order from execution time."""
    return dict(u, **{rt: [u[rt][a], u[rt][b]] for rt in ROUTES})


def fact_slice(units, orientation):
    result = []
    for u in units:
        if orientation in ("AB", "CD"):
            start = 0 if orientation == "AB" else 2
        else:
            need(orientation in ("first", "second"), "train position")
            start = 0 if u["train_first_before"] == (orientation == "first") else 2
        result.append(at(u, start, start + 1))
    return result


def train_pair(u, f):
    """Same fact lines; second minus first position of the associated service."""
    need(f in (0, 1), "fact order")
    a, b = (f, f + 2) if u["train_first_before"] else (f + 2, f)
    # The generic contrast reverses on outer_before=False. Already oriented here.
    return dict(at(u, a, b), outer_before=None)


def flags_of(u, flags):
    return flags[u["pilot"], u["entity"], u["slot"]]


def train_groups(units, obs):
    """Train-only perturbations, oriented physically; keep chronology as a stratum."""
    groups = defaultdict(list)
    controls = prior.eligibility(units, obs)
    for u in units:
        kind = u["kind"]
        for f in (0, 1):
            pair = train_pair(u, f)
            tags = [
                "all",
                "AC" if f == 0 else "BD",
                f"id{u['id_set']}",
                "first_before" if u["train_first_before"] else "second_before",
            ]
            if kind != "link":
                site = "outer" if u["outer_before"] != bool(f) else "inner"
                row = int(u["upper_before"] == bool(f))
                tags.extend([site, f"row{row}/slot{u['slot']}", f"{site}/id{u['id_set']}"])
                if kind == "composed":
                    tags.append(flags_of(u, controls))
            for tag in tags:
                groups[f"{kind}/{tag}"].append(pair)
    return groups


def train_tables(units, obs):
    groups = train_groups(units, obs)
    result = {}
    for name, group in groups.items():
        fields = ["p_target"] if name.startswith("link/") else ["p_target", "p_neighbor", "F", "G"]
        data = {m: prior.flip.contrast(group, obs, m) for m in METRICS}
        for field in fields:
            data[field] = prior.paired_continuous(group, obs, field)
        data["surface"] = {}
        for rt in ROUTES:
            pairs = [(obs[u[rt][0]], obs[u[rt][1]]) for u in group]
            data["surface"][rt] = dict(
                **pilot.transitions(pairs, "bare"),
                changed_first_id=sum(a["first_id"] != b["first_id"] for a, b in pairs),
                changed_first_correctness=sum(a["first"] != b["first"] for a, b in pairs),
                abs_probability=pilot.signs([abs(a["p_target"] - b["p_target"]) for a, b in pairs]),
            )
        result[name] = data
    return result


def square_profile(bits):
    """Two diagonals vs all four; distinguish a hidden failure from no joint success."""
    need(len(bits) == 4 and all(type(x) is bool for x in bits), "complete binary square")
    a, b, c, d = bits
    return dict(
        all_four=all(bits),
        AD=a and d,
        BC=b and c,
        AD_hidden=a and d and not (b and c),
        BC_hidden=b and c and not (a and d),
        fact_sensitive=(a != b or c != d),
        train_sensitive=(a != c or b != d),
        only_fact=(a != b and a == c and b == d),
        only_train=(a != c and a == b and c == d),
        both_axes=(a != b or c != d) and (a != c or b != d),
        none=not any(bits),
    )


def robust(items, obs):
    """items are tuples of one or several questions; all must pass within a layout."""
    result = {"n": len(items)}
    for rt in ROUTES:
        result[rt] = {}
        for m in METRICS:
            patterns = Counter()
            totals = Counter()
            for group in items:
                bits = [all(obs[u[rt][i]][m] for u in group) for i in range(4)]
                patterns["".join(str(int(x)) for x in bits)] += 1
                totals.update(square_profile(bits))
            need(
                sum(totals[k] for k in ("all_four", "only_fact", "only_train", "both_axes", "none"))
                == len(items),
                "square partition",
            )
            result[rt][m] = dict(patterns=patterns, **totals)
    return result


def lines(units, obs):
    """All eight answers for a platform (two slots times four presentations)."""
    flags = prior.eligibility(units, obs)
    out = {}
    for kind in KINDS:
        subset = [u for u in units if u["kind"] == kind]
        out[kind] = robust([(u,) for u in subset], obs)
        if kind == "link":
            continue
        blocks = defaultdict(list)
        for u in subset:
            blocks[u["pilot"], u["entity"]].append(u)
        need(
            len(blocks) == 64
            and all({u["slot"] for u in b} == {0, 1} and len(b) == 2 for b in blocks.values()),
            "line census",
        )
        out[kind + "/lines"] = robust(list(blocks.values()), obs)
        if kind == "composed":
            for tag in ("matched", "outside", "unknown"):
                out[kind + "/" + tag] = robust(
                    [(u,) for u in subset if flags_of(u, flags) == tag], obs
                )
    return out


def fact_tables(units, obs, which):
    subset = fact_slice(units, which)
    squares = prior.decomposition.complete_units(subset, obs)
    need(
        len(squares) == 128 and all(r[rt] is not None for r in squares for rt in ROUTES),
        "all 128 ordinal squares",
    )
    return dict(
        pairs=prior.pair_table(subset, obs),
        physical=prior.physical_tables(subset, obs),
        ordinal_patterns=prior.response_patterns(subset, obs),
        route_transitions=prior.transitions(subset, obs),
        ordinal_squares=prior.decomposition.summaries(squares),
        probability=prior.physical_probabilities(subset, obs),
        ordinal_sensitivity=prior.slot_response(subset, obs),
    ), squares


def cue_summary(earlier, later):
    """Cue present at each row, pooled separately, is weaker than full readout."""
    summary = {}
    for kind in ("direct", "composed"):
        ab = [r for r in earlier if r["kind"] == kind]
        cd = [r for r in later if r["kind"] == kind]
        out = {}
        for rt in ROUTES:
            count = Counter()
            for x, y in zip(ab, cd, strict=True):
                need((x["log"], x["entity"]) == (y["log"], y["entity"]), "same line")
                r, s = x[rt], y[rt]

                def positive(pair, m):
                    return pair[m]["cue"] > abs(pair[m]["interaction"])

                for axis, h in (("AB", r), ("CD", s)):
                    count[axis + "_cue_both"] += all(positive(h, m) for m in ("F", "G"))
                    count[axis + "_bare"] += h["all_bare"]
                cue = all(positive(h, m) for h in (r, s) for m in ("F", "G"))
                bare = r["all_bare"] and s["all_bare"]
                top = r["all_first"] and s["all_first"]
                count["cue"] += cue
                count["cue_without_bare"] += cue and not bare
                count["cue_without_first"] += cue and not top
                count["bare"] += bare
                count["first"] += top
                count["bare_without_cue"] += bare and not cue
                for m in ("F", "G"):
                    count[m + "_cue"] += positive(r, m) and positive(s, m)
                    count[m + "_strict"] += min(r[m]["worst"], s[m]["worst"]) > 0
                count["n"] += 1
            out[rt] = count
        summary[kind] = out
    return summary


def validate_union(units, labels, obs):
    all_keys = [k for u in units for rt in ROUTES for k in u[rt]]
    need(
        len(all_keys) == len(set(all_keys)) == 2560
        and set(all_keys) == obs.keys() == labels.keys()
        and Counter(u["kind"] for u in units) == dict(direct=128, composed=128, link=64),
        "full, non-overlapping four-presentation union only",
    )
    for u in units:
        keys = u["inline"] + u["workspace"]
        need(
            len(u["inline"]) == len(u["workspace"]) == 4
            and len({obs[k]["desired"] for k in keys}) == 1,
            "target continuity",
        )
        for rt in ROUTES:
            for key in u[rt]:
                need(
                    labels[key]["route"] == rt
                    and obs[key]["key"] == key
                    and labels[key]["answer"] == obs[key]["desired"]
                    and obs[key]["first_id"] == obs[key]["top_id"],
                    "same native decision",
                )


def evidence(units, labels, obs, tok, meta):
    validate_union(units, labels, obs)
    all_rows = [native.answer(obs[k]) for k in sorted(obs)]
    registered = panel.orders.evaluate(labels, all_rows, tok)
    four = lines(units, obs)
    fact, boxes = {}, {}
    for side in ("AB", "CD", "first", "second"):
        fact[side], boxes[side] = fact_tables(units, obs, side)
    train_data = train_tables(units, obs)
    cues = cue_summary(boxes["AB"], boxes["CD"])
    for rt in ROUTES:
        for m in METRICS:
            reg = registered["routes"][rt]
            need(
                reg["correct_all_four"][m] == four["composed"][rt][m]["all_four"]
                and reg["pairs"]["train_order"][m]
                == train_data["composed/all"][m]["by_route"][rt].get("11", 0)
                and reg["pairs"]["fact_order"][m]
                == sum(
                    fact[s]["pairs"]["composed"][m]["by_route"][rt].get("11", 0)
                    for s in ("AB", "CD")
                ),
                "registered pairs and layout masks reconcile",
            )
        for kind in ("direct", "composed"):
            for m in ("bare", "first"):
                need(
                    four[kind + "/lines"][rt][m]["all_four"] == cues[kind][rt][m],
                    "line reconciliation",
                )
    report = dict(
        meta,
        planned=len(labels),
        observed=len(obs),
        missing=0,
        updates=0,
        status="COMPLETE_ORIGINAL_ONLY_EXPOSED_DESCRIPTIVE",
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        order=registered,
        robust=four,
        cues=cues,
        train=train_data,
    )
    details = prior.paired_rows(units, obs)
    for row, u in zip(details, units, strict=True):
        row.update({k: u[k] for k in ("entity", "id_set", "train_first_before", "upper_before")})
    return {
        "REPORT.json": pilot.pretty(report),
        "JOINED.jsonl": b"".join(map(encoded, details)),
        "REPLIES.jsonl": b"".join(map(encoded, all_rows)),
        "SQUARES.json": pilot.pretty({k: boxes[k] for k in ("AB", "CD")}),
        **{f"FACT_{k.upper()}.json": pilot.pretty(d) for k, d in fact.items()},
    }


def train_session(root, terminal, tok):
    protocol, source, prompts = train, SOURCE, root / "proposal/prompts"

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
            completed=train.COUNT,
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
    phases, replayed = reader.replay_train(protocol.parent(prompts, tok), rows, tok)
    report = read("replay/READBACK.json")
    need(
        report["source"] == source
        and report["terminal"] == terminal
        and report["forwards"] == len(phases)
        and all(report[k] == v for k, v in replayed.items())
        and replayed["first_dtypes"] == {"torch.bfloat16": train.COUNT}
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


def verify(a):
    tok = panel.st.tokenizer(a.tokenizer)
    orig, obs, report = prior.verify_study(
        SimpleNamespace(
            pilot=a.pilot,
            run=a.fact,
            baseline_only=False,
            terminal=panel.FACT_END,
            tokenizer=a.tokenizer,
        )
    )
    units, labels, delta = panel.load_panel(a.tokenizer)
    manifest = json.loads(train.PLAN.read_bytes())
    need(
        sha(panel.st.pack(delta)) == train.PROMPTS
        and sha(b"".join(map(encoded, units))) == manifest["matches"]
        and sha(
            (a.pilot / "replay/REPLIES.jsonl").read_bytes()
            + (a.fact / "replay/REPLIES.jsonl").read_bytes()
        )
        == manifest["previous_replies"]
        and obs.keys() == labels.keys() - delta.keys()
        and all(
            all(x[k] == y[k] for k in x) for x, y in zip(orig, fact_slice(units, "AB"), strict=True)
        ),
        "sealed prior observations, order, answers and delta",
    )
    rows, contract = train_session(a.run, a.terminal, tok)
    need(
        contract == report["contract"]
        and a.terminal not in (panel.FACT_END, pilot.TERMINAL)
        and {r["key"] for r in rows} == delta.keys(),
        "cross-session parity and exact complement",
    )
    obs.update(
        prior.ledger(units, labels, [native.answer(r) for r in rows], tok, prior.score.index(rows))
    )
    meta = dict(
        source=SOURCE,
        terminal=a.terminal,
        fact_terminal=panel.FACT_END,
        pilot_terminal=pilot.TERMINAL,
        contract=contract,
    )
    files = evidence(units, labels, obs, tok, meta)
    baseline = json.loads(files["FACT_AB.json"])
    need(
        all(
            baseline[k] == json.loads(pilot.pretty(report[k]))
            for k in ("pairs", "physical", "ordinal_patterns", "route_transitions")
        ),
        "unchanged AB counters",
    )
    return files


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("pilot", "fact", "run", "tokenizer", "out"):
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--terminal", required=True)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    files = verify(a)
    prior.save(a.out, files, a.verify_only)
    print(json.dumps({k: sha(v) for k, v in files.items()}, sort_keys=True))
