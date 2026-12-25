"""Finite-panel contrasts with first-token preference separate from final text."""

import argparse
import html
import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_order as old  # noqa: E402
import v27_card_name_content_panel as p  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402
from v27_card_first_decision import validate  # noqa: E402


def decision(row, o, tok):
    d = o["first_decision"]
    validate(d, o, tok.get_vocab_size())
    a = d["alternatives"]
    gold = row["gold"]
    ng = row["neighbor"]
    word = next((k for k, j in p.ALTERNATIVES.items() if j == d["argmax_id"]), None)
    role = {
        "target": gold,
        "neighbor": ng,
        "other_only": row["other_only"],
        "absent": row["absent"],
    }
    return dict(
        first_token_id=d["argmax_id"],
        first_spelling=word,
        first_role=next((k for k, v in role.items() if word and word.lower() == v), "not_palette"),
        lower_margin=a[gold] - a[ng],
        case_max_margin=max(a[gold], a[gold.capitalize()]) - max(a[ng], a[ng.capitalize()]),
    )


def section(rows, view):
    base = old.endpoint_summary(rows, view)
    arms = {}
    for field in ("lower_margin", "case_max_margin"):
        m = [view[r["id"]][field] for r in rows]
        arms[field] = dict(
            target=sum(x > 0 for x in m),
            tie=sum(x == 0 for x in m),
            neighbor=sum(x < 0 for x in m),
            mean=sum(m) / len(m) if m else None,
        )
    return base | dict(
        first_step=arms, actual_first_roles=dict(Counter(view[r["id"]]["first_role"] for r in rows))
    )


def contrast(edges, view):
    counts = old.matched(edges, view)
    cells = Counter()
    for e in edges:
        a, b = (view[e[k]] for k in ("a", "b"))
        flags = a["label"] == "neighbor", b["label"] == "neighbor"
        cells[
            {
                (True, True): "both",
                (True, False): "a_only",
                (False, True): "b_only",
                (False, False): "neither",
            }[flags]
        ] += 1
    return counts | dict(
        neighbor_pair={k: cells[k] for k in ("both", "a_only", "b_only", "neither")}
    )


def summarize(rows, obs, tok):
    ids = [r["id"] for r in rows]
    need(
        len(ids) == len(set(ids)) == p.PLANNED and ids == [o["id"] for o in obs],
        "whole ordered observation panel",
    )
    view = {
        r["id"]: old.describe(r, o, tok) | decision(r, o, tok)
        for r, o in zip(rows, obs, strict=True)
    }
    need(not any(v["strict"] in old.UNKNOWN for v in view.values()), "invalid generated endpoint")
    idx = {r["id"]: r for r in rows}
    regions = {
        "all": rows,
        "focal": [r for r in rows if (r["l"], r["s"]) == (0, 1)],
        "nonfocal": [r for r in rows if (r["l"], r["s"]) != (0, 1)],
    }
    for r in rows:
        regions.setdefault(f"n{r['n']}b{r['b']}l{r['l']}s{r['s']}", []).append(r)
        if (r["l"], r["s"]) == (0, 1):
            for key in (
                r["group"],
                r["card"],
                r["content"],
                r["group"] + "/" + r["card"] + "/" + r["content"],
            ):
                regions.setdefault("focal/" + key, []).append(r)
    bins = {}
    edges = p.matches(rows)
    for e in edges:
        r = idx[e["a"]]
        axis = e["axis"]
        keys = ["all"]
        if axis in ("name", "content") and (r["l"], r["s"]) == (0, 1):
            keys += ["focal", "focal/" + (r["content"] if axis == "name" else r["card"])]
        if axis == "line" and r["s"] == 1:
            keys += ["slot2", "slot2/" + r["card"] + "/" + r["content"]]
        if axis == "content":
            keys += ["gold_changes:" + str(e["gold_changes"])]
        for k in keys:
            bins.setdefault(axis + "/" + k, []).append(e)
    sections = {k: section(rr, view) for k, rr in regions.items()}
    return dict(
        planned=p.PLANNED,
        observed=len(obs),
        counts={"all": sections["all"]["strict"]},
        sections=sections,
        contrasts={k: contrast(v, view) for k, v in bins.items()},
        endpoints=view,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
        workspace={"status": "FROZEN_NOT_EXECUTED", "paired_rows": p.PLANNED, "model_calls": 0},
    )


