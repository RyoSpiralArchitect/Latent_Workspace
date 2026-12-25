"""Exact same-question prefix contrasts. No forward, labels at inference or retraining."""

import argparse
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_train as prev  # noqa: E402
import read_v27_station_prefix as reader  # noqa: E402
import v27_station_corners as corners  # noqa: E402
import v27_station_prefix_inputs as inputs  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

SOURCE = "d62c72f7ab1751e207962416f83710a3a19eb618"
prefix = inputs.protocol
prior, pilot, native = prev.prior, prev.pilot, prev.native
BITS, ROUTES, METRICS = inputs.BITS, prev.ROUTES, prev.METRICS
SCORES = ("p_target", "p_neighbor", "F", "G")
EDGES = {
    "old": ("00", "11"),
    "fresh": ("10", "01"),
    "D0": ("00", "01"),
    "D1": ("10", "11"),
    "N0": ("00", "10"),
    "N1": ("01", "11"),
}


def effects(y):
    """Track the *original* number order, not the new assigned service."""
    need(set(y) == set(BITS) and all(math.isfinite(x) for x in y.values()), "four observed cells")
    v = {k: y[b] - y[a] for k, (a, b) in EDGES.items()}
    v.update(D=(v["D0"] + v["D1"]) / 2, N=(v["N0"] + v["N1"]) / 2, interaction=v["D1"] - v["D0"])
    need(
        math.isclose(v["D"] + v["N"], v["old"], abs_tol=1e-10)
        and math.isclose(v["D"] - v["N"], v["fresh"], abs_tol=1e-10)
        and math.isclose(v["N1"] - v["N0"], v["interaction"], abs_tol=1e-10),
        "two diagonal identities",
    )
    return v


def category(y):
    """Classify binary correctness, not a latent source."""
    need(set(y) == set(BITS) and all(type(x) is bool for x in y.values()), "binary outcomes")
    if len(set(y.values())) == 1:
        return "all" if y["00"] else "none"
    if y["00"] == y["10"] and y["01"] == y["11"]:
        return "D_only"
    if y["00"] == y["01"] and y["10"] == y["11"]:
        return "N_only"
    return "mixed"


def data(units, labels, obs):
    """Join 512 squares into 256 same-fact, same-question comparisons."""
    logs = prior.layouts()[0]
    paired = defaultdict(dict)
    used = set()
    for u in units:
        key = u["log"], u["entity"], u["slot"], u["fact_flip"]
        rt = u["route"]
        need(
            rt in ROUTES and rt not in paired[key] and set(u["keys"]) == set(BITS),
            "one route per square",
        )
        block = {}
        for raw, k in u["keys"].items():
            bit = inputs.position(raw, u["train_first_before"])
            need(
                k not in used
                and k in obs
                and labels[k]["route"] == rt
                and labels[k]["kind"] == "direct"
                and obs[k]["desired"] == labels[k]["answer"] == u["target"],
                "key identity",
            )
            used.add(k)
            block[bit] = obs[k]
        paired[key][rt] = (u, block)
    need(
        len(paired) == 256 and len(used) == 2048 and used == labels.keys() == obs.keys(),
        "complete observed union required",
    )
    result = []
    for (log, j, s, f), d in paired.items():
        need(d.keys() == set(ROUTES), "both views")
        u = d["inline"][0]
        need(
            all(v == d["workspace"][0][k] for k, v in u.items() if k not in ("route", "keys")),
            "paired labels",
        )
        rec = logs[log]
        q = next(q for k, x, y, q, a in inputs.st.questions(rec) if (k, x, y) == ("direct", j, s))
        words = rec["cells"]
        i = j ^ rec["tags"]
        desc = prior.score.cells.describe(
            words[i][s], words[i][1 - s], words[1 - i][s], words[1 - i][1 - s]
        )
        need(desc["words"]["T"] == u["target"], "printed target")
        result.append(
            dict(
                log=log,
                frame=rec["group"],
                entity=j,
                slot=s,
                site=u["site"],
                fact_flip=f,
                original_first=u["train_first_before"],
                question=q,
                platform=q[-2],
                target=u["target"],
                shape=desc["shape"],
                sources=desc["sources"],
                words=desc["words"],
                distinct=len(set(desc["words"].values())),
                **{rt: d[rt][1] for rt in ROUTES},
            )
        )
    return result


def values(row, rt, m):
    return {b: row[rt][b][m] for b in BITS}


def binary(rows, rt, m):
    y = [values(r, rt, m) for r in rows]
    return dict(
        n=len(y),
        correct={b: sum(z[b] for z in y) for b in BITS},
        edges={
            e: pilot.transitions([(r[rt][a], r[rt][b]) for r in rows], m)
            for e, (a, b) in EDGES.items()
        },
        patterns=Counter("".join(str(int(x[b])) for b in BITS) for x in y),
        category=Counter(category(z) for z in y),
    )


