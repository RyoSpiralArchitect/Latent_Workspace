"""Offline replay and predeclared onset comparisons on the complete seven-pair panel."""

import argparse
import importlib.util
import json
import re
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v27_crossover_layers as cfg  # noqa: E402
from run_v27_binding_calibration import GIB, manifest, need, sha  # noqa: E402
from v27_card_first_decision import validate  # noqa: E402

HERE = cfg.HERE
METRICS = ("binding", "spelling", "binding_bal", "spelling_bal")
THRESHOLDS = (0.5, 1.0, 2.0)


def obj(path):
    return json.loads(path.read_bytes())


def lines(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def scores(z, g, n):
    b = z[g] - z[n]
    s = z[g.capitalize()] - z[g]
    return dict(
        binding=b,
        spelling=s,
        binding_bal=(b + z[g.capitalize()] - z[n.capitalize()]) / 2,
        spelling_bal=(s + z[n.capitalize()] - z[n]) / 2,
    )


def onset(vals, t=1.0):
    d = [x - vals[0] for x in vals]

    def first(ok):
        return next((i for i in range(1, len(d) - 2) if all(ok(v) for v in d[i : i + 3])), None)

    end = d[-1]
    return dict(
        first_nonzero=next((i for i, v in enumerate(d) if v != 0), None),
        first_three_either=min(
            (x for x in (first(lambda v: v >= t), first(lambda v: v <= -t)) if x is not None),
            default=None,
        ),
        primary=first(lambda v: v * (1 if end > 0 else -1) >= t) if abs(end) >= t else None,
        centered_final=end,
    )


def characterize(curves):
    return {str(t): {k: onset(v, t) for k, v in curves.items()} for t in THRESHOLDS}


def tally(items, which, t, b="binding", s="spelling"):
    labels = dict.fromkeys(
        ("binding_first", "spelling_first", "same", "binding_only", "spelling_only", "neither"), 0
    )
    xs = []
    ys = []
    diff = []
    for j in items:
        a = j["onsets"][which][str(t)][b]["primary"]
        c = j["onsets"][which][str(t)][s]["primary"]
        if a is not None:
            xs.append(a)
        if c is not None:
            ys.append(c)
        if a is not None and c is not None:
            diff.append(c - a)
        key = (
            ("neither" if c is None else "spelling_only")
            if a is None
            else (
                "binding_only"
                if c is None
                else ("same" if a == c else ("binding_first" if a < c else "spelling_first"))
            )
        )
        labels[key] += 1
    return dict(
        n=len(items),
        counts=labels,
        comparable=len(diff),
        binding_median=statistics.median(xs) if xs else None,
        spelling_median=statistics.median(ys) if ys else None,
        paired_median_spelling_minus_binding=statistics.median(diff) if diff else None,
    )


def analyze(bank, traces):
    keys = [(r["id"], route) for r in bank for route in cfg.ROUTES]
    need(
        len(keys) == len(set(keys)) == 28 and [(v["id"], v["route"]) for v in traces] == keys,
        "ordered complete roles",
    )
    by = {(v["id"], v["route"]): v for v in traces}
    out = []
    for r in bank:
        curves = {}
        summary = {}
        for route in cfg.ROUTES:
            a = by[r["id"], route]
            target = r[route]["endpoint"]
            n = len(r[route]["query_ids"])
            m = len(r[route]["memory_ids"])
            need(
                (
                    a["pair"],
                    a["join_sha256"],
                    a["native_forwards"],
                    a["final_lens_equal_native"],
                    a["historical_endpoint_equal"],
                )
                == (r["pair"], r["join_sha256"], 1, True, True)
                and a["endpoint"] == target
                and re.fullmatch("[a-f0-9]{64}", a["final_native_bytes_sha256"]),
                "route lineage/parity",
            )
            events = (
                [[d, "query", n] for d in range(5)]
                + [[d, "memory", m] for d in range(5)]
                + [[d, "packed", n + m] for d in range(5, 33)]
                if m
                else [[d, "inline", n] for d in range(33)]
            )
            need(
                a["events"] == events and [s["depth"] for s in a["curve"]] == list(range(33)),
                "observed modules and query stream",
            )
            need(
                {k: v for k, v in a["curve"][-1].items() if k != "depth"} == target,
                "historical eight palette logits and winner",
            )
            for d in a["curve"]:
                need(
                    d["vocab_size"] == 32768 and d["native_dtype"] == "torch.bfloat16",
                    "native lens dtype/vocabulary",
                )
                validate(d, {"token_ids": [d["argmax_id"]]}, 32768)
            z = [scores(d["alternatives"], r["gold"], r["neighbor"]) for d in a["curve"]]
            curves[route] = {k: [v[k] for v in z] for k in METRICS}
            summary[route] = dict(reply=r[route]["reply"], final_argmax=target["argmax_id"])
        curves["delta"] = {
            k: [b - a for a, b in zip(curves["inline"][k], curves["workspace"][k], strict=True)]
            for k in METRICS
        }
        out.append(
            {k: r[k] for k in ("id", "pair", "card", "group", "gold", "neighbor")}
            | dict(
                endpoints=summary,
                curves=curves,
                onsets={key: characterize(v) for key, v in curves.items()},
            )
        )
    pairs = []
    for permit, pas in zip(out[::2], out[1::2], strict=True):
        need(
            permit["pair"] == pas["pair"]
            and (permit["card"], pas["card"]) == ("permit", "current pass")
            and permit["gold"] == pas["gold"],
            "matched names",
        )
        curves = {}
        for k in METRICS:
            xs, ys = permit["curves"]["delta"][k], pas["curves"]["delta"][k]
            curves[k] = [
                (x - y) / 2 if k.startswith("binding") else (x + y) / 2
                for x, y in zip(xs, ys, strict=True)
            ]
        pairs.append(
            dict(
                pair=permit["pair"],
                ids=[permit["id"], pas["id"]],
                gold=permit["gold"],
                curves=curves,
                onsets={"pair": characterize(curves)},
            )
        )
    regions = {"all": out, "permit": out[::2], "current_pass": out[1::2], "pairs": pairs}
    counts = {}
    median_curves = {}
    for key, rr in regions.items():
        routes = ("pair",) if key == "pairs" else (*cfg.ROUTES, "delta")
        counts[key] = {
            route: {
                str(t): {
                    tag: tally(rr, route, t, *fields)
                    for tag, fields in (
                        ("primary", ("binding", "spelling")),
                        ("balanced", ("binding_bal", "spelling_bal")),
                    )
                }
                for t in THRESHOLDS
            }
            for route in routes
        }
        median_curves[key] = {
            route: {
                k: [
                    statistics.median(
                        (r["curves"] if route == "pair" else r["curves"][route])[k][i] for r in rr
                    )
                    for i in range(33)
                ]
                for k in METRICS
            }
            for route in routes
        }
    return dict(
        status="28_ENDPOINT_MATCHED_FIRST_FORWARDS",
        matched_ids=14,
        pairs=7,
        observations=924,
        depth_index="0 embedding; d after d blocks; first packed reader depth 5",
        counts=counts,
        median_curves=median_curves,
        items=out,
        pair_interaction=pairs,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def audit(source, term):
    raw, pre = HERE / "furnace", HERE / "preflight"
    end = obj(raw / "FINISHED.json")
    start = obj(raw / "STARTED.json")
    need(
        sha((raw / "FINISHED.json").read_bytes()) == term
        and (
            end["source"],
            end["status"],
            end["bank"],
            end["forwards"],
            end["observations"],
            end["new_continuations"],
            end["updates"],
        )
        == (source, cfg.STATUS, cfg.BANK, 28, 924, 0, 0)
        and start["source"] == source
        and start["tree"] == end["tree"]
        and start["no_retry"] is True,
        "terminal and plan",
    )
    need(
        set(end["files"])
        == {
            "ADMISSION.json",
            "RESOURCES.jsonl",
            "TRACES.jsonl",
            "BODY.json",
            "BODY_BEFORE.json",
            "STARTED.json",
        }
        and end["files"] == manifest(raw),
        "complete physical census",
    )
    need(
        obj(raw / "BODY.json") == dict(before=cfg.ORIGINAL_SHA, after=cfg.ORIGINAL_SHA, equal=True)
        and sha((raw / "BODY_BEFORE.json").read_bytes()) == cfg.BEFORE,
        "same original body",
    )
    for name, root in (("RAW_SHA256SUMS", raw), ("OPERATOR_SHA256SUMS", pre)):
        sums = [s.split() for s in (pre / name).read_text().splitlines()]
        need(
            len({n for _, n in sums}) == len(sums)
            and all(sha((root / n).read_bytes()) == h for h, n in sums),
            "external hashes",
        )
        if root == raw:
            need({n for _, n in sums} == {p.name for p in raw.iterdir()}, "all terminal files")
    modspec = importlib.util.spec_from_file_location("layer_seal", HERE / "source_seal.py")
    mod = importlib.util.module_from_spec(modspec)
    modspec.loader.exec_module(mod)
    seal = mod.seal(source)
    need(
        obj(pre / "PREIMPORT.json") == seal
        and all(sha((ROOT / n).read_bytes()) == v for n, v in seal["source_hashes"].items())
        and mod.git("rev-parse", source + "^{tree}").decode().strip() == end["tree"],
        "physical source",
    )
    a = obj(raw / "ADMISSION.json")
    config = obj(ROOT / "configs/v27/DIAGNOSTIC_01.json")
    lim = config["resources"]
    s = a["resources"]
    rs = lines(raw / "RESOURCES.jsonl")
    need(
        (a["repository"], a["snapshot"], a["runtime"], a["limits"])
        == (cfg.g.REPO, cfg.g.REV, config["expected_runtime"], lim)
        and not s["clients"]
        and s["free"] >= lim["admission_free_gib"] * GIB
        and s["available"] >= lim["host_admission_available_gib"] * GIB,
        "runtime/admission",
    )
    data = cfg.bank()
    expected = [
        r["id"] + "/" + route + "/" + phase
        for r in data
        for route in cfg.ROUTES
        for phase in ("native", "lens:0", "lens:4", "lens:5", "lens:32")
    ]
    need(
        [r["phase"] for r in rs] == ["before_body_hash", *expected, "after_traces", "complete"],
        "all resource guards",
    )
    need(
        all(0 <= r["elapsed"] <= lim["max_elapsed_seconds"] for r in rs)
        and [r["elapsed"] for r in rs] == sorted(r["elapsed"] for r in rs),
        "elapsed",
    )
    need(
        all(
            r["disk"] >= lim["disk_free_gib"] * GIB
            and r["available"] >= lim["host_abort_available_gib"] * GIB
            and r["free"] >= lim["abort_free_gib"] * GIB
            and r["uuid"] == s["uuid"]
            and set(r["clients"]) <= {start["pid"]}
            for r in [s, *rs]
        ),
        "runtime floors",
    )
    win = obj(pre / "PHYSICAL_WINDOW.json")
    just = obj(pre / "JUST_BEFORE.json")
    samples = win["samples"] + [just["just_before"]]
    need(
        win["passed"]
        and just["passed"]
        and len(samples) == 6
        and samples[4]["mono"] - samples[0]["mono"] >= 60
        and 0 <= samples[-1]["mono"] - samples[4]["mono"] <= 60
        and all(
            not r["clients"]
            and r["gpu_free_mib"] >= 31 * 1024
            and r["disk"] >= 52 * GIB
            and r["host"] >= 100 * GIB
            and r["gpu_uuid"] == s["uuid"]
            for r in samples
        )
        and max(r["disk"] for r in samples) - min(r["disk"] for r in samples) <= GIB // 2,
        "physical gate",
    )
    return analyze(data, lines(raw / "TRACES.jsonl")) | dict(
        source=source,
        terminal_sha256=term,
        source_files=len(seal["source_hashes"]),
        resource_samples=len(rs),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--source", required=True)
    p.add_argument("--terminal", required=True)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    rep = audit(a.source, a.terminal)
    raw = (json.dumps(rep, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if a.write:
        with (HERE / "REPORT.json").open("xb") as f:
            f.write(raw)
    else:
        need((HERE / "REPORT.json").read_bytes() == raw, "published replay mismatch")
    print(json.dumps(rep["counts"]["all"]["delta"]["1.0"]["primary"]))
