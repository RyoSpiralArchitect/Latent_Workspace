"""Matched Workspace and inline readout; no generation, retuning or missing-as-wrong."""

import argparse
import html
import importlib.util
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_name_content as base  # noqa: E402
import v27_card_workspace_guards as guards  # noqa: E402
import v27_card_workspace_pair as p  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402


def endpoints(rows, observations, tok, *, workspace):
    need(
        len(rows) == len(set(r["id"] for r in rows)) == p.PLANNED
        and [r["id"] for r in rows] == [o["id"] for o in observations],
        "full ordered route; no inner join",
    )
    view = {}
    for r, o in zip(rows, observations, strict=True):
        if workspace:
            need(
                r["memory_ids"]
                and r["join_sha256"] == o["join_sha256"]
                and o["route_witness"]
                == dict(
                    cut=4,
                    nonempty_memory_forwards=len(o["token_ids"]),
                    first_query_sha256=r["query_sha256"],
                    memory_sha256=r["memory_sha256"],
                    query_tokens=len(r["query_ids"]),
                    memory_tokens=len(r["memory_ids"]),
                ),
                "route witness",
            )
        else:
            need(r["memory_ids"] == [], "inline route")
        v = base.old.describe(r, o, tok)
        need(v["strict"] not in base.old.UNKNOWN, "invalid token stream, decode or route")
        view[r["id"]] = (
            v
            | base.decision(r, o, tok)
            | dict(text=o["text"], token_ids=o["token_ids"], stop=o["stop_reason"])
        )
    return view


def single_route(rows, obs, tok):
    view = endpoints(rows, obs, tok, workspace=True)
    return dict(counts={"all": base.section(rows, view)["strict"]}, view=view)


def sign(x):
    return "target" if x > 0 else ("neighbor" if x < 0 else "tie")


def paired_votes(ab):
    c = Counter((bool(a), bool(b)) for a, b in ab)
    return dict(
        both=c[True, True],
        inline_only=c[True, False],
        workspace_only=c[False, True],
        neither=c[False, False],
    )


def margin(pairs, key):
    aa = [a[key] for a, _ in pairs]
    bb = [b[key] for _, b in pairs]
    dd = [b - a for a, b in zip(aa, bb, strict=True)]
    signs = ("target", "tie", "neighbor")

    def sc(v):
        return {s: sum(sign(x) == s for x in v) for s in signs}

    return dict(
        inline_mean=statistics.mean(aa),
        workspace_mean=statistics.mean(bb),
        mean_delta=statistics.mean(dd),
        median_delta=statistics.median(dd),
        increased=sum(x > 0 for x in dd),
        equal=sum(x == 0 for x in dd),
        decreased=sum(x < 0 for x in dd),
        inline_signs=sc(aa),
        workspace_signs=sc(bb),
        sign_transitions={
            a + "->" + b: sum(sign(x) == a and sign(y) == b for x, y in zip(aa, bb, strict=True))
            for a in signs
            for b in signs
        },
    )


def destination(o):
    if o["strict"] == "exact":
        return "strict_exact"
    if o["label"] == "target":
        return "target_non_strict"
    if o["label"] != "no_bare_color":
        return o["label"]
    return o["strict"]


def section(rows, iv, wv):
    pairs = [(iv[r["id"]], wv[r["id"]]) for r in rows]

    def exact(v):
        return v["strict"] == "exact"

    def nbr(v):
        return v["label"] == "neighbor"

    def transitions(field):
        return dict(sorted(Counter(a[field] + "->" + b[field] for a, b in pairs).items()))

    return dict(
        n=len(rows),
        inline=base.section(rows, iv),
        workspace=base.section(rows, wv),
        strict_pair=paired_votes((exact(a), exact(b)) for a, b in pairs),
        neighbor_pair=paired_votes((nbr(a), nbr(b)) for a, b in pairs),
        workspace_destinations_of_inline_neighbors=dict(
            Counter(destination(b) for a, b in pairs if nbr(a))
        ),
        inline_sources_of_workspace_neighbors=dict(
            Counter(destination(a) for a, b in pairs if nbr(b))
        ),
        exact_lost_to=dict(Counter(destination(b) for a, b in pairs if exact(a) and not exact(b))),
        exact_gained_from=dict(
            Counter(destination(a) for a, b in pairs if exact(b) and not exact(a))
        ),
        label_transitions=transitions("label"),
        first_role_transitions=transitions("first_role"),
        same_text=sum(a["text"] == b["text"] for a, b in pairs),
        same_ids=sum(a["token_ids"] == b["token_ids"] for a, b in pairs),
        lower_margin=margin(pairs, "lower_margin"),
        case_max_margin=margin(pairs, "case_max_margin"),
    )


