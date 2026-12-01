#!/usr/bin/env python3
"""Freeze V26 Phase B's rows: guard, partition, selection, distillation pairs and panel.

Tokenizer only (docs/v26/PHASE_B.md, Data): no model class, no weights, no score.
The recipe is ``configs/v26/PHASE_B_FT_01.json``'s ``rows`` section, which must equal
``APPROVED`` exactly (``validate_recipe``). In order:

1. ``load_sources``: the BoolQ and SQuAD v1.1 train exports, Phase A's BoolQ and SQuAD
   validation files (paths and pins from the Phase A plan) and the MMLU-570 and
   MMLU-Pro-280 item files. Every file's bytes are hashed before parsing; its row
   count, size and exact record schema are checked after. A SQuAD train row without
   exactly one nonempty gold stops the run.
2. ``guard``, before any rendering: passage groups (BoolQ) or article groups (SQuAD),
   ``contamination.exclusions`` against the recipe's references, then the kept groups'
   hash partition into ``v1_reserve`` / ``panel`` / ``train``. The reserve's rows are
   never rendered or stored; only their group ids appear in ``partition``.
3. ``eligible`` (train bucket only): memory at most 128 tokens, student and teacher
   rows (prompt plus answer) and the closed prompt at most 256, a SQuAD gold of 1 to 15
   tokens. ``select``: one question per passage (lowest question rank), ordered by the
   select rank; the two canaries (longest memory, then longest answer) come first, then
   D-train and D-dev from the remainder.
4. ``pairs``: ``natural_rows.distillation_pair`` per selected item, in bank order, and
   the ``distillation_targets.student_registry`` that binds them.
5. ``panel`` (panel bucket only): Phase A's item format at Phase A's bounds, with
   ``natural_memory.wrong_partners``.

``write_bundle`` writes ``INPUTS.json.gz`` (canonical, gzip mtime 0) and
``MANIFEST.json`` (no text) into a new folder; ``read_bundle`` rechecks a bundle
against the recipe and the current sources and returns its data.
"""

from __future__ import annotations

import argparse
import copy
import gzip
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from latent_workspace import contamination as cg  # noqa: E402
from latent_workspace import distillation_targets as dt  # noqa: E402
from latent_workspace import execution as ex  # noqa: E402
from latent_workspace import natural_memory as nm  # noqa: E402
from latent_workspace import natural_rows as nr  # noqa: E402