def aggregate(rows, m):
    need(rows, "no empty aggregate")
    cols = {}
    for rt in ROUTES:
        y = [values(r, rt, m) for r in rows]
        e = [effects(z) for z in y]
        cols[rt] = dict(
            cells={k: mean(x[k] for x in y) for k in BITS},
            effects={k: mean(x[k] for x in e) for k in e[0]},
        )
    diff = [
        effects({bit: r["workspace"][bit][m] - r["inline"][bit][m] for bit in BITS}) for r in rows
    ]
    cols["workspace_minus_inline"] = {m: pilot.signs([x[m] for x in diff]) for m in diff[0]}
    return cols


def slot_pair(rows, rt):
    """For a given prefix, keep both ordinals on one physical platform."""
    lookup = defaultdict(dict)
    for r in rows:
        k = r["log"], r["entity"], r["fact_flip"]
        need(r["slot"] not in lookup[k], "duplicate question")
        lookup[k][r["slot"]] = r
    result = {}
    for top in "01":
        which = [x for x in lookup.values() if x[0]["site"][0] == top]
        need(
            len(which) == 64 and all(len(x) == 2 and x[1]["site"] == top + "1" for x in which),
            "fixed platform pairs",
        )
        per = {}
        for b in BITS:
            pairs = [(x[0][rt][b], x[1][rt][b]) for x in which]
            scores = {}
            for field in ("F", "G"):
                stats = [corners.split(p, q, field) for p, q in pairs]
                scores[field] = {k: pilot.signs([r[k] for r in stats]) for k in stats[0]}
            per[b] = dict(
                n=len(pairs),
                both=sum(p["bare"] and q["bare"] for p, q in pairs),
                repeat_second=sum(
                    q["bare"] and not p["cap"] and p["text"].lower() == q["desired"]
                    for p, q in pairs
                ),
                repeat_first=sum(
                    p["bare"] and not q["cap"] and q["text"].lower() == p["desired"]
                    for p, q in pairs
                ),
                **scores,
            )
        result[top] = per
    return result


def stability(rows, rt):
    """Never count one successful answer as a preserved platform."""
    log = prior.layouts()[0]
    by = {(x["log"], x["entity"], x["slot"], x["fact_flip"]): x[rt] for x in rows}
    need(len(by) == 256, "full grid")

    def word(name, j, s, positions=BITS):
        return [by[name, j, s, f][b] for f in (0, 1) for b in positions]

    def success(cases):
        return {m: sum(all(x[m] for x in c) for c in cases) for m in METRICS}

    out = {}
    for label, bits in (("old", ("00", "11")), ("fresh", ("10", "01")), ("all", BITS)):
        q = [word(name, j, s, bits) for name in log for j, s in prior.score.SLOTS]
        lines = [word(name, j, 0, bits) + word(name, j, 1, bits) for name in log for j in (0, 1)]
        changed = []
        stable = []
        other = []
        for name, r in log.items():
            if r["after"]:
                continue
            alt = inputs.st.twin(name, "after")
            for j, s in prior.score.SLOTS:
                a, b = word(name, j, s, bits), word(alt, j, s, bits)
                is_target = j == r["tags"] and s == r["changed_slot"]
                need((a[0]["desired"] != b[0]["desired"]) == is_target, "exactly one edit")
                (changed if is_target else stable).append(a + b)
                if not is_target and j == r["tags"]:
                    other.append(a + b)
        need(len(changed) == len(other) == 16 and len(stable) == 48, "edit and bystander counts")
        out[label] = {
            k: dict(n=len(v), **success(v))
            for k, v in (
                ("question", q),
                ("line", lines),
                ("edited", changed),
                ("stable", stable),
                ("same_platform_other_slot", other),
            )
        }
    return out


def strata(rows):
    groups = defaultdict(list)
    for r in rows:
        site = r["site"]
        groups["all"].append(r)
        groups[site].append(r)
        for tag in (
            "id" + str(r["frame"]),
            "distinct" + str(r["distinct"]),
            "pilot_first" if r["original_first"] else "pilot_second",
            "shape_" + r["shape"],
        ):
            groups[site + "/" + tag].append(r)
        if all(x["ties"] == 1 for rt in ROUTES for x in r[rt].values()):
            groups[site + "/joint_untied"].append(r)
        if r["workspace"]["00"]["bare"] and not r["workspace"]["11"]["bare"]:
            groups[site + "/old_W_loss"].append(r)
    return groups


