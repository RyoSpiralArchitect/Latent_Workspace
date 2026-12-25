"""Audit both frozen overlap roles before comparing any triple; no model imports."""

import argparse
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_single_inline as inline  # noqa: E402
import v27_card_overlap as p  # noqa: E402
import v27_card_workspace_guards as workspace  # noqa: E402
from read_v27_crossover_layers import scores  # noqa: E402
from run_v27_binding_calibration import git, need, sha, write_new  # noqa: E402
from v27_card_first_decision import validate  # noqa: E402

ROUTES = ("inline", "workspace")
MEASURES = ("bare", "strict", "binding", "spelling", "binding_bal", "spelling_bal")


def describe(row, obs, tok):
    kind = inline.classify(row, obs, tok)
    need(kind not in ("invalid", "missing"), "invalid endpoint")
    dec = obs["first_decision"]
    validate(dec, obs, tok.get_vocab_size())
    need(dec["vocab_size"] == 32768, "native vocabulary")
    ids = obs["token_ids"]
    if row["memory_ids"]:
        need(
            obs["join_sha256"] == row["join_sha256"]
            and obs["route_witness"]
            == dict(
                cut=4,
                nonempty_memory_forwards=len(ids),
                first_query_sha256=p.base.token_hash(row["query_ids"]),
                memory_sha256=p.base.token_hash(row["memory_ids"]),
                query_tokens=len(row["query_ids"]),
                memory_tokens=len(row["memory_ids"]),
            ),
            "unproven delivery",
        )
    else:
        need("route_witness" not in obs, "unexpected workspace witness")
    word = obs["text"]
    gold, neighbor = row["gold"], row["neighbor"]
    if kind == "length":
        label = "length"
    elif word not in p.base.ALTERNATIVES:
        label = "non_bare"
    elif word.lower() == gold:
        label = "target"
    elif word.lower() == neighbor:
        label = "neighbor"
    else:
        label = "other_palette"
    return dict(
        text=word,
        tokens=ids,
        stop=obs["stop_reason"],
        label=label,
        bare=int(label == "target"),
        strict=int(ids == row["target_ids"]),
        first=dec["argmax_id"],
        ties=dec["top_ties"],
        **scores(dec["alternatives"], gold, neighbor),
    )


def audit(folder, tok, source, digest, *, parent=None):
    ws = parent is not None
    role = p.role(ws, **(parent or {}))
    expected = p.verified(tok)

    def summarize(rows, observations, tokenizer):
        need(len(rows) == len(observations) == p.PLANNED, "complete routes only")
        view = {}
        for row, obs, meta in zip(rows, observations, expected, strict=True):
            need(
                row["id"] == obs["id"] == meta["id"] and row["join_sha256"] == meta["join_sha256"],
                "wrong ordered pair",
            )
            view[row["id"]] = describe(meta | row, obs, tokenizer)
        return dict(counts={"all": dict(invalid=0, missing=0)}, view=view)

    opts = dict(source=source, expected_terminal_sha256=digest, report_fn=summarize)
    if ws:
        result = workspace.replay(folder, tok, panel=role, **opts)
    else:
        result = inline.replay(
            folder, tok, inputs=role, planned=p.PLANNED, terminal=role.FINISHED, **opts
        )
    need(sha((folder / "BODY_BEFORE.json").read_bytes()) == p.BODY, "historical graph")
    need(
        json.loads((folder / "FINISHED.json").read_bytes())["source_tree"]
        == git("rev-parse", source + "^{tree}"),
        "source tree",
    )
    return result


def section(triples):
    counts = {}
    for key in p.LEVELS:
        counts[key] = {}
        for mode in ROUTES:
            rows = [t[key][mode] for t in triples]
            counts[key][mode] = dict(
                n=len(rows),
                labels=dict(Counter(r["label"] for r in rows)),
                strict=sum(r["strict"] for r in rows),
                mean={k: statistics.mean(x[k] for x in rows) for k in MEASURES},
            )
    effects = {}
    for left, right in (("gold", "none"), ("neighbor", "none"), ("gold", "neighbor")):
        effect = {}
        for k in MEASURES:
            shifts = {m: [t[left][m][k] - t[right][m][k] for t in triples] for m in ROUTES}
            shifts["difference"] = [w - i for i, w in zip(*shifts.values(), strict=True)]
            effect[k] = {
                m: dict(
                    mean=statistics.mean(v),
                    positive=sum(x > 0 for x in v),
                    negative=sum(x < 0 for x in v),
                    tie=v.count(0),
                )
                for m, v in shifts.items()
            }
        effects[left + "_minus_" + right] = effect
    return dict(n_triples=len(triples), counts=counts, effects=effects)


def compare(rows, iv, wv):
    ids = [r["id"] for r in rows]
    need(len(set(ids)) == len(rows) == p.PLANNED and list(iv) == list(wv) == ids, "ordered census")
    triples = defaultdict(dict)
    for row in rows:
        rid = row["id"]
        triples[row["triplet"]][row["overlap"]] = dict(id=rid, inline=iv[rid], workspace=wv[rid])
    need(
        len(triples) == 384 and all(set(t) == set(p.LEVELS) for t in triples.values()),
        "whole triples only",
    )
    grouped = defaultdict(list)
    for row in rows:
        if row["overlap"] == "none":
            key = f"{row['card']}/line{row['line']}"
            for group in (key, key + "/" + row["owner"], key + "/other" + str(row["other_slot"])):
                grouped[group].append(triples[row["triplet"]])
    return dict(
        triples=dict(triples),
        sections={k: section(v) for k, v in grouped.items()},
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--inline-sha", required=True)
    ap.add_argument("--workspace-sha")
    ap.add_argument("--folder", type=Path, required=True)
    ap.add_argument("--report", type=Path)
    a = ap.parse_args()
    tokenizer = p.form.tokenizer(a.tokenizer)
    first = a.folder / "inline"
    ir = audit(first / "furnace", tokenizer, a.source, a.inline_sha)
    print("inline verified", len(ir["view"]))
    if a.workspace_sha:
        wr = audit(
            a.folder / "workspace" / "furnace",
            tokenizer,
            a.source,
            a.workspace_sha,
            parent=dict(former=first, terminal=a.inline_sha),
        )
        result = compare(p.verified(tokenizer), ir["view"], wr["view"])
        result.update(
            source=a.source,
            inline=a.inline_sha,
            workspace=a.workspace_sha,
            input_seal=sha(p.PLAN.read_bytes()),
        )
        if a.report:
            write_new(a.report, result)
        focus = result["sections"]["current pass/line1"]["effects"]["gold_minus_none"]
        print(json.dumps({k: focus[k] for k in ("bare", "binding")}, sort_keys=True))
    else:
        need(a.report is None, "no comparative report until both arms close")
