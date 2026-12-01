"""Natural-passage rows for V26 Phase B: Phase A's rendering and the distillation layouts.

Phase A's rendering is promoted verbatim from ``scripts/prepare_v26_depth_sweep.py``
(``ORIGIN``: the source that prepared Phase A's sealed inputs, as pinned by
``configs/v26/depth_sweep_20261201/MANIFEST.json``): the BoolQ and SQuAD question
normalization, the memory text ``Passage: {passage}`` and the closed, inline and
latent chat prompts through ``native_evaluation.encode_chat``, with the templates
of ``configs/v26/DEPTH_SWEEP_01.json``. The script stays frozen; this module is
the living home. Parity: ``tests/test_phase_b_rows.py``.

The distillation layouts are new (docs/v26/PHASE_B.md). For one (question,
passage, answer) item the STUDENT row is the item's memory with the latent prompt
and the answer as its query, and the TEACHER row is the inline prompt and the
same answer with no memory (the native bypass). Labels are -100 on every prompt
token and equal the answer ids, EOS included. BoolQ answers are
``[" yes" | " no", EOS]``; SQuAD answers are the stripped gold after one space,
at most 15 tokens, then EOS.

Each row names its data twice, and its hash covers both. ``split`` is the dataset
split the text comes from: always ``"train"`` (Phase B reads the BoolQ and SQuAD
train splits only), which is what the V23 target binding and the distillation
registry admit. ``selection`` is Phase B's use of the row (``SELECTIONS``):
``d_train`` rows are scheduled for training, ``d_dev`` rows measure the per-cut gap
and the D-dev KL and are never scheduled, ``canary`` rows serve the canaries. A pair
also stores its raw ``source``, so a reader holding the pinned tokenizer can rebuild
it exactly (``validate_pair``).

``NativeMemoryCausalLM`` takes labels in the query layout and shifts them itself.
Its logits cover query positions only, so ``logits[t]`` predicts
``input_ids[t + 1]`` whatever the cut and the memory length: answer token k after
a prompt of P tokens is predicted at ``P - 1 + k`` in either row, and the
position map pairs the two indices. The cut is the graph's, not the row's: both
arms read the same rows, maps and teacher bank.

Pure: no model, tensor or tokenizer is loaded here; the caller passes the
tokenizer. Every value returned is plain JSON (dicts, lists, ints, strings).
"""

from __future__ import annotations

from . import execution as ex
from . import native_evaluation as ev

ORIGIN = dict(
    path="scripts/prepare_v26_depth_sweep.py",
    sha256="6a07b75fcd04c447e087e567e17cfec2303b2e800444f1cd3612ff979a538436",
)
SCHEMA = "ltws-v26-distillation-pair-v1"
EOS = 2
CANDIDATES = dict(no=1476, yes=5849, texts=[" no", " yes"])
MEMORY_ENVELOPE = 128  # the proven native backward envelope; Phase B's memory limit
SQUAD_ANSWER_TOKENS = 15  # answer tokens before EOS
SOURCE_SPLIT = "train"  # Phase B reads the datasets' train splits only
SELECTIONS = ("d_train", "d_dev", "canary")
RENDERING = dict(
    memory="Passage: {passage}",
    boolq_closed="Answer the question with one word: no or yes.\n\nQuestion: {question} Answer:",
    boolq_inline=(
        "Use the passage to answer the question with one word: no or yes.\n\n"
        "Passage: {passage}\n\nQuestion: {question} Answer:"
    ),
    boolq_latent=(
        "Use the passage you were given to answer the question with one word: no or yes.\n\n"
        "Question: {question} Answer:"
    ),
    squad_closed="Answer the question with a short phrase.\n\nQuestion: {question}",
    squad_inline=(
        "Use the passage to answer the question with a short phrase copied from the passage.\n\n"
        "Passage: {passage}\n\nQuestion: {question}"
    ),
    squad_latent=(
        "Use the passage you were given to answer the question with a short phrase copied "
        "from the passage.\n\nQuestion: {question}"
    ),
)
_PAIR_KEYS = {
    "schema",
    "key",
    "kind",
    "group_id",
    "selection",
    "source",
    "source_sha256",
    "rendering_sha256",
    "answer_ids",
    "position_map",
    "student",
    "teacher",
    "student_sha256",
    "teacher_sha256",
    "sha256",
}
_ROW_KEYS = {
    "key",
    "group_id",
    "split",
    "selection",
    "role",
    "kind",
    "language",
    "memory_ids",
    "input_ids",
    "labels",
    "supervised_tokens",
}
_SOURCE_KEYS = {"kind", "question", "passage", "answer"}