def paired(rows, iv, wv):
    ids = [r["id"] for r in rows]
    need(
        len(set(ids)) == len(ids) == p.PLANNED and set(ids) == iv.keys() == wv.keys(),
        "exact two-route ID coverage",
    )

    def primary(r):
        return (r["n"], r["l"], r["s"]) == (0, 0, 1)

    bins = {
        "all": rows,
        "primary_permit_first_slot2": [r for r in rows if primary(r)],
        "other_224": [r for r in rows if not primary(r)],
    }
    for r in rows:
        for key in (
            f"n{r['n']}b{r['b']}l{r['l']}s{r['s']}",
            f"name_line_slot/{r['n']}{r['l']}{r['s']}",
            r["group"],
        ):
            bins.setdefault(key, []).append(r)
        if primary(r):
            for key in ("primary/" + r["content"], "primary/" + r["group"]):
                bins.setdefault(key, []).append(r)
    sections = {k: section(rr, iv, wv) for k, rr in bins.items()}
    need(
        sections["primary_permit_first_slot2"]["n"] == 32 and sections["other_224"]["n"] == 224,
        "primary/controls",
    )
    idx = {r["id"]: r for r in rows}
    contrasts = {}
    for axis in p.base.AXES:
        es = [e for e in p.base.matches(rows) if e["axis"] == axis]
        parts = {"all": es}
        if axis in ("name", "content"):
            parts["first_line_slot2"] = [
                e for e in es if (idx[e["a"]]["l"], idx[e["a"]]["s"]) == (0, 1)
            ]
        if axis == "line":
            parts["slot2"] = [e for e in es if idx[e["a"]]["s"] == 1]
        for k, ss in parts.items():
            contrasts[axis + "/" + k] = {
                route: base.contrast(ss, view)
                for route, view in (("inline", iv), ("workspace", wv))
            }
    return dict(sections=sections, within_route_matched_contrasts=contrasts)


