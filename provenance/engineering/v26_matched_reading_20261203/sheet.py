"""Read sealed holdout outputs only after an input-only eight-ID selection was recorded."""

import argparse
import gzip
import json
import subprocess
import sys
from pathlib import Path

from select_questions import HERE, ROOT, digest, frozen, inputs

DELTA = HERE.parent / "v26_generation_delta_20261203"
ORIGINAL = ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
CHOICE = "7e23550f9d1c5b07a4ce2b7e3b22485db686fb822fd1343e751f9e85ea5a0d2a"
CORPUS = "0084a9be40fc31f3cb142e7593d100f9aefb20704bd2376d6cbec0596a129e1f"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def records(data):
    return (json.loads(line) for line in data.splitlines())


def contexts(path, picked):
    body = path.read_bytes()
    need(digest(body) == CORPUS, "Expected the fixed SQuAD validation JSONL")
    all_rows = list(records(body))
    need(len(all_rows) == 10570, "validation census")
    source = {"squad:" + r["id"]: r for r in all_rows}
    rows, _ = inputs()
    byid = {r["id"]: r for r in rows}
    answers = []
    for rec in picked:
        i = rec["id"]
        it, orig = byid[i], source[i]
        donor = rows[it["wrong"]]
        need(
            orig["title"] == it["group"] == rec["article"]
            and orig["answers"] == it["golds"]
            and source[donor["id"]]["title"] == donor["group"] != it["group"],
            "authored item and fixed partner",
        )
        answers.append(
            dict(
                id=i,
                question=orig["question"].strip(),
                article=it["group"],
                wrong_article=donor["group"],
                wrong_partner_id=donor["id"],
                golds=it["golds"],
                routes={},
            )
        )
    return answers


def select_cells(data, cut, ids):
    ix = {}
    for r in records(data):
        if r["cut"] == cut and r["id"] in ids and r["route"] in ("right", "wrong"):
            key = (r["id"], r["route"])
            need(key not in ix, "duplicate")
            ix[key] = {
                k: r[k]
                for k in (
                    "text",
                    "answer",
                    "token_ids",
                    "stop_reason",
                    "generated_tokens",
                    "exact",
                    "contains",
                    "f1",
                )
            }
    return ix


def build(arms, source):
    need(arms in (("A",), ("A", "B")), "only fixed panel versions")
    picks = frozen()
    need(digest((HERE / "SELECTION.json").read_bytes()) == CHOICE, "reading selection pin")
    items = contexts(source, picks["selection"])
    ids = {r["id"] for r in items}
    sources = {}
    for arm in arms:
        # Verifies Phase A terminal, input and transfer identity, all paired
        # cells and 30,000 official score values, then matches the recorded summary bytes.
        subprocess.run(
            [sys.executable, "-B", str(DELTA / "replay.py"), arm], check=True, capture_output=True
        )
        res = json.loads((DELTA / f"RESULT_{arm}.json").read_bytes())
        cut = {"A": 4, "B": 8}[arm]
        base_by_route = {}
        for k in ("squad_right", "squad_wrong"):
            body = gzip.decompress((ORIGINAL / k / "cells.jsonl.gz").read_bytes())
            need(digest(body) == res["base_sha256"][k], "replayed original bytes")
            cells = select_cells(body, cut, ids)
            need(not (cells.keys() & base_by_route.keys()), "duplicate original row")
            base_by_route.update(cells)
        raw = gzip.decompress((DELTA / f"MAIN_{arm}.jsonl.gz").read_bytes())
        need(digest(raw) == res["trained_uncompressed_sha256"], "replayed trained bytes")
        ft = select_cells(raw, cut, ids)
        need(
            set(ft) == set(base_by_route) == {(i, r) for i in ids for r in ("right", "wrong")},
            "selected census",
        )
        sources[arm] = {"base_files_sha256": res["base_sha256"], "trained_file_sha256": digest(raw)}
        for item in items:
            for route in ("right", "wrong"):
                r = item["routes"].setdefault(route, {})
                key = (item["id"], route)
                r[f"original_at_{cut}"] = base_by_route[key]
                r[f"trained_{arm}_at_{cut}"] = ft[key]
    return dict(
        selection_sha256=CHOICE,
        question_source_sha256=CORPUS,
        input_sha256=picks["input_sha256"],
        arms=list(arms),
        sources=sources,
        rows=items,
    )


def render(data):
    parts = [
        "# Eight matched SQuAD questions — " + "/".join(data["arms"]),
        "Input-only selection, not typical examples or a score. Original and trained responses "
        "are matched at the same cut. JSON quotes/escapes below preserve literal whitespace. "
        "EOS vs length refers to the registered 32-token greedy cap. The gold belongs to the "
        "original article even in the wrong-passage condition. Full token IDs and registered "
        "scores are in the companion JSON. See [selection and source credit](README.md).",
    ]
    for n, item in enumerate(data["rows"], 1):
        parts.extend(
            [
                f"## {n}. {item['question']}",
                f"Right article: {item['article']} · "
                f"wrong article: {item['wrong_article']} · ID: `{item['id']}`",
                "Reference alternatives (original order): "
                + json.dumps(item["golds"], ensure_ascii=False),
            ]
        )
        for route, variants in item["routes"].items():
            parts.append("**" + route.capitalize() + " passage**")
            lines = []
            for model, r in variants.items():
                s = json.dumps(r["text"], ensure_ascii=False)
                lines.append(f"{model} [{r['stop_reason']}, {r['generated_tokens']} tokens]: {s}")
            parts.append("```text\n" + "\n".join(lines) + "\n```")
    return "\n\n".join(parts) + "\n"


def keep(path, data, record):
    if record and not path.exists():
        with path.open("xb") as fp:
            fp.write(data)
    need(data == path.read_bytes(), f"mismatched reading sheet: {path.name}")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("panel", choices=["A", "AB"])
    cli.add_argument("--squad-jsonl", type=Path, required=True)
    cli.add_argument("--record", action="store_true")
    args = cli.parse_args()
    sheet = build(tuple(args.panel), args.squad_jsonl)
    json_bytes = (json.dumps(sheet, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()
    keep(HERE / f"READING_{args.panel}.json", json_bytes, args.record)
    keep(HERE / f"READING_{args.panel}.md", render(sheet).encode(), args.record)
    print("Matched reading sheet verified:", args.panel, len(sheet["rows"]), "questions")