PLAN = "configs/v26/PHASE_B_FT_01.json"
RECIPE_SCHEMA = "ltws-v26-phase-b-rows-recipe-01"
INPUTS_SCHEMA = "ltws-v26-phase-b-rows-v1"
MANIFEST_SCHEMA = "ltws-v26-phase-b-rows-manifest-v1"
INPUTS = "INPUTS.json.gz"
MANIFEST = "MANIFEST.json"
SOURCES = [
    "scripts/prepare_v26_phase_b_rows.py",
    "src/latent_workspace/natural_rows.py",
    "src/latent_workspace/contamination.py",
    "src/latent_workspace/natural_memory.py",
    "src/latent_workspace/native_evaluation.py",
    "src/latent_workspace/distillation_targets.py",
    "configs/v26/DEPTH_SWEEP_01.json",
    "configs/v22/FULL_FT_RECOVERY_01.json",
    "configs/v16/population_20261015/mmlu.json",
    "configs/v23/mmlu_pro01_20261022/PANEL.json.gz",
]
_DATA = "/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-data01-20261201"
APPROVED = {
    "schema": RECIPE_SCHEMA,
    "tokenizer_plan": "configs/v22/FULL_FT_RECOVERY_01.json",
    "expected_runtime": {"python": "3.12.14", "transformers": "5.15.0"},
    "train": {
        "boolq": {
            "path": f"{_DATA}/boolq_train.jsonl",
            "sha256": "1e22c024d1dce981a007bd5917f53b1f8ac9f385d56bb84987d56a9705d9dc7e",
            "bytes": 6349485,
            "rows": 9427,
            "dataset": "google/boolq",
            "revision": "35b264d03638db9f4ce671b711558bf7ff0f80d5",
            "split": "train",
            "license": "cc-by-sa-3.0",
        },
        "squad": {
            "path": f"{_DATA}/squad_v1_train.jsonl",
            "sha256": "bca6fab7b62639f645ffedcebc61367066844e2ef27c7969a26ee6e0a961790d",
            "bytes": 82970240,
            "rows": 87599,
            "dataset": "rajpurkar/squad",
            "config": "plain_text",
            "revision": "7b6d24c440a36b6815f21b70d25016731768db1f",
            "split": "train",
            "license": "cc-by-sa-4.0",
        },
        "export": {
            "path": "scripts/export_v26_train.py",
            "sha256": "1659854fd7f4241cf4267fd34f7e561ee12321ab6ba572852a34fcd302092fe7",
        },
    },
    "validation_plan": "configs/v26/DEPTH_SWEEP_01.json",
    "validation_plan_sha256": "a58e677c84a22f6b96be838e754ee845995fe21a434d57596fc6bd8ebab573b2",
    "mmlu570": {
        "path": "configs/v16/population_20261015/mmlu.json",
        "sha256": "e4a12c6749e8c691b63a6e2ddc2f097ff9346694145c1e884433751046254ce9",
        "items": 570,
    },
    "mmlu_pro280": {
        "path": "configs/v23/mmlu_pro01_20261022/PANEL.json.gz",
        "sha256": "ae7e7457f82f8f903be3dcbab6c3a93b1ef0eef86c0128911e8be49122de887b",
        "items": 280,
    },
    "references": {
        "boolq": [
            "boolq_validation",
            "squad_validation_contexts",
            "squad_train_contexts",
            "mmlu570",
            "mmlu_pro280",
        ],
        "squad": [
            "boolq_validation",
            "squad_validation_contexts",
            "boolq_train_passages",
            "mmlu570",
            "mmlu_pro280",
        ],
    },
    "reference_texts": {
        "boolq_validation": "every row's passage, then every row's question",
        "squad_validation_contexts": "every row's context",
        "squad_train_contexts": "every SQuAD train row's context",
        "boolq_train_passages": "every BoolQ train row's passage",
        "mmlu570": (
            "every item's question, then every item's question + '\\n' + '\\n'.join(choices)"
        ),
        "mmlu_pro280": (
            "every row's question, then every row's question + '\\n' + '\\n'.join(options)"
        ),
    },
    "groups": {
        "boolq": "contamination.passage_groups(passages)",
        "squad": "contamination.article_groups(titles, contexts)",
    },
    "members": {"boolq": ["passage", "question"], "squad": ["context", "question"]},
    "ids": {"boolq": "boolq-train:{index}", "squad": "squad-train:{id}"},
    "rank_prefixes": {
        "question": "v26-phaseb-question:",
        "select": "v26-phaseb-select:",
        "panel": "v26-phaseb-panel:",
    },
    "partition_prefix": "v26-phaseb-part:",
    "bounds": {"max_memory_tokens": 128, "max_query_tokens": 256},
    "panel_bounds": {"max_memory_tokens": 1536, "max_query_tokens": 1792},
    "squad_answer_tokens": 15,
    "squad_golds": 1,
    "counts": {
        "d_train": {"boolq": 768, "squad": 768},
        "d_dev": {"boolq": 128, "squad": 128},
        "canary": {"boolq": 2, "squad": 2},
    },
    "canary_rule": ["longest_memory", "longest_answer"],
    "panel": {"boolq": "all", "squad": 1000},
    "bank_order": [
        "d_train:boolq",
        "d_train:squad",
        "d_dev:boolq",
        "d_dev:squad",
        "canary:boolq",
        "canary:squad",
    ],
    "vocabulary": 32768,
}
DATASETS = ("boolq", "squad")
SELECTIONS = nr.SELECTIONS  # d_train, d_dev, canary
CANARY_RULES = ("longest_memory", "longest_answer")
SOURCE_NAMES = (
    "boolq_train",
    "squad_train",
    "boolq_validation",
    "squad_validation",
    "mmlu570",
    "mmlu_pro280",
)
SCHEMAS = dict(
    boolq_train={"answer", "index", "passage", "question"},
    squad_train={"answers", "context", "id", "question", "title"},
    boolq_validation={"answer", "passage", "question"},
    squad_validation={"answers", "context", "id", "question", "title"},
)
_INPUT_KEYS = {
    "schema",
    "recipe_sha256",
    "tokenizer",
    "runtime",
    "sources",
    "guard",
    "partition",
    "pairs",
    "keys",
    "registry",
    "panel",
    "audit",
}
_MANIFEST_KEYS = {"schema", "recipe_sha256", "files", "source", "audit"}
_PANEL_KEYS = {
    "boolq": {"id", "group", "memory_ids", "prompts", "label", "wrong", "source_sha256"},
    "squad": {"id", "group", "memory_ids", "prompts", "golds", "wrong", "source_sha256"},
}


# -- recipe --------------------------------------------------------------------------


def _at(root, path):
    """A repo-relative path under ``root``; an absolute one (tests, Furnace data) as is."""
    return Path(root) / path


def validate_recipe(recipe, *, root=ROOT):
    """The frozen recipe, exactly (types included), and its repo-pinned inputs and exporter."""
    ex.require(
        type(recipe) is dict and ex.canonical(recipe) == ex.canonical(APPROVED),
        "Phase B rows recipe differs from the approved recipe",
    )
    ex.require(
        ex.plan_hash(ex.read(_at(root, recipe["validation_plan"])))
        == recipe["validation_plan_sha256"],
        "Phase A plan identity",
    )
    for name in ("mmlu570", "mmlu_pro280"):
        spec = recipe[name]
        ex.require(ex.digest(_at(root, spec["path"])) == spec["sha256"], f"Pinned {name} file")
    export = recipe["train"]["export"]
    ex.require(
        ex.digest(_at(root, export["path"])) == export["sha256"], "Pinned train exporter file"
    )
    return recipe


def _shape(recipe):
    """Any recipe a builder runs: the approved keys and schema (values may be a test's)."""
    ex.require(
        type(recipe) is dict
        and set(recipe) == set(APPROVED)
        and recipe["schema"] == RECIPE_SCHEMA
        and tuple(recipe["canary_rule"]) == CANARY_RULES
        and recipe["panel"]["boolq"] == "all"
        and type(recipe["panel"]["squad"]) is int
        and recipe["panel"]["squad"] > 0
        and recipe["squad_golds"] == 1
        and recipe["squad_answer_tokens"] == nr.SQUAD_ANSWER_TOKENS
        and recipe["partition_prefix"] == cg.PARTITION_PREFIX
        and set(recipe["references"]) == set(DATASETS)
        and all(n in recipe["reference_texts"] for v in recipe["references"].values() for n in v)
        and [b.split(":") for b in recipe["bank_order"]]
        == [[s, d] for s in SELECTIONS for d in DATASETS]
        and all(recipe["counts"]["canary"][d] == len(CANARY_RULES) for d in DATASETS),
        "Phase B rows recipe shape",
    )
    return recipe