def audit(tok, source, terminal):
    parent = base.audit(tok, p.OLD_SOURCE, p.TERM)
    need(
        parent == json.loads((p.FORMER / "REPORT.json").read_bytes())
        and sha((p.FORMER / "BASE_WORKSPACE_JOIN.jsonl").read_bytes()) == p.BASE_JOIN,
        "historical baseline and handoff",
    )
    folder = p.HERE / "furnace"
    pre = p.HERE / "preflight"
    lines = (pre / "RAW_SHA256SUMS").read_text().splitlines()
    sums = {n: h for h, n in (line.split() for line in lines)}
    need(
        len(sums) == len(lines) == 8
        and set(sums) == {f.name for f in folder.iterdir()}
        and sums["FINISHED.json"] == terminal
        and all(sha((folder / n).read_bytes()) == h for n, h in sums.items()),
        "remote raw manifest",
    )
    spec = importlib.util.spec_from_file_location("ws_execution_seal", p.HERE / "source_seal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seal = mod.seal(source)
    need(
        json.loads((pre / "PREIMPORT.json").read_bytes()) == seal
        and all(sha((ROOT / n).read_bytes()) == h for n, h in seal["source_hashes"].items()),
        "physical acquisition source and pinned files",
    )
    end = json.loads((folder / "FINISHED.json").read_bytes())
    need(
        end["source_tree"] == mod.git("rev-parse", source + "^{tree}").decode().strip(),
        "acquisition git tree",
    )
    verified = guards.replay(
        folder, tok, expected_terminal_sha256=terminal, source=source, report_fn=single_route
    )
    rows = p.base.verified(tok)
    wrows = p.verified(tok)
    io = guards.lines(p.FORMER / "furnace/ROWS.jsonl")
    iv = endpoints(rows, io, tok, workspace=False)
    wv = verified["view"]
    previous_join = guards.lines(p.FORMER / "BASE_WORKSPACE_JOIN.jsonl")
    joined = []
    for r, s, j in zip(rows, wrows, previous_join, strict=True):
        i = r["id"]
        a = iv[i]
        b = wv[i]
        need(
            i == s["id"] == j["id"]
            and r["join_sha256"] == s["join_sha256"] == j["join_sha256"]
            and j["workspace_status"] == "NOT_RUN"
            and j["workspace_observation"] is None
            and j["base"]["token_ids"] == a["token_ids"]
            and j["base"]["lower_margin"] == a["lower_margin"]
            and j["workspace_query_sha256"] == s["query_sha256"]
            and j["workspace_memory_sha256"] == s["memory_sha256"]
            and j["inline_query_sha256"] == r["query_sha256"],
            "baseline join/semantic identity",
        )
        joined.append(
            {
                k: r[k]
                for k in (
                    "id",
                    "join_sha256",
                    "group",
                    "card",
                    "content",
                    "card_line",
                    "position",
                    "record",
                    "question",
                    "gold",
                    "neighbor",
                )
            }
            | dict(
                inline=a,
                workspace=b,
                delta_lower=b["lower_margin"] - a["lower_margin"],
                delta_case_max=b["case_max_margin"] - a["case_max_margin"],
            )
        )
    result = paired(rows, iv, wv)
    need(
        result["sections"]["all"]["inline"] == parent["sections"]["all"], "unchanged inline scoring"
    )
    return result | dict(
        status="SAME_BODY_ROUTE_PAIR_COMPLETE",
        planned=256,
        paired=256,
        inline=dict(
            source=p.OLD_SOURCE, terminal_sha256=p.TERM, generated_tokens=parent["generated_tokens"]
        ),
        workspace=dict(
            source=source,
            cut=4,
            terminal_sha256=terminal,
            source_files=len(seal["source_hashes"]),
            generated_tokens=verified["generated_tokens"],
            raw_manifest_sha256=sha((pre / "RAW_SHA256SUMS").read_bytes()),
        ),
        body_sha256=guards.ORIGINAL_SHA,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    ), joined


def literals(joined):
    def literal(s):
        return (
            "<code>"
            + html.escape(json.dumps(s, ensure_ascii=False), quote=False).replace("|", "&#124;")
            + "</code>"
        )

    out = [
        "# Same questions on both routes",
        "",
        "Exact suffixes are JSON-quoted. Margins are first-step lowercase gold minus neighbor "
        "logits. Rows grouped by identical factual record.",
        "",
    ]
    for record in sorted({r["record"] for r in joined}):
        out += [
            "```text",
            record,
            "```",
            "",
            "| ID | Question | Gold / neighbor | Inline / Workspace suffix | "
            "Inline / Workspace stop | Inline / Workspace role | Inline / Workspace margin |",
            "| --- | --- | --- | --- | --- | --- | --- |",
        ]
        for r in sorted((x for x in joined if x["record"] == record), key=lambda x: x["id"]):
            a, b = r["inline"], r["workspace"]
            out += [
                "| "
                + " | ".join(
                    [
                        r["id"],
                        r["question"],
                        r["gold"] + " / " + r["neighbor"],
                        literal(a["text"]) + " / " + literal(b["text"]),
                        a["stop"] + " / " + b["stop"],
                        a["label"] + " / " + b["label"],
                        str(a["lower_margin"]) + " / " + str(b["lower_margin"]),
                    ]
                )
                + " |"
            ]
        out.append("")
    return "\n".join(out).rstrip() + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--source", required=True)
    parser.add_argument("--terminal", required=True)
    parser.add_argument("--write", action="store_true")
    a = parser.parse_args()
    rep, joined = audit(p.form.tokenizer(a.tokenizer), a.source, a.terminal)
    outputs = {
        "PAIRED_REPORT.json": (
            json.dumps(rep, sort_keys=True, indent=2, allow_nan=False) + "\n"
        ).encode(),
        "PAIRED_ROWS.jsonl": b"".join(map(p.base.encoded, joined)),
        "LITERALS.md": literals(joined).encode(),
    }
    if a.write:
        need(not any((p.HERE / n).exists() for n in outputs), "no analysis overwrite")
        for n, buf in outputs.items():
            with (p.HERE / n).open("xb") as f:
                f.write(buf)
    else:
        need(
            all((p.HERE / n).read_bytes() == v for n, v in outputs.items()),
            "published paired replay differs",
        )
    f = rep["sections"]["primary_permit_first_slot2"]
    print(
        json.dumps(
            dict(
                paired=rep["paired"],
                primary_n=f["n"],
                neighbor=f["neighbor_pair"],
                strict=f["strict_pair"],
                mean_delta=f["lower_margin"]["mean_delta"],
            )
        )
    )
