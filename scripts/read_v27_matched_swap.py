"""Transfer from reciprocal single-position pulses. No torch imports or model calls."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_binding_calibration as g  # noqa: E402
import v27_swap_panel as p  # noqa: E402
from read_v27_crossover_layers import scores  # noqa: E402
from read_v27_single_inline import ORIGINAL_SHA  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from v27_card_first_decision import validate  # noqa: E402


def rows(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def summarize(cases):
    """Each case: clean A, clean B, A receiving B, B receiving A."""

    def stats(v):
        return dict(
            mean=mean(v),
            positive=sum(x > 0 for x in v),
            negative=sum(x < 0 for x in v),
            tie=v.count(0),
        )

    metrics = {}
    for name in (*p.prior.MEASURES, "first_gold"):
        a, b, ab, ba = zip(*([x[name] for x in c] for c in cases), strict=True)
        clean = [y - x for x, y in zip(a, b, strict=True)]
        f = [y - x for x, y in zip(a, ab, strict=True)]
        r = [y - x for x, y in zip(ba, b, strict=True)]
        metrics[name] = dict(
            clean=stats(clean),
            forward=stats(f),
            reverse_oriented=stats(r),
            transfer=stats([(x + y) / 2 for x, y in zip(f, r, strict=True)]),
        )
    directed = [t for a, b, x, y in cases for t in [(a, b, x), (b, a, y)]]

    def matches(k):
        same = [a[k] == z[k] for a, b, z in directed if a[k] == b[k]]
        diff = [b[k] == z[k] for a, b, z in directed if a[k] != b[k]]
        return dict(different=len(diff), to_donor=sum(diff), same=len(same), same_stable=sum(same))

    return dict(
        n=len(cases),
        metrics=metrics,
        matches={k: matches(k) for k in ("first", "label", "text")},
        transitions=dict(Counter(a["label"] + "→" + x["label"] for a, b, x in directed)),
        stops=dict(Counter(x["stop_reason"] for a, b, x in directed)),
        ties=sum(x["ties"] > 1 for a, b, x in directed),
    )


def score(r, row, tok):
    ids = row["token_ids"]
    dec = row["first_decision"]
    need(all(type(i) is int and 0 <= i < 32768 for i in ids) and dec["vocab_size"] == 32768, "ids")
    validate(dec, row, 32768)
    text = g.output_tokens(tok, row, p.panel.base.CAP)["text"]
    need(row["text"] == text, "literal suffix")
    gold, neighbor = r["gold"], r["neighbor"]
    kind = (
        "length"
        if row["stop_reason"] == "length"
        else "non_bare"
        if text not in p.panel.base.ALTERNATIVES
        else "target"
        if text.lower() == gold
        else "neighbor"
        if text.lower() == neighbor
        else "other_palette"
    )
    return dict(
        label=kind,
        bare=int(kind == "target"),
        strict=int(ids == r["target_ids"]),
        first_gold=int(ids[0] in [p.panel.base.ALTERNATIVES[t] for t in (gold, gold.title())]),
        text=text,
        first=ids[0],
        ties=dec["top_ties"],
        stop_reason=row["stop_reason"],
        **scores(dec["alternatives"], gold, neighbor),
    )


def analysis(raw, obs, tok):
    need(len(obs) == p.COUNT, "whole census only")
    phases = []
    records = []
    index = 0

    def digest(s):
        return isinstance(s, str) and re.fullmatch(r"[0-9a-f]{64}", s)

    grouped = defaultdict(list)
    for group in p.groups(raw):
        route, rs = group
        clean, tail, values = {}, {}, {}
        for op in p.operations():
            kind, d, r, s = op
            row = obs[index]
            need(
                row["index"] == index
                and all(row[k] == x for k, x in p.condition(group, op).items())
                and digest(row["logits"]),
                "ordered crossover",
            )
            a = score(rs[r], row, tok)
            if not d:
                clean[r] = row
                need(
                    set(row["states"]) == {str(x) for x in p.DEPTHS}
                    and all(map(digest, row["states"].values())),
                    "capture",
                )
            else:
                need(
                    row["before"] == clean[r]["states"][str(d)]
                    and row["inserted"] == clean[s]["states"][str(d)],
                    "pulse lineage",
                )
            if r == s:
                need(
                    row["logits"] == clean[r]["logits"]
                    and all(
                        rs[r][k] == row[k]
                        for k in ("first_decision", "token_ids", "stop_reason", "text")
                    ),
                    "self/parent",
                )
            ref = tail.setdefault((r, a["first"]), index)
            need(
                row["tail_ref"] == ref and obs[ref]["token_ids"] == row["token_ids"],
                "recipient-local suffix",
            )
            n = len(row["token_ids"]) if ref == index else 1
            phases.extend(f"generation:{index}:{j}" for j in range(n))
            values[d, r, s] = a
            records.append(dict(p.condition(group, op), index=index, line=rs[r]["line"], **a))
            index += 1
        for d in p.DEPTHS:
            for name, (u, v) in p.EDGES.items():
                key = f"{route}/line{rs[u]['line']}/{name}"
                grouped[key, d].append(
                    (values[0, u, u], values[0, v, v], values[d, u, v], values[d, v, u])
                )
    need(
        index == p.COUNT and len(grouped) == 180 and all(len(k) == 8 for k in grouped.values()),
        "groups",
    )
    sections = defaultdict(dict)
    for (key, d), cases in grouped.items():
        sections[key][str(d)] = summarize(cases)
    return phases, dict(sections=dict(sections), records=records)


def audit(folder, parent, tok, source, terminal, window, *, protocol=p, replay=analysis):
    def read(name):
        return json.loads((folder / name).read_bytes())

    need(sha((folder / "FINISHED.json").read_bytes()) == terminal, "terminal pin")
    files = g.manifest(folder)
    need(
        set(files)
        == {
            "STARTED.json",
            "BODY.json",
            "BODY_BEFORE.json",
            "ADMISSION.json",
            "PULSES.jsonl",
            "RESOURCES.jsonl",
            "ALLOCATOR.jsonl",
        },
        "manifest",
    )
    tree = g.git("rev-parse", source + "^{tree}")
    start = read("STARTED.json")
    need(
        g.git("rev-parse", "HEAD") == source
        and read("FINISHED.json")
        == dict(
            status=protocol.STATUS,
            source=source,
            tree=tree,
            completed=protocol.COUNT,
            updates=0,
            files=files,
            **protocol.lineage(),
        )
        and start
        == dict(
            pid=start["pid"],
            source=source,
            tree=tree,
            window=sha(window.read_bytes()),
            cut=4,
            policy=p.panel.base.POLICY,
            no_retry=True,
            **protocol.lineage(),
        ),
        "source/receipt",
    )
    need(
        read("BODY.json") == dict(before=ORIGINAL_SHA, after=ORIGINAL_SHA, equal=True)
        and files["BODY_BEFORE.json"]["sha256"] == p.panel.BODY,
        "immutable graph",
    )
    phases, report = replay(protocol.parent(parent, tok), rows(folder / "PULSES.jsonl"), tok)
    cfg = read_cfg()
    lim = cfg["resources"]
    adm = read("ADMISSION.json")
    first = adm["resources"]
    need(
        not first["clients"]
        and adm
        == dict(
            resources=first,
            runtime=cfg["expected_runtime"],
            limits=lim,
            snapshot=g.REV,
            repository=g.REPO,
        ),
        "admission",
    )
    guards = rows(folder / "RESOURCES.jsonl")
    alloc = rows(folder / "ALLOCATOR.jsonl")
    need(
        [r["phase"] for r in guards] == ["before_body_hash", *phases, "after_pulses", "complete"]
        and [r["phase"] for r in alloc] == phases,
        "guard step order",
    )
    need(
        all(
            0
            <= r["allocated_before"]
            == r["allocated_after"]
            <= r["reserved_after"]
            <= r["reserved_before"]
            <= lim["allocator_cap_gib"] * g.GIB
            for r in alloc
        ),
        "allocator",
    )
    last = 0
    for r in (first, *guards):
        elapsed = r.get("elapsed", 0)
        need(
            last <= elapsed
            and set(r["clients"]) <= {start["pid"]}
            and r["total"] == first["total"],
            "physical guard",
        )
        g.check_floors({**r, "clients": []}, lim, first["uuid"], elapsed, admission=r is first)
        last = elapsed
    import runpy

    import run_v27_matched_swap as runner

    pre = json.loads(window.read_bytes())
    need(
        pre["passed"]
        and runpy.run_path(str(runner.WINDOW))["passing"](pre["samples"])
        and pre["samples"][0]["gpu_uuid"] == first["uuid"],
        "physical window",
    )
    return dict(
        source=source,
        terminal=terminal,
        decisions=protocol.COUNT,
        forwards=len(phases),
        elapsed=last,
        min_gib={k: min(r[k] for r in guards) / g.GIB for k in ("disk", "available", "free")},
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        **report,
    )


def read_cfg():
    return json.loads((p.ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("folder", "parent", "tokenizer", "window", "report"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--terminal", required=True)
    args = parser.parse_args()
    data = audit(
        args.folder,
        args.parent,
        p.panel.form.tokenizer(args.tokenizer),
        args.source,
        args.terminal,
        args.window,
    )
    g.write_new(args.report, data)
    print(json.dumps({k: v for k, v in data.items() if k not in ("records", "sections")}))