# -- sources -------------------------------------------------------------------------


def _pinned_bytes(path, sha256, what, *, size=None):
    raw = Path(path).read_bytes()
    ex.require(hashlib.sha256(raw).hexdigest() == sha256, f"Pinned bytes: {what}")
    ex.require(size is None or len(raw) == size, f"Pinned size: {what}")
    return raw


def _jsonl(raw, what):
    text = raw.decode("utf-8")
    ex.require(text.endswith("\n"), f"{what}: newline-terminated JSONL")
    # One object per "\n"-separated line: never str.splitlines, which would also split
    # inside a JSON string holding a raw U+2028 or U+2029.
    return [json.loads(line) for line in text[:-1].split("\n")]


def _text(value):
    return type(value) is str and value.strip() != ""


def _check_rows(name, rows, recipe):
    ex.require(
        all(type(r) is dict and set(r) == SCHEMAS[name] for r in rows), f"{name}: record schema"
    )
    ex.require(all(_text(r["question"]) for r in rows), f"{name}: every question is nonempty text")
    if name.startswith("boolq"):
        ex.require(
            all(_text(r["passage"]) and type(r["answer"]) is bool for r in rows),
            f"{name}: nonempty passages and bool answers",
        )
    else:
        ex.require(
            all(_text(r[k]) for r in rows for k in ("context", "id", "title")),
            f"{name}: nonempty contexts, ids and titles",
        )
        ex.require(
            all(type(r["answers"]) is list and r["answers"] for r in rows)
            and all(_text(a) for r in rows for a in r["answers"]),
            f"{name}: nonempty gold answers",
        )
        ex.require(len({r["id"] for r in rows}) == len(rows), f"{name}: unique ids")
    if name == "boolq_train":
        ex.require(
            all(type(r["index"]) is int and r["index"] == i for i, r in enumerate(rows)),
            "boolq_train: index is the line number",
        )
    if name == "squad_train":
        ex.require(
            all(len(r["answers"]) == recipe["squad_golds"] for r in rows),
            f"squad_train: exactly {recipe['squad_golds']} gold answer per question",
        )


def load_sources(recipe, *, root=ROOT):
    """The six inputs as ``dict(texts={name: rows}, files={name: pin record})``.

    Bytes are hashed before parsing; counts, sizes and schemas are checked after.
    """
    _shape(recipe)
    phase_a = ex.read(_at(root, recipe["validation_plan"]))
    ex.require(ex.plan_hash(phase_a) == recipe["validation_plan_sha256"], "Phase A plan identity")
    specs = dict(
        boolq_train=recipe["train"]["boolq"],
        squad_train=recipe["train"]["squad"],
        boolq_validation=phase_a["data"]["boolq"],
        squad_validation=phase_a["data"]["squad"],
    )
    texts, files = {}, {}
    for name, spec in specs.items():
        raw = _pinned_bytes(spec["path"], spec["sha256"], name, size=spec.get("bytes"))
        rows = _jsonl(raw, name)
        ex.require(len(rows) == spec["rows"], f"Pinned rows: {name}")
        _check_rows(name, rows, recipe)
        texts[name] = rows
        files[name] = dict(path=spec["path"], sha256=spec["sha256"], bytes=len(raw), rows=len(rows))
    for name in ("mmlu570", "mmlu_pro280"):
        spec = recipe[name]
        raw = _pinned_bytes(_at(root, spec["path"]), spec["sha256"], name)
        if name == "mmlu570":
            items = json.loads(raw)
            field = "choices"
            ex.require(
                type(items) is list
                and all(type(i) is dict and len(i.get("choices", ())) == 4 for i in items),
                "mmlu570: a list of items with 4 choices each",
            )
        else:
            panel = json.loads(gzip.decompress(raw))
            ex.require(type(panel) is dict and type(panel.get("rows")) is list, "mmlu_pro280")
            items, field = panel["rows"], "options"
        ex.require(len(items) == spec["items"], f"Pinned items: {name}")
        ex.require(
            all(
                type(i) is dict
                and _text(i.get("question"))
                and type(i.get(field)) is list
                and i[field]
                and all(type(c) is str for c in i[field])
                for i in items
            ),
            f"{name}: questions and {field}",
        )
        texts[name] = items
        files[name] = dict(
            path=spec["path"], sha256=spec["sha256"], bytes=len(raw), rows=len(items)
        )
    return dict(texts=texts, files=files)


# -- guard ---------------------------------------------------------------------------


def _reference_texts(name, texts):
    if name == "boolq_validation":
        rows = texts["boolq_validation"]
        return [r["passage"] for r in rows] + [r["question"] for r in rows]
    if name == "squad_validation_contexts":
        return [r["context"] for r in texts["squad_validation"]]
    if name == "squad_train_contexts":
        return [r["context"] for r in texts["squad_train"]]
    if name == "boolq_train_passages":
        return [r["passage"] for r in texts["boolq_train"]]
    if name in ("mmlu570", "mmlu_pro280"):
        field = "choices" if name == "mmlu570" else "options"
        items = texts[name]
        return [i["question"] for i in items] + [
            i["question"] + "\n" + "\n".join(i[field]) for i in items
        ]
    raise ValueError(f"Unknown reference {name!r}")


