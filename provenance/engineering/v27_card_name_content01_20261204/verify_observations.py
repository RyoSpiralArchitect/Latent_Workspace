"""Second read of the visible records, closed replies, two-route join and physical window."""

import argparse
import json
import re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rows(p):
    return [json.loads(x) for x in p.read_bytes().splitlines()]


def obj(p):
    return json.loads(p.read_bytes())


def need(ok, why):
    if not ok:
        raise ValueError(why)


def verify():
    raw = HERE / "furnace"
    pre = HERE / "preflight"
    rs = rows(HERE / "INLINE_INPUTS.jsonl")
    obs = rows(raw / "ROWS.jsonl")
    ws = rows(HERE / "WORKSPACE_PAIRS.jsonl")
    joined = rows(HERE / "BASE_WORKSPACE_JOIN.jsonl")
    report = obj(HERE / "REPORT.json")
    grid = {}
    endpoints = {}
    strict = Counter()
    nontarget = []
    for r, o, w, j in zip(rs, obs, ws, joined, strict=True):
        i = r["id"]
        need(i == o["id"] == w["id"] == j["id"] and i not in endpoints, "four-way ID join")
        need(
            j["workspace_status"] == "NOT_RUN"
            and j["workspace_observation"] is None
            and j["base"]["text"] == o["text"]
            and j["base"]["token_ids"] == o["token_ids"],
            "retained actuals",
        )
        q = re.fullmatch(
            r"What is the (first|second) code on (\w+)'s (permit|current pass)\?", r["question"]
        )
        rec = [
            re.fullmatch(r"(\w+)'s (permit|current pass): (\w+), (\w+)\.", s)
            for s in r["record"].splitlines()
        ]
        need(
            q and len(rec) == 2 and all(rec) and all(line[1] == q[2] for line in rec),
            "visible grammar",
        )
        line = next(k for k, v in enumerate(rec) if v[2] == q[3])
        slot = int(q[1] == "second")
        gold, neighbor = rec[line][3 + slot], rec[line][4 - slot]
        need(
            gold == r["gold"] == w["gold"]
            and neighbor == r["neighbor"] == w["neighbor"]
            and line == r["l"]
            and slot == r["s"]
            and w["question"] == r["question"]
            and w["record"] == r["record"],
            "semantic identity",
        )
        eos = o["stop_reason"] == "eos"
        word = o["text"]
        exact = eos and word == gold
        ng = eos and word in (neighbor, neighbor.capitalize())
        if eos and word in (gold, gold.capitalize()):
            role = "target"
        elif ng:
            role = "neighbor"
        elif (
            eos
            and word.lower() in {"red", "blue", "green", "black"}
            and word in (word.lower(), word.capitalize())
        ):
            role = "other_only" if word.lower() in rec[1 - line].groups()[2:] else "absent"
        else:
            role = "no_bare_color"
        count = grid.setdefault(f"n{int(q[3] == 'current pass')}b{r['b']}l{line}s{slot}", Counter())
        count.update(["n", role])
        count["strict_exact"] += exact
        d = o["first_decision"]
        alt = d["alternatives"]
        m = alt[gold] - alt[neighbor]
        cm = max(alt[gold], alt[gold.capitalize()]) - max(alt[neighbor], alt[neighbor.capitalize()])
        v = report["endpoints"][i]
        need(
            v["label"] == role
            and (v["strict"] == "exact") == exact
            and v["lower_margin"] == m
            and v["case_max_margin"] == cm
            and d["argmax_id"] == o["token_ids"][0],
            "independent scores",
        )
        if role == "neighbor" and (line, slot) != (0, 1):
            nontarget.append(i)
        strict[v["strict"]] += 1
        endpoints[i] = {"neighbor": ng, "exact": exact, "text": word}
    need(len(endpoints) == 256 and len(grid) == 16, "complete panel")
    for k, t in grid.items():
        v = report["sections"][k]
        need(
            t["n"] == v["planned"] == 16
            and t["strict_exact"] == v["strict"]["exact"]
            and all(
                t[n] == v["labels"][n]
                for n in ("target", "neighbor", "other_only", "absent", "no_bare_color")
            ),
            "cell totals",
        )
    for axis in ("name", "content", "line", "slot"):
        used = set()
        joint = Counter()
        for e in rows(HERE / "MATCHES.jsonl"):
            if e["axis"] != axis:
                continue
            a, b = e["a"], e["b"]
            need(a != b and a not in used and b not in used, "non-disjoint pairs")
            used |= {a, b}
            bits = endpoints[a]["neighbor"], endpoints[b]["neighbor"]
            joint[
                {
                    (True, True): "both",
                    (True, False): "a_only",
                    (False, True): "b_only",
                    (False, False): "neither",
                }[bits]
            ] += 1
        need(
            used == endpoints.keys()
            and all(
                joint[k] == v
                for k, v in report["contrasts"][axis + "/all"]["neighbor_pair"].items()
            ),
            "paired replay",
        )
    sample = obj(pre / "PHYSICAL_WINDOW.json")
    last = obj(pre / "JUST_BEFORE.json")
    adm = obj(raw / "ADMISSION.json")["resources"]
    s = sample["samples"]
    x = last["just_before"]
    need(
        sample["passed"]
        and last["passed"]
        and len(s) == 5
        and s[-1]["mono"] - s[0]["mono"] >= 60
        and 0 <= x["mono"] - s[-1]["mono"] <= 60,
        "operational window timing",
    )
    vals = [*s, x]
    need(
        all(
            not v["clients"]
            and v["gpu_free_mib"] >= 31 * 1024
            and v["host"] >= 100 * (1 << 30)
            and v["disk"] >= 52 * (1 << 30)
            and v["gpu_uuid"] == adm["uuid"]
            for v in vals
        )
        and max(v["disk"] for v in vals) - min(v["disk"] for v in vals) <= 1 << 29
        and not obj(pre / "RELATED_WORKERS.json")["other_acquisition_pids"],
        "preflight resources",
    )
    resources = rows(raw / "RESOURCES.jsonl")
    calls = sum(len(o["token_ids"]) for o in obs)
    need(
        calls == report["generated_tokens"] == len(rows(raw / "ALLOCATOR.jsonl"))
        and len(resources) == calls + 256 + 3,
        "forward count",
    )
    return dict(
        checked_ids=len(endpoints),
        workspace_observations=0,
        grid=grid,
        all_strict=strict,
        nonfocal_bare_neighbor_ids=nontarget,
        first_step_rows=len(obs),
        forwards=calls,
        resource_samples=len(resources),
        min_disk_bytes=min(r["disk"] for r in [adm, *resources]),
        min_gpu_free_bytes=min(r["free"] for r in [adm, *resources]),
        min_host_available_bytes=min(r["available"] for r in [adm, *resources]),
        elapsed_last_guard=resources[-1]["elapsed"],
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    d = verify()
    data = json.dumps(d, sort_keys=True, indent=2) + "\n"
    target = HERE / "CROSSCHECK.json"
    if a.write:
        with target.open("x") as f:
            f.write(data)
    else:
        need(target.read_bytes() == data.encode(), "crosscheck disagrees")
    print(json.dumps({k: v for k, v in d.items() if k != "grid"}))