def audit(tok, source, terminal):
    raw = p.HERE / "furnace"
    pre = p.HERE / "preflight"
    manifest = (pre / "RAW_SHA256SUMS").read_text().splitlines()
    checks = {n: h for h, n in (s.split() for s in manifest)}
    need(
        len(checks) == len(manifest) == 8
        and set(checks) == {x.name for x in raw.iterdir()}
        and checks["FINISHED.json"] == terminal
        and all(sha((raw / n).read_bytes()) == h for n, h in checks.items()),
        "independent raw checksum manifest",
    )
    spec = importlib.util.spec_from_file_location("scientific_seal", p.HERE / "source_seal.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    seal = mod.seal(source)
    need(
        json.loads((pre / "PREIMPORT.json").read_bytes()) == seal
        and all(sha((ROOT / n).read_bytes()) == v for n, v in seal["source_hashes"].items()),
        "physical source seal",
    )
    end = json.loads((raw / "FINISHED.json").read_bytes())
    need(
        end["source_tree"] == mod.git("rev-parse", source + "^{tree}").decode().strip(),
        "Git head tree",
    )
    res = old.core.replay(
        raw,
        tok,
        expected_terminal_sha256=terminal,
        source=source,
        inputs=p,
        planned=p.PLANNED,
        terminal=p.FINISHED,
        report_fn=summarize,
    )
    return res | dict(
        source_files=len(seal["source_hashes"]),
        raw_manifest_sha256=sha((pre / "RAW_SHA256SUMS").read_bytes()),
    )


def literal_panel(rows, obs, report):
    def lit(x):
        return (
            "<code>"
            + html.escape(json.dumps(x, ensure_ascii=False), quote=False).replace("|", "&#124;")
            + "</code>"
        )

    by = {o["id"]: o for o in obs}
    out = [
        "# All 256 original-model replies",
        "",
        "One block per visible record; exact suffixes are JSON-quoted. "
        "Δ is the first-step lowercase gold-minus-neighbor logit, not a score.",
        "",
    ]
    for record in sorted({r["record"] for r in rows}):
        out += [
            "```text",
            record,
            "```",
            "",
            "| ID | Question | Gold | Neighbor | Suffix | Stop | Strict / color role | Δ |",
            "| --- | --- | --- | --- | --- | --- | --- | ---: |",
        ]
        for r in sorted((r for r in rows if r["record"] == record), key=lambda x: (x["n"], x["s"])):
            i = r["id"]
            o = by[i]
            v = report["endpoints"][i]
            out.append(
                "| "
                + " | ".join(
                    [
                        i,
                        r["question"],
                        lit(r["gold"]),
                        lit(r["neighbor"]),
                        lit(o["text"]),
                        o["stop_reason"],
                        v["strict"] + " / " + v["label"],
                        str(v["lower_margin"]),
                    ]
                )
                + " |"
            )
        out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--tokenizer", required=True, type=Path)
    cli.add_argument("--source", required=True)
    cli.add_argument("--terminal", required=True)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    tok = p.form.tokenizer(a.tokenizer)
    res = audit(tok, a.source, a.terminal)
    files = {
        "REPORT.json": json.dumps(res, sort_keys=True, indent=2, allow_nan=False) + "\n",
        "LITERALS.md": literal_panel(
            p.verified(tok), old.core.lines(p.HERE / "furnace/ROWS.jsonl"), res
        ),
    }
    if a.write:
        need(not any((p.HERE / n).exists() for n in files), "no replacement analysis")
        for n, data in files.items():
            with (p.HERE / n).open("x") as f:
                f.write(data)
    else:
        need(
            all((p.HERE / n).read_bytes() == data.encode() for n, data in files.items()),
            "analysis differs on replay",
        )
    print(
        json.dumps(
            dict(
                planned=res["planned"],
                observed=res["observed"],
                strict=res["counts"]["all"],
                workspace=res["workspace"],
            )
        )
    )