def references(dataset, sources, recipe):
    """The dataset's references, in the recipe's priority order, as ``{name: texts}``."""
    return {
        name: _reference_texts(name, sources["texts"]) for name in recipe["references"][dataset]
    }


def _train(dataset, sources):
    return sources["texts"][f"{dataset}_train"]


def guard(sources, recipe):
    """Per dataset: each train row's group, the exclusions and the kept groups' partition.

    Runs before any rendering; ``exclusions["sha256"]`` freezes it.
    """
    out = {}
    for dataset in DATASETS:
        rows = _train(dataset, sources)
        passage, other = recipe["members"][dataset]
        expected = ("passage" if dataset == "boolq" else "context", "question")
        ex.require((passage, other) == expected, "Guard members")
        if dataset == "boolq":
            group_of_row = cg.passage_groups([r["passage"] for r in rows])
        else:
            group_of_row = cg.article_groups(
                [r["title"] for r in rows], [r["context"] for r in rows]
            )
        groups = {}
        for row, group in zip(rows, group_of_row, strict=True):
            groups.setdefault(group, []).extend((row[passage], row[other]))
        excluded = cg.exclusions(dataset, groups, references(dataset, sources, recipe))
        dropped = {e["group"] for e in excluded["excluded"]}
        kept = sorted(g for g in groups if g not in dropped)
        out[dataset] = dict(
            group_of_row=group_of_row, exclusions=excluded, partition=cg.partition(dataset, kept)
        )
    return out


# -- selection -----------------------------------------------------------------------


def rank(prefix, dataset, x):
    """``sha256(prefix + dataset + ":" + x)``, hex: every Phase B hash rank."""
    return hashlib.sha256((prefix + dataset + ":" + x).encode()).hexdigest()


def _row_id(dataset, row, recipe):
    template = recipe["ids"][dataset]
    return (
        template.format(index=row["index"]) if dataset == "boolq" else template.format(id=row["id"])
    )


def _question(dataset, question):
    return nr.boolq_question(question) if dataset == "boolq" else nr.squad_question(question)


def _source(dataset, row):
    """A row's raw question, passage and answer (BoolQ bool, the SQuAD gold string)."""
    if dataset == "boolq":
        return dict(question=row["question"], passage=row["passage"], answer=row["answer"])
    return dict(question=row["question"], passage=row["context"], answer=row["answers"][0])


def _bucket_rows(dataset, rows, guard_d, bucket):
    partition = guard_d["partition"]
    return [
        (row, group)
        for row, group in zip(rows, guard_d["group_of_row"], strict=True)
        if partition.get(group) == bucket
    ]


def eligible(tokenizer, dataset, rows, guard, recipe):
    """Train-bucket questions that fit Phase B's bounds, with their token lengths.

    ``guard`` is this dataset's entry of ``guard()``. Memory ``Passage: {passage}`` at
    most ``bounds.max_memory_tokens``; the latent and inline prompts plus the answer and
    the closed prompt at most ``bounds.max_query_tokens``; a SQuAD gold body of 1 to
    ``squad_answer_tokens`` tokens (a filter here, never an exception). Prompts are
    rendered at the panel (Phase A) bounds so in-range text never raises.
    """
    bounds, panel_bounds = recipe["bounds"], recipe["panel_bounds"]
    memory_of, out = {}, []
    for row, group in _bucket_rows(dataset, rows, guard, "train"):
        src = _source(dataset, row)
        passage = src["passage"]
        if passage not in memory_of:
            memory_of[passage] = len(
                tokenizer.encode(
                    nr.RENDERING["memory"].format(passage=passage), add_special_tokens=False
                )
            )
        memory = memory_of[passage]
        if memory > bounds["max_memory_tokens"]:
            continue
        if dataset == "boolq":
            answer = 2
        else:
            body = len(tokenizer.encode(" " + src["answer"].strip(), add_special_tokens=False))
            if not 0 < body <= recipe["squad_answer_tokens"]:
                continue
            answer = len(nr.squad_answer_ids(tokenizer, src["answer"]))
        entry = nr.item(
            tokenizer,
            nr.RENDERING,
            kind=dataset,
            question=_question(dataset, src["question"]),
            passage=passage,
            bounds=panel_bounds,
        )
        ex.require(len(entry["memory_ids"]) == memory, "Memory length is the cached one")
        prompts = entry["prompts"]
        student, teacher = len(prompts["latent"]) + answer, len(prompts["inline"]) + answer
        limit = bounds["max_query_tokens"]
        if student > limit or teacher > limit or len(prompts["closed"]) > limit:
            continue
        out.append(
            dict(
                id=_row_id(dataset, row, recipe),
                kind=dataset,
                group=group,
                passage=passage,
                question=src["question"],
                answer=src["answer"],
                memory_tokens=memory,
                student_tokens=student,
                teacher_tokens=teacher,
                answer_tokens=answer,
            )
        )
    return out


