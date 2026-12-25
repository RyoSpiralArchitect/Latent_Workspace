"""Rebuild the Station-02 cue and corner diagnostics from compact first-step metrics.

The position analysis is descriptive. The upper-first concentration, selected losses
and adjacent-ID hypotheses are post hoc. This is not a new pass threshold.
"""

import argparse
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).resolve().parent))
import report_v27_station_train as pub  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

JOINED = "5ca18fde79e6d17668b1365b2365401cb666b3c9649b8adfd81e59bf116b1460"
ROUTES = pub.ROUTES
study = pub.study
header = (
    "key",
    "top_id",
    "ties",
    "canonical",
    "alternate",
    "p_target",
    "neighbor",
    "p_neighbor",
    "F",
    "G",
)


def project(analysis):
    """Keep only the word-pair and top metadata; not a substitute for raw replays."""
    blob = (analysis / "JOINED.jsonl").read_bytes()
    need(sha(blob) == JOINED, "joined input hash")
    rows = {}
    for line in blob.splitlines():
        item = json.loads(line)
        for rt in ROUTES:
            for ans in item[rt]:
                key = ans["key"]
                need(key not in rows, "one row per key")
                rows[key] = {k: ans[k] for k in header if k in ans}
    return b"".join(encoded(rows[k]) for k in sorted(rows))


def sort_pair(row, upper):
    """Align the relevant train's first/second position with the printed fact fixed."""
    f = int(row["upper_before"] != upper)
    return (f, f + 2) if row["train_first_before"] else (f + 2, f)


def split(first, second, m):
    """Signed difference in favor of word 2 under each request is (-first, second)."""
    need(
        first["desired"] == second["neighbor"] and first["neighbor"] == second["desired"],
        "sibling ordinals",
    )
    a, b = first[m], second[m]
    bias = (b - a) / 2
    cue = (a + b) / 2
    need(math.isclose(cue - abs(bias), min(a, b), abs_tol=1e-10), "worst pair")
    return dict(bias=bias, cue=cue, weakest=min(a, b))


def summary(samples):
    n = len(samples)
    need(n > 0, "nonempty line set")
    fields = ("first", "bare", "literal", "cap")
    earlier, later = zip(*samples, strict=True)
    out = dict(n=n, **{k: [sum(x[k] for x in side) for side in (earlier, later)] for k in fields})
    for k in ("p_target", "p_neighbor", "F", "G"):
        out[k] = [mean(x[k] for x in side) for side in (earlier, later)]
    out.update(
        gain=sum(not a["bare"] and b["bare"] for a, b in samples),
        loss=sum(a["bare"] and not b["bare"] for a, b in samples),
        both_wrong=sum(not a["bare"] and not b["bare"] for a, b in samples),
        both_neighbor=sum(
            all(not v["cap"] and v["text"].lower() == v["neighbor"] for v in (a, b))
            for a, b in samples
        ),
        loss_neighbor=sum(
            a["bare"] and not b["cap"] and b["text"].lower() == b["neighbor"] for a, b in samples
        ),
        top_tie_either=sum(max(a["ties"], b["ties"]) > 1 for a, b in samples),
        loss_untied=sum(
            a["bare"] and not b["bare"] and max(a["ties"], b["ties"]) == 1 for a, b in samples
        ),
    )
    return out


def contrasts(samples, metric):
    """Paired on a physical platform and row, not with a different log or ID family."""
    values = [[split(x, y, metric) for x, y in zip(*pair, strict=True)] for pair in samples]
    left, right = zip(*values, strict=True)
    return dict(
        n=len(values),
        **{
            k: [mean(x[k] for x in side) for side in (left, right)]
            for k in ("bias", "cue", "weakest")
        },
        cue_positive=[sum(x["cue"] > 0 for x in side) for side in (left, right)],
        positive_both=sum(min(a["cue"], b["cue"]) > 0 for a, b in values),
        bias_up=sum(b["bias"] > a["bias"] for a, b in values),
        cue_down=sum(b["cue"] < a["cue"] for a, b in values),
        both_shifts=sum(b["cue"] < a["cue"] and b["bias"] > a["bias"] for a, b in values),
        both_bare=[sum(x[i]["bare"] and y[i]["bare"] for x, y in samples) for i in (0, 1)],
        repeat_second=[
            sum(
                not x[i]["cap"] and x[i]["text"].lower() == y[i]["desired"] and y[i]["bare"]
                for x, y in samples
            )
            for i in (0, 1)
        ],
    )