# -- Phase A's rendering, promoted verbatim ----------------------------------------


def boolq_question(question):
    """Phase A's BoolQ question: stripped, first letter upper-cased, then ``?``."""
    question = question.strip()
    question = question[0].upper() + question[1:] + "?"
    return question


def squad_question(question):
    """Phase A's SQuAD question: stripped."""
    return question.strip()


# Verbatim: scripts/prepare_v26_depth_sweep.py::item (ORIGIN), called with RENDERING.
def item(tokenizer, render, *, kind, question, passage, bounds):
    memory = tokenizer.encode(render["memory"].format(passage=passage), add_special_tokens=False)
    prompts = {
        route: ev.encode_chat(
            tokenizer, render[f"{kind}_{route}"].format(question=question, passage=passage)
        )
        for route in ("closed", "inline", "latent")
    }
    ex.require(0 < len(memory) <= bounds["max_memory_tokens"], "Memory bound; no truncation")
    ex.require(
        all(len(p) <= bounds["max_query_tokens"] for p in prompts.values()),
        "Query bound; no truncation",
    )
    return dict(memory_ids=memory, prompts=prompts)


# -- answers and logit positions ---------------------------------------------------


def answer_positions(prompt_tokens, answer_tokens):
    """The logit index predicting each answer token that follows ``prompt_tokens``.

    ``logits[t]`` predicts query token ``t + 1``, so answer token k is predicted at
    ``prompt_tokens - 1 + k``. Position zero is never a target.
    """
    ex.require(
        type(prompt_tokens) is int
        and type(answer_tokens) is int
        and prompt_tokens > 0
        and answer_tokens > 0,
        "A nonempty prompt precedes a nonempty answer",
    )
    return list(range(prompt_tokens - 1, prompt_tokens - 1 + answer_tokens))


def causal_logit_positions(labels):
    """The logit index of every supervised label: ``logits[j - 1]`` for ``labels[j]``."""
    ex.require(type(labels) is list and labels and labels[0] == -100, "Query-only causal labels")
    return [j - 1 for j, label in enumerate(labels) if label != -100]


def _pinned(tokenizer, *, candidates):
    """Phase A's tokenizer checks: EOS 2 and, for BoolQ, one token per candidate."""
    ex.require(tokenizer.eos_token_id == EOS, "Pinned EOS")
    if candidates:
        for text, key in zip(CANDIDATES["texts"], ("no", "yes"), strict=True):
            ids = tokenizer.encode(text, add_special_tokens=False)
            ex.require(ids == [CANDIDATES[key]], f"Candidate token {text!r}")


def boolq_answer_ids(tokenizer, answer):
    """``[" yes" | " no", EOS]``: two supervised positions."""
    ex.require(type(answer) is bool, "BoolQ answers are bools")
    _pinned(tokenizer, candidates=True)
    return [CANDIDATES["yes" if answer else "no"], EOS]


def squad_answer_ids(tokenizer, gold):
    """The stripped gold after one space, then EOS; never more than 15 tokens before EOS."""
    ex.require(type(gold) is str and gold.strip() != "", "Nonempty gold answer")
    _pinned(tokenizer, candidates=False)
    body = tokenizer.encode(" " + gold.strip(), add_special_tokens=False)
    ex.require(
        0 < len(body) <= SQUAD_ANSWER_TOKENS,
        f"SQuAD answer of at most {SQUAD_ANSWER_TOKENS} tokens before EOS; no truncation",
    )
    ex.require(
        all(type(t) is int and t >= 0 and t != EOS for t in body), "Answer token IDs before EOS"
    )
    return body + [EOS]


# -- distillation layouts ----------------------------------------------------------


def _bounds(bounds):
    ex.require(
        type(bounds) is dict
        and type(bounds.get("max_memory_tokens")) is int
        and type(bounds.get("max_query_tokens")) is int
        and 0 < bounds["max_memory_tokens"] <= MEMORY_ENVELOPE
        and bounds["max_query_tokens"] > 0,
        f"Bounds: memory within the proven {MEMORY_ENVELOPE}-token envelope, positive query",
    )


