"""Secondary, descriptive only: a printed-line by requested-ordinal square.

Each margin h is second word minus first word, not always target minus
neighbor. q=+1 requests the second word. z=+1 prints the platform first
(so its second word is physically inner). The two orders are separate
sessions. The constant term need not be lexical, and none locate a circuit.
"""

import math
from collections import Counter, defaultdict
from statistics import mean, median

from run_v27_binding_calibration import need

ROUTES = ("inline", "workspace")
SIGNS = (-1, 1)


def square(h):
    """Do not estimate four components from two observations or several unrelated lines."""
    need(
        set(h) == {(z, q) for z in SIGNS for q in SIGNS} and all(map(math.isfinite, h.values())),
        "four finite signed margins",
    )
    a = mean(h.values())
    b = mean(z * v for (z, q), v in h.items())
    c = mean(q * v for (z, q), v in h.items())
    j = mean(z * q * v for (z, q), v in h.items())
    need(
        all(
            math.isclose(a + z * b + q * c + z * q * j, v, abs_tol=1e-10) for (z, q), v in h.items()
        ),
        "reconstruct each margin",
    )
    tight = min(q * v for (z, q), v in h.items())
    need(
        math.isclose(min(c + z * j - abs(a + z * b) for z in SIGNS), tight, abs_tol=1e-10),
        "both ordinals at both rows",
    )
    return dict(fixed_second=a, inner=b, cue=c, interaction=j, worst=tight)


def distribution(values):
    if not values:
        return dict(n=0, mean=None, median=None, minimum=None, maximum=None)
    return dict(
        n=len(values),
        mean=mean(values),
        median=median(values),
        minimum=min(values),
        maximum=max(values),
        positive=sum(x > 0 for x in values),
        negative=sum(x < 0 for x in values),
        zero=sum(x == 0 for x in values),
    )


def complete_units(units, obs):
    pairs = defaultdict(dict)
    for u in units:
        if u["kind"] == "link":
            continue
        k = u["kind"], u["pilot"], u["entity"]
        need(u["slot"] not in pairs[k], "unique ordinal")
        pairs[k][u["slot"]] = u
    result = []
    for (kind, name, j), both in pairs.items():
        need(
            len(both) == 2 and both[0]["outer_before"] != both[1]["outer_before"], "opposite sides"
        )
        row = dict(
            kind=kind,
            log=name,
            entity=j,
            id_set=both[0]["id_set"],
            upper_before=both[0]["outer_before"],
        )
        for rt in ROUTES:
            data = {}
            for slot, u in sorted(both.items()):
                for i, key in enumerate(u[rt]):
                    record = obs.get(key)
                    if record is None or not {"F", "G"} <= record.keys():
                        continue
                    z = 1 if row["upper_before"] != bool(i) else -1
                    q = 2 * slot - 1
                    data[z, q] = record
            row[rt] = None
            if len(data) != 4:
                continue
            need(
                all(
                    v["desired"] == data[-z, q]["desired"] == data[z, -q]["neighbor"]
                    for (z, q), v in data.items()
                ),
                "same two words",
            )
            row[rt] = {
                m: square({(z, q): q * v[m] for (z, q), v in data.items()}) for m in ("F", "G")
            }
            row[rt]["all_bare"] = all(v["bare"] for v in data.values())
            row[rt]["all_first"] = all(v["first"] for v in data.values())
        result.append(row)
    return result


def summaries(squares):
    out = {}
    for kind in ("direct", "composed"):
        selected = [x for x in squares if x["kind"] == kind]
        ready = [x for x in selected if all(x[k] is not None for k in ROUTES)]
        result = dict(planned=len(selected), paired=len(ready), missing=len(selected) - len(ready))
        for rt in ROUTES:
            result[rt] = {}
            if ready:
                result[rt]["both_orders_both_ordinals"] = sum(x[rt]["all_bare"] for x in ready)
                result[rt]["all_first"] = sum(x[rt]["all_first"] for x in ready)
                result[rt]["strict_F_vs_bare"] = dict(
                    Counter(
                        f"{int(x[rt]['F']['worst'] > 0)}{int(x[rt]['all_bare'])}" for x in ready
                    )
                )
        result["difference"] = {}
        for metric in ("F", "G"):
            for k in ("fixed_second", "inner", "cue", "interaction", "worst"):
                vectors = [[x[rt][metric][k] for x in ready] for rt in ROUTES]
                for rt, v in zip(ROUTES, vectors, strict=True):
                    result[rt].setdefault(metric, {})[k] = distribution(v)
                result["difference"].setdefault(metric, {})[k] = distribution(
                    [w - i for i, w in zip(*vectors, strict=True)]
                )
        out[kind] = result
    return out


def baseline_losses(units, obs, layouts, describe):
    """Descriptive pilot audit, restricted to direct outer losses, never the primary endpoint."""
    rows = []
    for u in units:
        if u["kind"] != "direct" or not u["outer_before"]:
            continue
        a, b = [obs.get(u[rt][0]) for rt in ROUTES]
        if a is None or b is None or not a["bare"] or b["bare"]:
            continue
        rec = layouts[u["pilot"]]
        s = u["slot"]
        j = rec["tags"] ^ u["entity"]
        desc = describe(*(rec["cells"][line][col] for line in (j, 1 - j) for col in (s, 1 - s)))
        need(
            desc["words"]["T"] == b["desired"] and desc["words"]["N"] == b["neighbor"],
            "same printed pair",
        )
        rows.append(
            dict(
                log=u["pilot"],
                platform_index=u["entity"],
                slot=s,
                **desc,
                inline_key=a["key"],
                workspace_key=b["key"],
                literal=b["text"],
                P_target=b["p_target"],
                P_neighbor=b["p_neighbor"],
                P_line_words=b["p_target"] + b["p_neighbor"],
                F=b["F"],
                G=b["G"],
                ties=b["ties"],
                same_as_neighbor=not b["cap"]
                and b["text"] in (b["neighbor"], b["neighbor"].title()),
            )
        )

    def summary(sub):
        return dict(
            n=len(sub),
            neighbor=sum(x["same_as_neighbor"] for x in sub),
            neighbor_repeated=sum(x["sources"]["N"] != "N" for x in sub),
            target_repeated=sum(x["sources"]["T"] != "T" for x in sub),
            stats={
                k: distribution([x[k] for x in sub]) for k in ("P_line_words", "P_target", "F", "G")
            },
        )

    return dict(
        all=summary(rows),
        distinct=summary([x for x in rows if x["shape"] == "distinct"]),
        shapes=dict(Counter(x["shape"] for x in rows)),
        rows=rows,
    )