def aligned(units, obs):
    groups = defaultdict(list)
    by_pair = defaultdict(list)
    lookup = {(u["kind"], u["pilot"], u["entity"], u["slot"]): u for u in units}
    logs = pub.prior.layouts()[0]
    losses = []
    for u in units:
        k = u["kind"]
        if k == "link" or u["slot"] != 0:
            continue
        other = lookup[k, u["pilot"], u["entity"], 1]
        record = logs[u["pilot"]]
        unique = len({w for line in record["cells"] for w in line})
        for row, upper in enumerate((True, False)):
            f, s = sort_pair(u, upper)
            need((f, s) == sort_pair(other, upper), "line match")
            service = [obs[u["workspace"][i]] for i in (f, s)]
            selected = k == "direct" and upper and service[0]["bare"] and not service[1]["bare"]
            if selected:
                losses.append(
                    dict(
                        log=u["pilot"],
                        entity=u["entity"],
                        id_set=u["id_set"],
                        distinct=unique,
                        before=study.CELLS[f],
                        after=study.CELLS[s],
                        key0=service[0]["key"],
                        key1=service[1]["key"],
                    )
                )
            for rt in ROUTES:
                pair = [[obs[q[rt][i]] for i in (f, s)] for q in (u, other)]
                by_pair[f"{k}/{rt}/row{row}"].append(pair)
                if selected:
                    by_pair[f"selected/{rt}"].append(pair)
                for slot, both in enumerate(pair):
                    key = f"{k}/{rt}/{row}{slot}"
                    groups[key].append(both)
                    if k == "direct" and upper and slot == 0:
                        for sub in (
                            f"id{u['id_set']}",
                            f"unique{unique}",
                            study.CELLS[f] + study.CELLS[s],
                        ):
                            groups[key + "/" + sub].append(both)
    table = {name: summary(pairs) for name, pairs in groups.items()}
    pairs = {k: {m: contrasts(rows, m) for m in ("F", "G")} for k, rows in by_pair.items()}
    fact = {}
    for orient in ("AB", "CD", "first", "second"):
        items = study.fact_slice(units, orient)
        tab = pub.prior.pair_table(items, obs)
        fact[orient] = {
            k: {m: v[m] for m in ("F", "G", "p_target", "p_neighbor")}
            for k, v in tab.items()
            if k in ("direct", "composed")
            or "/id" in k
            and k.count("/") == 1
            and not k.startswith("link")
        }
    squares = [
        pub.prior.decomposition.complete_units(study.fact_slice(units, z), obs)
        for z in ("AB", "CD")
    ]
    return dict(
        corners=table,
        ordinal=pairs,
        selected_upper_first=losses,
        cues=study.cue_summary(*squares),
        fact=fact,
    )


def from_metrics(tokenizer, root, payload):
    units, labels, delta = pub.panel.load_panel(tokenizer)
    replies = {}
    for src, pin in (
        (pub.prior.PRIOR, pub.prior.flip.PIN),
        (pub.panel.HERE, pub.panel.FACT_ANSWERS),
        (root, pub.TRAIN_ANSWERS),
    ):
        raw = (src / "REPLIES.jsonl").read_bytes()
        need(sha(raw) == pin, "literal answers")
        replies.update(pub.index(raw))
    tok = pub.panel.st.tokenizer(tokenizer)
    scores = pub.index(payload)
    need(scores.keys() == labels.keys() == replies.keys() and len(delta) == 1280, "all keys")
    obs = pub.prior.ledger(units, labels, list(replies.values()), tok)
    lab = {(v["route"], *pub.prior.score.at(v)): key for key, v in labels.items()}
    for k, x in obs.items():
        y = scores[k]
        item = labels[k]
        need(
            y["top_id"] == x["first_id"]
            and type(y["ties"]) is int
            and 1 <= y["ties"] <= 32768
            and 0 < y["p_target"] <= 1,
            "top identity",
        )
        x.update(y)
        if item["kind"] == "link":
            need(set(y) == set(header[:6]), "no invented link neighbor")
            continue
        rec, kind, entity, slot = pub.prior.score.at(item)
        neighbor = labels[lab[item["route"], rec, kind, entity, 1 - slot]]
        need(
            set(y) == set(header)
            and y["neighbor"] == neighbor["answer"]
            and 0 < y["p_neighbor"] <= 1
            and y["p_target"] + y["p_neighbor"] <= 1 + 1e-12
            and math.isclose(math.log(y["p_target"] / y["p_neighbor"]), y["G"], abs_tol=1e-10)
            and abs(y["G"] - y["F"]) <= math.log(2) + 1e-10,
            "neighbor identity and pooled log-odds",
        )
    return pub.pilot.pretty(aligned(units, obs))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--analysis", type=Path)
    p.add_argument("--results", type=Path, default=pub.HERE)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    need(a.verify_only or a.analysis is not None, "export requires the private native ledger")
    name = "FIRST_METRICS.jsonl"
    data = project(a.analysis) if a.analysis else (a.results / name).read_bytes()
    products = {name: data, "CORNERS.json": from_metrics(a.tokenizer, a.results, data)}
    for k, blob in products.items():
        path = a.results / k
        if not a.verify_only:
            with path.open("xb") as f:
                f.write(blob)
        need(path.read_bytes() == blob, "corner drift")
    print(json.dumps({k: sha(v) for k, v in products.items()}, sort_keys=True))