def _ints(values):
    return type(values) is list and all(type(v) is int for v in values)


def distillation_pair(tokenizer, *, kind, key, group, selection, question, passage, answer, bounds):
    """One item's student row, teacher row and position map, as plain JSON values.

    ``question`` and ``passage`` are the dataset's own text (Phase A's question
    normalization is applied here); ``answer`` is the BoolQ bool or the SQuAD gold
    string. ``selection`` is one of ``SELECTIONS``; every row's ``split`` is
    ``"train"``. ``bounds`` holds the plan's ``max_memory_tokens`` (at most 128) and
    ``max_query_tokens``: Phase A's checks apply them to the memory and the three
    prompts, then the query bound applies to both rows, answer included. Nothing
    is truncated. The pair stores the raw ``source`` with its hash. Row hashes are
    ``execution.plan_hash`` (sha256 of canonical JSON) of the complete rows;
    ``sha256`` covers the whole pair.
    """
    ex.require(kind in ("boolq", "squad"), "BoolQ or SQuAD")
    ex.require(selection in SELECTIONS, f"A Phase B selection: {', '.join(SELECTIONS)}")
    ex.require(all(type(v) is str and v for v in (key, group)), "Nonempty key and group")
    ex.require(
        all(type(v) is str and v.strip() for v in (question, passage)),
        "Nonempty question and passage",
    )
    _bounds(bounds)
    asked = boolq_question(question) if kind == "boolq" else squad_question(question)
    entry = item(tokenizer, RENDERING, kind=kind, question=asked, passage=passage, bounds=bounds)
    answer_ids = (boolq_answer_ids if kind == "boolq" else squad_answer_ids)(tokenizer, answer)
    prompts = dict(student=entry["prompts"]["latent"], teacher=entry["prompts"]["inline"])
    memories = dict(student=entry["memory_ids"], teacher=[])
    rows = {}
    for layout in ("student", "teacher"):
        rows[layout] = dict(
            key=f"{key}:{layout}",
            group_id=group,
            split=SOURCE_SPLIT,
            selection=selection,
            role=f"distillation_{layout}",
            kind=kind,
            language="en",
            memory_ids=list(memories[layout]),
            input_ids=prompts[layout] + answer_ids,
            labels=[-100] * len(prompts[layout]) + answer_ids,
            supervised_tokens=len(answer_ids),
        )
        ex.require(
            len(rows[layout]["input_ids"]) <= bounds["max_query_tokens"],
            f"{layout.capitalize()} prompt and answer within the query bound; no truncation",
        )
    source = dict(kind=kind, question=question, passage=passage, answer=answer)
    pair = dict(
        schema=SCHEMA,
        key=key,
        kind=kind,
        group_id=group,
        selection=selection,
        source=source,
        source_sha256=ex.plan_hash(source),
        rendering_sha256=ex.plan_hash(RENDERING),
        answer_ids=list(answer_ids),
        position_map={
            layout: answer_positions(len(prompts[layout]), len(answer_ids)) for layout in rows
        },
        student=rows["student"],
        teacher=rows["teacher"],
        student_sha256=ex.plan_hash(rows["student"]),
        teacher_sha256=ex.plan_hash(rows["teacher"]),
    )
    pair["sha256"] = ex.plan_hash(pair)
    return validate_pair(pair, bounds, tokenizer=None)


