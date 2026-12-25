"""Offline replay of two distinct acquisitions. The interrupted reply stays missing."""

import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_order as read  # noqa: E402
import v27_card_slot_continuation as panel  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402


def focus(rows, view):
    def vulnerable(r):
        return (r["card_line"], r["position"]) == ("first", "second")

    return {
        k: read.endpoint_summary(rr, view)
        for k, rr in (
            ("all", rows),
            ("second_on_first_printed", [r for r in rows if vulnerable(r)]),
            ("all_other_addresses", [r for r in rows if not vulnerable(r)]),
        )
    }


def new_only(rows, obs, tok):
    idx = {r["id"]: r for r in obs}
    need(list(idx) == [r["id"] for r in rows] and len(obs) == len(idx), "new observation identity")
    view = {r["id"]: read.describe(r, idx[r["id"]], tok) for r in rows}
    f = focus(rows, view)
    return dict(counts={"all": f["all"]["strict"]}, focus=f)


def combine(rows, old, new, tok):
    ids = [r["id"] for r in rows]
    need(
        len(ids) == len(set(ids)) == 128
        and ids[42] == panel.INTERRUPTED
        and [r["id"] for r in old] == ids[:42]
        and [r["id"] for r in new] == ids[43:],
        "no retries, gaps or overlap allowed",
    )
    orig = set(ids[:42])

    def origin(i):
        return (
            "original" if i in orig else ("missing" if i == panel.INTERRUPTED else "continuation")
        )

    report = read.summarize(rows, old + new, tok)
    view = {r["id"]: r for r in report["endpoints"]}
    need(
        report["observed"] == 127
        and report["all"]["strict"]["invalid"] == 0
        and [i for i in ids if view[i]["strict"] == "missing"] == [panel.INTERRUPTED],
        "one unfilled endpoint",
    )
    edges = panel.parent.make_edges(rows)
    pairs = {}
    for axis in panel.parent.AXES:
        by = {
            k: []
            for k in ("original_only", "continuation_only", "cross_acquisition", "unavailable")
        }
        for e in (e for e in edges if e["axis"] == axis):
            s = {origin(e["a"]), origin(e["b"])}
            k = (
                "unavailable"
                if "missing" in s
                else (s.pop() + "_only" if len(s) == 1 else "cross_acquisition")
            )
            by[k].append(e)
        need(sum(map(len, by.values())) == 64 and len(by["unavailable"]) == 1, "edge denominator")
        pairs[axis] = {k: read.matched(v, view) for k, v in by.items()}
    return report | dict(
        status="TWO_ACQUISITIONS_127_OF_128_NOT_A_COMPLETE_PANEL",
        irreversible_missing=panel.INTERRUPTED,
        endpoint_origin={i: origin(i) for i in ids},
        by_acquisition={
            k: focus(rr, view)
            for k, rr in (
                ("original_42", rows[:42]),
                ("continuation_85", rows[43:]),
                ("observed_127", rows[:42] + rows[43:]),
            )
        },
        pair_custody=pairs,
    )


def audit(tok, source, terminal, folder, preflight):
    oldrep, rows, old = panel.historical(tok)
    sums = {
        n: h
        for h, n in (x.split() for x in (preflight / "RAW_SHA256SUMS").read_text().splitlines())
    }
    need(
        set(sums) == {p.name for p in folder.iterdir()}
        and len(sums) == 8
        and sums["FINISHED.json"] == terminal
        and all(sha((folder / n).read_bytes()) == h for n, h in sums.items()),
        "independent eight-file manifest",
    )
    import importlib.util

    spec = importlib.util.spec_from_file_location("cont_seal", panel.FOLDER / "source_seal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seal = mod.seal(source)
    need(
        json.loads((preflight / "PREIMPORT.json").read_bytes()) == seal
        and all(sha((ROOT / n).read_bytes()) == h for n, h in seal["source_hashes"].items()),
        "physical execution seal",
    )
    checked = read.core.replay(
        folder,
        tok,
        expected_terminal_sha256=terminal,
        source=source,
        inputs=panel,
        planned=85,
        terminal=panel.FINISHED,
        report_fn=new_only,
    )
    end = json.loads((folder / "FINISHED.json").read_bytes())
    need(
        panel.git("rev-parse", source + "^{tree}").decode().strip() == end["source_tree"],
        "Git tree",
    )
    new = read.core.lines(folder / "ROWS.jsonl")
    rep = combine(rows, old, new, tok)
    need(
        rep["by_acquisition"]["continuation_85"] == checked["focus"]
        and rep["by_acquisition"]["original_42"]["all"]["strict"]
        == {**oldrep["all"]["strict"], "missing": 0},
        "independent replay disagrees",
    )
    return (
        rep
        | dict(
            original=dict(
                source=panel.ORIGINAL,
                status=oldrep["status"],
                failed_sha256=oldrep["failed_sha256"],
                after_body_hash="UNAVAILABLE",
                saved_tokens=oldrep["saved_token_ids"],
                partial_report_sha256=panel.PARTIAL_SHA,
            ),
            continuation=dict(
                source=source,
                terminal_sha256=terminal,
                source_files=len(seal["source_hashes"]),
                saved_tokens=checked["generated_tokens"],
                raw_files=len(sums),
                before_after=read.core.ORIGINAL_SHA,
            ),
        ),
        rows,
        old + new,
    )


def literals(report, rows, obs):
    by = {o["id"]: o for o in obs}
    view = {r["id"]: r for r in report["endpoints"]}

    def literal(s):
        return (
            "<code>"
            + html.escape(json.dumps(s, ensure_ascii=False)).replace("|", "&#124;")
            + "</code>"
        )

    out = [
        "# All 128 planned card queries, in original order",
        "",
        "Exact text is JSON-quoted. Missing is not an empty answer. Each record is shown once.",
        "",
    ]
    for i, r in enumerate(rows):
        if i % 4 == 0:
            out += [
                "## " + r["unit"],
                "",
                "```text",
                r["record"],
                "```",
                "",
                "| ID / acquisition | Question | Gold | Neighbor | Actual suffix | "
                "Stop | Strict | Color role |",
                "| --- | --- | --- | --- | --- | --- | --- | --- |",
            ]
        o = by.get(r["id"])
        out += [
            "| "
            + " | ".join(
                [
                    r["id"] + " / " + report["endpoint_origin"][r["id"]],
                    r["question"],
                    literal(r["gold"]),
                    literal(r["neighbor"]),
                    literal(o["text"]) if o else "— interrupted; no saved reply",
                    o["stop_reason"] if o else "—",
                    view[r["id"]]["strict"],
                    view[r["id"]]["label"],
                ]
            )
            + " |"
        ]
        if i % 4 == 3:
            out.append("")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for k in ("tokenizer", "folder", "preflight"):
        p.add_argument("--" + k, type=Path, required=True)
    for k in ("source", "terminal"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    report, rows, obs = audit(
        panel.form.tokenizer(a.tokenizer), a.source, a.terminal, a.folder, a.preflight
    )
    files = {
        panel.FOLDER / "COMBINED.json": json.dumps(report, indent=2, sort_keys=True) + "\n",
        panel.FOLDER / "LITERALS.md": literals(report, rows, obs),
    }
    if a.write:
        need(not any(p.exists() for p in files), "do not overwrite an analysis")
        for p, txt in files.items():
            with p.open("x") as f:
                f.write(txt)
    else:
        need(
            all(p.read_bytes() == txt.encode() for p, txt in files.items()),
            "published analysis differs from replay",
        )
    print(
        json.dumps(dict(status=report["status"], sources=report["by_acquisition"]), sort_keys=True)
    )