def select(candidates, dataset, recipe):
    """One question per passage, hash-ordered; the canaries first, then D-train and D-dev.

    Returns ``dict(d_train, d_dev, canary)`` and, as ``eligible``, the candidate
    questions and distinct passages before the canaries are taken.
    """
    prefixes, counts = recipe["rank_prefixes"], recipe["counts"]
    ex.require(len({c["id"] for c in candidates}) == len(candidates), "Unique candidate ids")
    best = {}
    for c in candidates:
        key = (rank(prefixes["question"], dataset, c["id"]), c["id"])
        if c["passage"] not in best or key < best[c["passage"]][0]:
            best[c["passage"]] = (key, c)
    pool = sorted(
        (c for _, c in best.values()),
        key=lambda c: (rank(prefixes["select"], dataset, c["id"]), c["id"]),
    )
    need = sum(counts[s][dataset] for s in SELECTIONS)
    ex.require(len(pool) >= need, f"{dataset}: {len(pool)} eligible passages; {need} needed")
    order = {c["id"]: i for i, c in enumerate(pool)}
    first = max(pool, key=lambda c: (c["memory_tokens"], c["student_tokens"], -order[c["id"]]))
    rest = [c for c in pool if c is not first]
    second = max(rest, key=lambda c: (c["answer_tokens"], c["teacher_tokens"], -order[c["id"]]))
    rest = [c for c in rest if c is not second]
    n_train, n_dev = counts["d_train"][dataset], counts["d_dev"][dataset]
    return dict(
        d_train=rest[:n_train],
        d_dev=rest[n_train : n_train + n_dev],
        canary=[first, second],
        eligible=dict(questions=len(candidates), passages=len(pool)),
    )


def pairs(tokenizer, selection_by_dataset, recipe):
    """Every selected item's distillation pair in bank order, its registry and forecast."""
    out = []
    for block in recipe["bank_order"]:
        selection, dataset = block.split(":")
        items = selection_by_dataset[dataset][selection]
        ex.require(len(items) == recipe["counts"][selection][dataset], f"{block} count")
        for c in items:
            pair = nr.distillation_pair(
                tokenizer,
                kind=dataset,
                key=c["id"],
                group=c["group"],
                selection=selection,
                question=c["question"],
                passage=c["passage"],
                answer=c["answer"],
                bounds=recipe["bounds"],
            )
            ex.require(
                (
                    len(pair["student"]["memory_ids"]),
                    len(pair["student"]["input_ids"]),
                    len(pair["teacher"]["input_ids"]),
                    len(pair["answer_ids"]),
                )
                == (
                    c["memory_tokens"],
                    c["student_tokens"],
                    c["teacher_tokens"],
                    c["answer_tokens"],
                ),
                "The pair has its candidate's lengths",
            )
            out.append(pair)
    registry = _registry(out, recipe)
    return out, registry, dt.forecast(registry)


def _registry(pair_list, recipe):
    return dt.student_registry(
        [
            {
                "student": p["student"],
                "teacher": p["teacher"],
                "student_positions": p["position_map"]["student"],
                "teacher_positions": p["position_map"]["teacher"],
            }
            for p in pair_list
        ],
        vocabulary=recipe["vocabulary"],
    )


# -- replication panel ---------------------------------------------------------------


def panel(tokenizer, sources, guard, recipe):
    """Phase A-format items from the panel bucket, with wrong partners in other groups.

    BoolQ: every panel-bucket question, in train-file order. SQuAD: the lowest-ranked
    ``panel.squad`` panel-bucket questions by the panel rank, then sorted by id.
    """
    out = {}
    for dataset in DATASETS:
        chosen = [
            (_row_id(dataset, row, recipe), row, group)
            for row, group in _bucket_rows(
                dataset, _train(dataset, sources), guard[dataset], "panel"
            )
        ]
        if dataset == "squad":
            n = recipe["panel"]["squad"]
            prefix = recipe["rank_prefixes"]["panel"]
            ex.require(len(chosen) >= n, f"squad: {len(chosen)} panel questions; {n} needed")
            chosen = sorted(chosen, key=lambda t: (rank(prefix, dataset, t[0]), t[0]))[:n]
            chosen.sort(key=lambda t: t[0])
        ex.require(len(chosen) >= 2, f"{dataset}: a panel needs two items")
        items = []
        for key, row, group in chosen:
            src = _source(dataset, row)
            entry = nr.item(
                tokenizer,
                nr.RENDERING,
                kind=dataset,
                question=_question(dataset, src["question"]),
                passage=src["passage"],
                bounds=recipe["panel_bounds"],
            )
            item = dict(entry, id=key, group=group, source_sha256=ex.plan_hash(src))
            if dataset == "boolq":
                item["label"] = int(row["answer"])
            else:
                item["golds"] = list(row["answers"])
            items.append(item)
        for item, j in zip(items, nm.wrong_partners([i["group"] for i in items]), strict=True):
            item["wrong"] = j
        out[dataset] = items
    return out


# -- audit ---------------------------------------------------------------------------


def _blocks(pair_list, recipe):
    """``{selection: {dataset: [pairs]}}`` by bank order, with exact counts."""
    out = {s: {d: [] for d in DATASETS} for s in SELECTIONS}
    at = 0
    for block in recipe["bank_order"]:
        selection, dataset = block.split(":")
        n = recipe["counts"][selection][dataset]
        out[selection][dataset] = pair_list[at : at + n]
        at += n
    ex.require(at == len(pair_list), "Bank length")
    return out