def validate_pair(pair, bounds, *, tokenizer):
    """Recheck a pair, such as one read back from a sealed bundle; return it unchanged.

    ``tokenizer`` is required by keyword, so each caller states which check it gets:

    - ``None``: structure only. Every hash (``source_sha256`` against the stored
      source), the schema and value types (ints are ints, lists are lists), the
      shared answer suffix, the answer-only labels, both position maps (from the
      prompt length and from the labels), the memory and query bounds, the answer
      policy (a BoolQ answer is its source's label) and the orientation of the two
      layouts (the teacher's prompt holds the passage where the student's says "you
      were given", so it is never the shorter). A consistently rehashed alteration
      of any of these is refused. The token content of the memory, the prompts and a
      SQuAD gold is NOT checked: a foreign passage or gold of valid shape passes.
    - the pinned tokenizer: all of the above, then the pair is rebuilt from its
      source, key, group and selection under ``bounds`` and must equal it exactly,
      which checks the token content too.
    """
    _bounds(bounds)
    ex.require(
        type(pair) is dict and set(pair) == _PAIR_KEYS and pair["schema"] == SCHEMA,
        "Distillation pair schema",
    )
    body = {k: v for k, v in pair.items() if k != "sha256"}
    ex.require(pair["sha256"] == ex.plan_hash(body), "Pair content hash")
    ex.require(pair["rendering_sha256"] == ex.plan_hash(RENDERING), "Phase A's rendering")
    kind, answer, source = pair["kind"], pair["answer_ids"], pair["source"]
    ex.require(
        kind in ("boolq", "squad")
        and pair["selection"] in SELECTIONS
        and all(type(pair[k]) is str and pair[k] for k in ("key", "group_id")),
        "Pair identity",
    )
    ex.require(
        type(source) is dict
        and set(source) == _SOURCE_KEYS
        and source["kind"] == kind
        and all(type(source[k]) is str and source[k].strip() for k in ("question", "passage"))
        and (
            type(source["answer"]) is bool
            if kind == "boolq"
            else type(source["answer"]) is str and source["answer"].strip() != ""
        ),
        "Pair source",
    )
    ex.require(pair["source_sha256"] == ex.plan_hash(source), "Source hash")
    ex.require(
        _ints(answer)
        and len(answer) >= 2
        and answer[-1] == EOS
        and all(t >= 0 and t != EOS for t in answer[:-1]),
        "Answer tokens, then EOS",
    )
    if kind == "boolq":
        label = CANDIDATES["yes" if source["answer"] else "no"]
        ex.require(answer == [label, EOS], "The BoolQ answer is its source's label, then EOS")
    else:
        ex.require(len(answer) - 1 <= SQUAD_ANSWER_TOKENS, "SQuAD answer bound")
    maps = pair["position_map"]
    ex.require(
        type(maps) is dict
        and set(maps) == {"student", "teacher"}
        and all(_ints(m) for m in maps.values()),
        "Position map layouts",
    )
    prompts = {}
    for layout in ("student", "teacher"):
        row = pair[layout]
        ex.require(
            type(row) is dict
            and set(row) == _ROW_KEYS
            and pair[f"{layout}_sha256"] == ex.plan_hash(row),
            f"{layout} row schema and hash",
        )
        ex.require(
            row["key"] == f"{pair['key']}:{layout}"
            and row["role"] == f"distillation_{layout}"
            and (row["group_id"], row["split"], row["selection"], row["kind"], row["language"])
            == (pair["group_id"], SOURCE_SPLIT, pair["selection"], kind, "en"),
            f"{layout} row identity",
        )
        ids, labels, memory = row["input_ids"], row["labels"], row["memory_ids"]
        ex.require(
            _ints(ids) and _ints(memory) and all(t >= 0 for t in ids + memory),
            f"{layout} token IDs",
        )
        prompt = prompts[layout] = len(ids) - len(answer)
        ex.require(prompt > 0 and ids[prompt:] == answer, f"{layout} row ends with the answer")
        ex.require(
            _ints(labels)
            and labels == [-100] * prompt + answer
            and type(row["supervised_tokens"]) is int
            and row["supervised_tokens"] == len(answer),
            f"{layout} labels are the answer only",
        )
        ex.require(
            maps[layout] == answer_positions(prompt, len(answer)) == causal_logit_positions(labels),
            f"{layout} position map",
        )
        ex.require(len(ids) <= bounds["max_query_tokens"], f"{layout} query bound; no truncation")
    ex.require(
        0 < len(pair["student"]["memory_ids"]) <= bounds["max_memory_tokens"],
        "Student memory bound; no truncation",
    )
    ex.require(pair["teacher"]["memory_ids"] == [], "The teacher reads no memory")
    ex.require(
        prompts["teacher"] >= prompts["student"],
        "Layout orientation: the teacher's prompt, which holds the passage, is never shorter",
    )
    if tokenizer is not None:
        rebuilt = distillation_pair(
            tokenizer,
            kind=kind,
            key=pair["key"],
            group=pair["group_id"],
            selection=pair["selection"],
            question=source["question"],
            passage=source["passage"],
            answer=source["answer"],
            bounds=bounds,
        )
        ex.require(rebuilt == pair, "The pair is its source rendered by this tokenizer")
    return pair