def summarize(rows):
    groups = strata(rows)
    counters = {}
    effects_by_site = {}
    for tag, group in groups.items():
        counters[tag] = {rt: {m: binary(group, rt, m) for m in METRICS} for rt in ROUTES}
        if "/" not in tag or tag == "00/old_W_loss":
            effects_by_site[tag] = {m: aggregate(group, m) for m in (*METRICS, *SCORES)}
    return dict(
        n=len(rows),
        cells=counters,
        contrasts=effects_by_site,
        ordinal={rt: slot_pair(rows, rt) for rt in ROUTES},
        stable={rt: stability(rows, rt) for rt in ROUTES},
    )


def verify_baseline(rows):
    """Selectors fixed by the previous report, never by a fresh cell."""
    groups = strata(rows)
    base = json.loads((inputs.panel.NEW / "CORNERS.json").read_bytes())
    for rt in ROUTES:
        for site in BITS:
            old = base["corners"][f"direct/{rt}/{site}"]
            pairs = [(x[rt]["00"], x[rt]["11"]) for x in groups[site]]
            need(corners.summary(pairs) == old, "previous diagonal replay")
    fixed = {(r["key0"], r["key1"]) for r in base["selected_upper_first"]}
    chosen = {
        (r["workspace"]["00"]["key"], r["workspace"]["11"]["key"]) for r in groups["00/old_W_loss"]
    }
    need(fixed == chosen and len(fixed) == 24, "frozen loss cohort")


def prefix_session(root, terminal, tok):
    protocol, source, prompts = prefix, SOURCE, root / "proposal/prompts"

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
            completed=prefix.COUNT,
            **protocol.lineage(),
        )
        and start["source"] == source
        and start["policy"] == prev.fresh.pilot.POLICY
        and start["window"] == sha((root / "admit.json").read_bytes())
        and start["no_retry"]
        and start["cut"] == 4,
        "receipt identity",
    )
    rows = native.shared.rows(data / "PULSES.jsonl")
    phases, replayed = reader.replay_prefix(protocol.parent(prompts, tok), rows, tok)
    report = read("replay/READBACK.json")
    need(
        report["source"] == source
        and report["terminal"] == terminal
        and report["forwards"] == len(phases)
        and all(report[k] == v for k, v in replayed.items())
        and replayed["first_dtypes"] == {"torch.bfloat16": prefix.COUNT}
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


def old_observations(a):
    files = prev.verify(
        SimpleNamespace(
            pilot=a.pilot, fact=a.fact, run=a.train, tokenizer=a.tokenizer, terminal=prefix.PRIOR
        )
    )
    pins = json.loads((inputs.panel.NEW / "EVIDENCE.json").read_bytes())["private_analysis"]
    need({k: sha(v) for k, v in files.items()} == pins, "replay every previous analysis file")
    rows = [json.loads(x) for x in files["JOINED.jsonl"].splitlines()]
    obs = prior.score.index(
        x for d in rows if d["kind"] == "direct" for rt in ROUTES for x in d[rt]
    )
    return obs, json.loads(files["REPORT.json"])["contract"]


def analyze(a):
    tok = inputs.st.tokenizer(a.tokenizer)
    squares, labels, tasks = inputs.squares(a.tokenizer)
    obs, contract = old_observations(a)
    need(obs.keys() == labels.keys() - tasks.keys() and len(obs) == 1024, "exact old direct half")
    current, meta = prefix_session(a.run, a.terminal, tok)
    need(
        meta == contract and {r["key"] for r in current} == tasks.keys(),
        "same graph and exact complement",
    )
    by_route = {rt: [k for k in tasks if tasks[k]["route"] == rt] for rt in ROUTES}
    new = prior.ledger(
        [by_route], labels, [native.answer(r) for r in current], tok, prior.score.index(current)
    )
    obs.update(new)
    rows = data(squares, labels, obs)
    verify_baseline(rows)
    summary = summarize(rows)
    summary.update(
        source=SOURCE,
        terminal=a.terminal,
        contract=contract,
        planned=2048,
        reused=1024,
        observed=len(obs),
        new=len(new),
        missing=0,
        updates=0,
        status="PREFIX01_COMPLETE_ORIGINAL_ONLY_DEVELOPMENT",
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )
    return {"REPORT.json": pilot.pretty(summary), "JOINED.jsonl": b"".join(map(encoded, rows))}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("pilot", "fact", "train", "run", "tokenizer", "out"):
        p.add_argument("--" + name, required=True, type=Path)
    p.add_argument("--terminal", required=True)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    files = analyze(a)
    prior.save(a.out, files, a.verify_only)
    print(json.dumps({k: sha(blob) for k, blob in files.items()}, sort_keys=True))