def derive(data, recipe):
    """Every audit field that the bundle itself determines (``read_bundle`` recomputes it)."""
    blocks = _blocks(data["pairs"], recipe)
    guards, part = data["guard"], data["partition"]
    excluded, partition = {}, {}
    for d in DATASETS:
        records, names = guards[d]["excluded"], list(guards[d]["references"])
        excluded[d] = dict(
            groups=len(records),
            by_reference={n: sum(r["reference"] == n for r in records) for n in names},
            by_kind={k: sum(r["kind"] == k for r in records) for k in cg.KINDS},
            any_match={n: sum(n in r["matches"] for r in records) for n in names},
        )
        partition[d] = {b: dict(groups=sum(v == b for v in part[d].values())) for b in cg.BUCKETS}
    pair_list, registry = data["pairs"], data["registry"]
    positions = {
        s: {d: sum(p["student"]["supervised_tokens"] for p in blocks[s][d]) for d in DATASETS}
        for s in SELECTIONS
    }
    positions["bank"] = sum(p["student"]["supervised_tokens"] for p in pair_list)
    canary = {
        d: [
            dict(
                key=p["key"],
                rule=rule,
                memory_tokens=len(p["student"]["memory_ids"]),
                answer_tokens=len(p["answer_ids"]),
                student_tokens=len(p["student"]["input_ids"]),
                teacher_tokens=len(p["teacher"]["input_ids"]),
            )
            for p, rule in zip(blocks["canary"][d], recipe["canary_rule"], strict=True)
        ]
        for d in DATASETS
    }
    panel_items = data["panel"]
    every = panel_items["boolq"] + panel_items["squad"]
    return dict(
        groups={d: guards[d]["groups"] for d in DATASETS},
        excluded=excluded,
        guard_sha256={d: guards[d]["sha256"] for d in DATASETS},
        references={d: guards[d]["references"] for d in DATASETS},
        partition=partition,
        partition_sha256={d: cg.canonical_sha256(part[d]) for d in DATASETS},
        selected={s: {d: len(blocks[s][d]) for d in DATASETS} for s in SELECTIONS},
        positions=positions,
        distillation_rows=len(pair_list),
        distillation_positions=positions["bank"],
        distillation_tensor_bytes=positions["bank"] * 4 * recipe["vocabulary"],
        registry_sha256=ex.plan_hash(registry),
        pairs_sha256=ex.plan_hash([p["sha256"] for p in pair_list]),
        max_tokens=dict(
            memory=max(len(p["student"]["memory_ids"]) for p in pair_list),
            student=max(len(p["student"]["input_ids"]) for p in pair_list),
            teacher=max(len(p["teacher"]["input_ids"]) for p in pair_list),
            answer=max(len(p["answer_ids"]) for p in pair_list),
        ),
        canary=canary,
        panel=dict(
            boolq=dict(
                items=len(panel_items["boolq"]),
                groups=len({i["group"] for i in panel_items["boolq"]}),
                yes=sum(i["label"] for i in panel_items["boolq"]),
            ),
            squad=dict(
                items=len(panel_items["squad"]),
                groups=len({i["group"] for i in panel_items["squad"]}),
            ),
            max_memory_tokens=max(len(i["memory_ids"]) for i in every),
            max_query_tokens=max(max(len(p) for p in i["prompts"].values()) for i in every),
        ),
    )


def _derived_view(audit):
    """The audit without the fields only the source files determine."""
    view = copy.deepcopy(audit)
    for key in ("rows", "eligible"):
        view.pop(key)
    for d in DATASETS:
        view["excluded"][d].pop("rows")
        for b in cg.BUCKETS:
            view["partition"][d][b].pop("rows")
    return view


# -- build, write, read --------------------------------------------------------------


def build(recipe, sources, tokenizer, *, root=ROOT):
    """The ``INPUTS`` dict: pure and deterministic given the sources and the tokenizer."""
    import tokenizers
    import transformers

    _shape(recipe)
    ex.require(tokenizer.eos_token_id == nr.EOS, "Pinned EOS")
    backbone = ex.read(_at(root, recipe["tokenizer_plan"]))["backbone"]
    guards = guard(sources, recipe)
    chosen, eligible_counts = {}, {}
    for dataset in DATASETS:
        candidates = eligible(tokenizer, dataset, _train(dataset, sources), guards[dataset], recipe)
        chosen[dataset] = select(candidates, dataset, recipe)
        eligible_counts[dataset] = chosen[dataset].pop("eligible")
    pair_list, registry, forecast = pairs(tokenizer, chosen, recipe)
    items = panel(tokenizer, sources, guards, recipe)
    data = dict(
        schema=INPUTS_SCHEMA,
        recipe_sha256=ex.plan_hash(recipe),
        tokenizer=dict(
            repository=backbone["repository"],
            revision=backbone["revision"],
            eos=nr.EOS,
            chat_template=tokenizer.chat_template,
        ),
        runtime=dict(
            python=platform.python_version(),
            transformers=transformers.__version__,
            tokenizers=tokenizers.__version__,
        ),
        sources=sources["files"],
        guard={d: guards[d]["exclusions"] for d in DATASETS},
        partition={d: guards[d]["partition"] for d in DATASETS},
        pairs=pair_list,
        keys={s: {d: [c["id"] for c in chosen[d][s]] for d in DATASETS} for s in SELECTIONS},
        registry=registry,
        panel=items,
    )
    audit = derive(data, recipe)
    for d in DATASETS:
        rows = _train(d, sources)
        group_of_row = guards[d]["group_of_row"]
        partition = guards[d]["partition"]
        audit["excluded"][d]["rows"] = sum(g not in partition for g in group_of_row)
        for b in cg.BUCKETS:
            audit["partition"][d][b]["rows"] = sum(partition.get(g) == b for g in group_of_row)
        ex.require(len(group_of_row) == len(rows), "One group per row")
    audit["rows"] = {d: len(_train(d, sources)) for d in DATASETS}
    audit["eligible"] = eligible_counts
    ex.require(
        forecast["positions"] == audit["distillation_positions"]
        and forecast["tensor_bytes"] == audit["distillation_tensor_bytes"]
        and forecast["rows"] == audit["distillation_rows"],
        "Audit equals the registry forecast",
    )
    data["audit"] = audit
    return data


