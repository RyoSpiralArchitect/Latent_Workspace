"""Offline endpoint and matched-edge readout. Only exact lowercase EOS earns primary credit."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_single_inline as core  # noqa: E402
import v27_card_slot_panel as panel  # noqa: E402
from run_v27_binding_calibration import need  # noqa: E402

UNKNOWN = {"invalid", "missing"}
LABELS = ("target", "neighbor", "other_only", "absent", "no_bare_color", "invalid", "missing")


def describe(row, obs, tok):
    strict = core.classify(row, obs, tok)
    word = None
    if strict in UNKNOWN or strict == "length":
        surface = strict
    else:
        text = obs["text"]
        words = {c.capitalize(): c for c in panel.PALETTE}
        if text in panel.PALETTE:
            word, surface = text, "lowercase_palette"
        elif text in words:
            word, surface = words[text], "initial_cap_palette"
        else:
            surface = "other_word" if strict == "other_bare_word" else "other_eos_text"
    roles = {row["gold"]: "target", **{row[k]: k for k in ("neighbor", "other_only", "absent")}}
    need(len(roles) == 4 and set(roles) == set(panel.PALETTE), "disjoint record roles")
    label = strict if strict in UNKNOWN else (roles[word] if word is not None else "no_bare_color")
    return dict(id=row["id"], strict=strict, surface=surface, word=word, label=label)


def counts(items, keys):
    tally = Counter(items)
    return {k: tally[k] for k in keys}


def endpoint_summary(rows, view):
    rr = [view[r["id"]] for r in rows]
    return dict(
        planned=len(rows),
        strict=counts((r["strict"] for r in rr), core.CATEGORIES),
        surface=dict(Counter(r["surface"] for r in rr)),
        labels=counts((r["label"] for r in rr), LABELS),
        neighbor_also_on_other=sum(
            not r["gold_shared"] and view[r["id"]]["label"] == "neighbor" for r in rows
        ),
        neighbor_unique_to_queried_card=sum(
            r["gold_shared"] and view[r["id"]]["label"] == "neighbor" for r in rows
        ),
    )


def matched(edges, view):
    ss = Counter()
    trans = Counter()
    for e in edges:
        a, b = (view[e[k]] for k in ("a", "b"))
        trans[a["label"] + "->" + b["label"]] += 1
        if any(t["strict"] in UNKNOWN for t in (a, b)):
            ss["invalid_or_missing"] += 1
            continue
        x, y = (v["strict"] == "exact" for v in (a, b))
        ss[
            {
                (True, True): "both_exact",
                (True, False): "exact_lost",
                (False, True): "exact_gained",
                (False, False): "neither_exact",
            }[(x, y)]
        ] += 1
        if a["word"] is None or b["word"] is None:
            ss["at_least_one_noncolor"] += 1
            continue
        ss["both_bare"] += 1
        ss["same_bare" if a["word"] == b["word"] else "different_bare"] += 1
    keys = (
        "both_exact",
        "exact_lost",
        "exact_gained",
        "neither_exact",
        "invalid_or_missing",
        "both_bare",
        "at_least_one_noncolor",
        "same_bare",
        "different_bare",
    )
    return dict(
        planned=len(edges),
        **{k: ss[k] for k in keys},
        both_target=trans["target->target"],
        both_neighbor=trans["neighbor->neighbor"],
        target_to_neighbor=trans["target->neighbor"],
        neighbor_to_target=trans["neighbor->target"],
        transitions=dict(sorted(trans.items())),
    )


def summarize(rows, observations, tok):
    named = {o["id"]: o for o in observations}
    idx = {r["id"]: r for r in rows}
    need(
        len(named) == len(observations) and named.keys() <= idx.keys(),
        "duplicate or unexpected observation",
    )
    view = {i: describe(r, named.get(i), tok) for i, r in idx.items()}
    by = defaultdict(list)
    for r in rows:
        for k in ("group", "card", "position", "line", "card_line", "gold_shared"):
            by[f"{k}:{r[k]}"].append(r)
        by[f"address:{r['card']}:{r['position']}"].append(r)
        by[f"order_address:{r['line']}:{r['card']}:{r['position']}"].append(r)
    edges = panel.make_edges(rows)
    groups = defaultdict(list)
    for e in edges:
        r = idx[e["a"]]
        for k in (
            e["axis"],
            f"{e['axis']}/group:{r['group']}",
            f"{e['axis']}/address:{r['card']}:{r['position']}",
            f"{e['axis']}/line:{r['line']}",
        ):
            groups[k].append(e)
    allrows = endpoint_summary(rows, view)
    return dict(
        planned=len(rows),
        observed=len(named),
        counts={"all": allrows["strict"] | {"planned": len(rows)}},
        all=allrows,
        strata={k: endpoint_summary(v, view) for k, v in sorted(by.items())},
        contrasts={k: matched(v, view) for k, v in sorted(groups.items())},
        endpoints=list(view.values()),
        source_groups=len(panel.GROUPS),
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def replay(folder, tok, source, terminal_sha):
    return core.replay(
        folder,
        tok,
        expected_terminal_sha256=terminal_sha,
        source=source,
        inputs=panel,
        planned=panel.PLANNED,
        terminal=panel.FINISHED,
        report_fn=summarize,
    )


def literal_view(report, rows, obs):
    by = {r["id"]: r for r in obs}
    labs = {r["id"]: r for r in report["endpoints"]}
    lines = [
        "# All 128 card-slot replies",
        "",
        "One visible record per block. Gold, neighbor and literal suffix are JSON strings. "
        "Only exact lowercase EOS earns credit. Case and color-role tags are separate.",
        "",
    ]
    last = None
    for r in rows:
        if last != r["unit"]:
            last = r["unit"]
            lines += [
                "## " + last,
                "",
                "```text",
                r["record"],
                "```",
                "",
                "| Question | Gold | Neighbor | Actual suffix | Stop | Strict | Bare-color role |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        o = by[r["id"]]

        def literal(s):
            return (
                "<code>"
                + html_escape(json.dumps(s, ensure_ascii=False)).replace("|", "&#124;")
                + "</code>"
            )

        lines.append(
            "| "
            + " | ".join(
                [
                    r["question"],
                    literal(r["gold"]),
                    literal(r["neighbor"]),
                    literal(o["text"]),
                    o["stop_reason"],
                    labs[r["id"]]["strict"],
                    labs[r["id"]]["label"],
                ]
            )
            + " |"
        )
        if r["position"] == "second" and r["card"] == "current pass":
            lines.append("")
    return "\n".join(lines) + "\n"


def html_escape(s):
    from html import escape

    return escape(s, quote=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", type=Path, required=True)
    p.add_argument("--source", required=True)
    p.add_argument("--terminal-sha256", required=True)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--write-report", type=Path)
    p.add_argument("--write-literals", type=Path)
    a = p.parse_args()
    tok = panel.form.tokenizer(a.tokenizer)
    report = replay(a.folder, tok, a.source, a.terminal_sha256)
    if a.write_report:
        with a.write_report.open("x") as f:
            f.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    if a.write_literals:
        with a.write_literals.open("x") as f:
            f.write(literal_view(report, panel.verified(tok), core.lines(a.folder / "ROWS.jsonl")))
    print(
        json.dumps(
            dict(
                rows=report["all"],
                pairs={k: report["contrasts"][k] for k in panel.AXES},
                generated_tokens=report["generated_tokens"],
            ),
            sort_keys=True,
        )
    )