def write_bundle(output, data, recipe, *, root=ROOT):
    """A new folder holding ``INPUTS.json.gz`` and its ``MANIFEST.json``; never overwrites."""
    output = Path(output)
    ex.require(output.is_absolute(), "Absolute output folder")
    ex.require(not output.exists() and not output.is_symlink(), "Output folder must be new")
    ex.require(data["recipe_sha256"] == ex.plan_hash(recipe), "Bundle built from this recipe")
    output.mkdir(exist_ok=False)
    ex.write_gz(output / INPUTS, data)
    manifest = dict(
        schema=MANIFEST_SCHEMA,
        recipe_sha256=ex.plan_hash(recipe),
        files=ex.manifest(output),
        source={path: ex.digest(_at(root, path)) for path in SOURCES},
        audit=data["audit"],
    )
    ex.write_new(output / MANIFEST, manifest)
    return manifest


def _check_data(data, recipe, manifest):
    ex.require(type(data) is dict and set(data) == _INPUT_KEYS, "INPUTS schema")
    ex.require(
        data["schema"] == INPUTS_SCHEMA and data["recipe_sha256"] == ex.plan_hash(recipe),
        "INPUTS schema and recipe",
    )
    ex.require(data["audit"] == manifest["audit"], "INPUTS audit equals the manifest's")
    files = data["sources"]
    ex.require(type(files) is dict and set(files) == set(SOURCE_NAMES), "Source records")
    for dataset in DATASETS:
        spec, got = recipe["train"][dataset], files[f"{dataset}_train"]
        ex.require(
            (got["path"], got["sha256"], got["bytes"], got["rows"])
            == (spec["path"], spec["sha256"], spec["bytes"], spec["rows"]),
            f"{dataset} train source pin",
        )
    for name in ("mmlu570", "mmlu_pro280"):
        spec, got = recipe[name], files[name]
        ex.require(
            (got["path"], got["sha256"], got["rows"])
            == (spec["path"], spec["sha256"], spec["items"]),
            f"{name} source pin",
        )
    # Guard: each exclusion result hashes to itself and partitions its kept groups.
    for d in DATASETS:
        g, part = data["guard"][d], data["partition"][d]
        ex.require(
            type(g) is dict
            and g.get("dataset") == d
            and g["sha256"] == cg.canonical_sha256({k: v for k, v in g.items() if k != "sha256"})
            and sorted(g["references"], key=lambda n: g["references"][n]["priority"])
            == recipe["references"][d],
            f"{d} guard record",
        )
        dropped = {e["group"] for e in g["excluded"]}
        ex.require(
            not dropped & set(part)
            and len(part) + len(dropped) == g["groups"]
            and cg.partition(d, sorted(part)) == part,
            f"{d} partition of the kept groups",
        )
    # Pairs: structure, bank order, counts, unique keys, selections, train-bucket groups.
    pair_list = data["pairs"]
    ex.require(type(pair_list) is list, "Pairs list")
    for p in pair_list:
        nr.validate_pair(p, recipe["bounds"], tokenizer=None)
    blocks = _blocks(pair_list, recipe)
    keys = [p["key"] for p in pair_list]
    ex.require(len(set(keys)) == len(keys), "Unique pair keys")
    for s in SELECTIONS:
        for d in DATASETS:
            block = blocks[s][d]
            ex.require(
                all(p["selection"] == s and p["kind"] == d for p in block)
                and all(p["key"].startswith(recipe["ids"][d].split("{")[0]) for p in block)
                and all(data["partition"][d].get(p["group_id"]) == "train" for p in block),
                f"{s}:{d} block",
            )
    ex.require(
        data["keys"]
        == {s: {d: [p["key"] for p in blocks[s][d]] for d in DATASETS} for s in SELECTIONS},
        "Key lists follow the bank",
    )
    passages = [p["source"]["passage"] for p in pair_list]
    ex.require(len(set(passages)) == len(passages), "One question per passage")
    registry = _registry(pair_list, recipe)
    ex.require(
        registry == data["registry"]
        and ex.plan_hash(registry) == manifest["audit"]["registry_sha256"],
        "Recomputed student registry",
    )
    # Panel: Phase A item format, panel-bucket groups, recomputed wrong partners.
    for d in DATASETS:
        items = data["panel"][d]
        ex.require(type(items) is list and len(items) >= 2, f"{d} panel items")
        ex.require(all(set(i) == _PANEL_KEYS[d] for i in items), f"{d} panel item schema")
        ex.require(
            all(data["partition"][d].get(i["group"]) == "panel" for i in items),
            f"{d} panel items come from the panel bucket",
        )
        ex.require(
            [i["wrong"] for i in items] == nm.wrong_partners([i["group"] for i in items]),
            f"{d} wrong partners",
        )
        bounds = recipe["panel_bounds"]
        ex.require(
            all(
                0 < len(i["memory_ids"]) <= bounds["max_memory_tokens"]
                and set(i["prompts"]) == {"closed", "inline", "latent"}
                and all(len(p) <= bounds["max_query_tokens"] for p in i["prompts"].values())
                for i in items
            ),
            f"{d} panel bounds",
        )
        ids = [i["id"] for i in items]
        if d == "squad":
            ex.require(len(items) == recipe["panel"]["squad"], "SQuAD panel size")
            ex.require(ids == sorted(ids), "SQuAD panel in id order")
        else:
            index = [int(k.rsplit(":", 1)[1]) for k in ids]
            ex.require(index == sorted(set(index)), "BoolQ panel in train-file order")
    ex.require(not set(keys) & {i["id"] for d in DATASETS for i in data["panel"][d]}, "Disjoint")
    # Audit: what the bundle determines is recomputed; the rest must be consistent.
    audit = manifest["audit"]
    ex.require(derive(data, recipe) == _derived_view(audit), "Recomputed audit")
    for d in DATASETS:
        rows = audit["rows"][d]
        ex.require(rows == files[f"{d}_train"]["rows"], f"{d} audit rows")
        ex.require(
            audit["excluded"][d]["rows"] + sum(audit["partition"][d][b]["rows"] for b in cg.BUCKETS)
            == rows,
            f"{d} rows are excluded or partitioned",
        )
        counted = audit["eligible"][d]
        ex.require(
            counted["questions"]
            >= counted["passages"]
            >= sum(recipe["counts"][s][d] for s in SELECTIONS),
            f"{d} eligible counts",
        )


def read_bundle(folder, recipe, *, root=ROOT):
    """Recheck a sealed rows bundle against the recipe and the current sources; its data."""
    folder = Path(folder)
    ex.require(
        folder.is_absolute() and not folder.is_symlink() and folder == folder.resolve(),
        "Bundle folder: absolute, resolved, not a symlink",
    )
    ex.require(folder.is_dir(), "Bundle folder exists")
    entries = sorted(folder.rglob("*"))
    ex.require(
        all(p.is_file() and not p.is_symlink() for p in entries), "Bundle holds plain files only"
    )
    manifest = ex.read(folder / MANIFEST)
    ex.require(type(manifest) is dict and set(manifest) == _MANIFEST_KEYS, "Bundle manifest schema")
    actual = ex.manifest(folder)
    ex.require(
        set(actual) == set(manifest["files"]) | {MANIFEST}
        and all(actual[name] == manifest["files"][name] for name in manifest["files"])
        and set(manifest["files"]) == {INPUTS},
        "Bundle files and bytes equal the manifest",
    )
    ex.require(
        manifest["schema"] == MANIFEST_SCHEMA and manifest["recipe_sha256"] == ex.plan_hash(recipe),
        "Bundle manifest schema and recipe",
    )
    ex.require(set(manifest["source"]) == set(SOURCES), "Bundle source list")
    for path in SOURCES:
        ex.require(
            manifest["source"][path] == ex.digest(_at(root, path)), f"Source unchanged: {path}"
        )
    _shape(recipe)
    data = ex.read_gz(folder / INPUTS)
    _check_data(data, recipe, manifest)
    return data


def run(recipe, tokenizer, output, *, root=ROOT):
    """Load, build, write, then read the bundle back; returns the audit."""
    output = Path(output)
    ex.require(output.is_absolute(), "Absolute output folder")
    ex.require(not output.exists() and not output.is_symlink(), "Output folder must be new")
    sources = load_sources(recipe, root=root)
    data = build(recipe, sources, tokenizer, root=root)
    write_bundle(output, data, recipe, root=root)
    read_bundle(output, recipe, root=root)
    return data["audit"]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    ex.require(args.output.is_absolute(), "Absolute output folder")
    ex.require(not args.output.exists() and not args.output.is_symlink(), "Output must be new")
    recipe = ex.read(ROOT / PLAN)["rows"]
    validate_recipe(recipe)
    # Offline before transformers is imported: the hub reads these at import time.
    ex.offline_environment()
    import transformers
    from transformers import AutoTokenizer

    expected = recipe["expected_runtime"]
    ex.require(
        platform.python_version() == expected["python"]
        and transformers.__version__ == expected["transformers"],
        "Preparation runtime equals the pinned one",
    )
    backbone = ex.read(ROOT / recipe["tokenizer_plan"])["backbone"]
    tokenizer = AutoTokenizer.from_pretrained(
        backbone["repository"],
        revision=backbone["revision"],
        local_files_only=True,
        trust_remote_code=False,
    )
    ex.require(tokenizer.eos_token_id == nr.EOS, "Pinned EOS")
    for text, key in zip(nr.CANDIDATES["texts"], ("no", "yes"), strict=True):
        ids = tokenizer.encode(text, add_special_tokens=False)
        ex.require(ids == [nr.CANDIDATES[key]], f"Candidate token {text!r}")
    audit = run(recipe, tokenizer, args.output)
    print(ex.canonical(audit))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
