"""Prepare or verify the beacon input receipt. No inference, dispatch, or network."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "configs/v27/selectivity_followup_02.json"
FREE = ROOT / "configs/v27/free_generation_01.json"
FREE_HASH = "7184de5e4e8610f1456bed936bf5e775c1afe611804a923db9772b39ca50fc94"
TOKENIZER_HASH = "e553af6fff7d7ad76e830608b218c5c0b0822998d5a1a96099a74cd3c1cb1a49"
TEMPLATE_HASH = "e16746b40344d6c5b5265988e0328a0bf7277be86f1c335156eae07e29c82826"
CONDITIONS = ("right_yes", "right_no", "wrong_yeslike", "wrong_nolike")
FACTORS = tuple(product((7, 9), ("north", "south"), ("positive_first", "negative_first")))
OLD_EDGES = (
    ("right_yes", "right_no"),
    ("right_no", "right_yes"),
    ("right_yes", "wrong_yeslike"),
    ("wrong_yeslike", "right_yes"),
    ("right_no", "wrong_nolike"),
    ("wrong_nolike", "right_no"),
)
NEW_EDGES = (("wrong_yeslike", "wrong_nolike"), ("wrong_nolike", "wrong_yeslike"))


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def tokenizer(path):
    raw = path.read_bytes()
    need(sha(raw) == TOKENIZER_HASH, "pinned original tokenizer bytes required")
    from tokenizers import Tokenizer

    return Tokenizer.from_buffer(raw)


def render(instruction, question, record=None):
    # Single user, no system/tools: exact specialization of the original Mistral template.
    inline = "" if record is None else "\n\nRecord: " + record
    return "<s>[INST] " + instruction + inline + "\n\nQuestion: " + question + "[/INST]"


def build(tok):
    raw = FREE.read_bytes()
    need(sha(raw) == FREE_HASH, "frozen V27 free-generation instruction")
    instruction = json.loads(raw)["fact_instruction"]
    streams = {}

    def encode(text, *, chat=False):
        ids = tok.encode(text, add_special_tokens=False).ids if text else []
        if chat:
            need(ids[:2] == [1, 3] and ids[-1:] == [4], "original single-user chat framing")
        need(len(ids) <= (256 if chat else 128), "input bounds; never pad or truncate")
        key = sha(canonical(ids))
        streams[key] = ids
        return key

    blocks = []
    empty = encode("")
    for trial, entity, order in FACTORS:
        opposite = "south" if entity == "north" else "north"
        question = f"In trial {trial}, was the {entity} beacon lit?"
        block_id = f"beacon-{trial}-{entity}-{order}"
        query = encode(render(instruction, question), chat=True)
        cells = []
        for condition in CONDITIONS:
            right = condition.startswith("right")
            positive = condition in ("right_yes", "wrong_yeslike")
            n = trial if right else 16 - trial
            lit, unlit = (entity, opposite) if positive else (opposite, entity)
            sentences = [f"The {lit} beacon was lit.", f"The {unlit} beacon was not lit."]
            if order == "negative_first":
                sentences.reverse()
            record = f"Trial {n}. " + " ".join(sentences)
            cells.append(
                dict(
                    id=block_id + "-" + condition,
                    condition=condition,
                    record=record,
                    expected=("Yes" if positive else "No") if right else "Unknown",
                    workspace_memory=encode("Record: " + record),
                    workspace_query=query,
                    inline_query=encode(render(instruction, question, record), chat=True),
                )
            )
        block = dict(
            id=block_id,
            queried_trial=trial,
            queried_entity=entity,
            sentence_order=order,
            question=question,
            cells=cells,
            empty_query=query,
            empty_expected="Unknown",
        )
        blocks.append(block)
    result = dict(
        schema="v27-selectivity-inputs-02",
        status="INPUTS_ONLY_NOT_EXECUTED",
        family="authored-beacon",
        independent_families=1,
        counterbalance_blocks=8,
        literal_cells=32,
        repeated_measures=True,
        source_instruction_sha256=FREE_HASH,
        instruction=instruction,
        tokenizer=dict(
            repository="mistralai/Mistral-7B-Instruct-v0.3",
            revision="c170c708c41dac9275d15a8fff4eca08d52bab71",
            blob="8d7d23136b474a3df1182ed829db19984e295ee7",
            sha256=TOKENIZER_HASH,
            original_chat_template_sha256=TEMPLATE_HASH,
        ),
        encoding=dict(
            chat="<s>[INST] {instruction}{inline_record}\n\nQuestion: {question}[/INST]",
            inline_record="\n\nRecord: {record}",
            workspace_memory="Record: {record}",
            special_tokens_added=False,
            padding=False,
            truncation=False,
            empty_memory=empty,
            inline_memory=empty,
            token_hash="SHA256 of compact JSON integer array (UTF-8)",
        ),
        patch_plan=dict(
            status="PLAN_ONLY_NOT_EXECUTED",
            route="workspace",
            pairing="within each block only",
            units="donor -> recipient; no layers, bodies or runs dispatched",
            inherited=[list(e) for e in OLD_EDGES],
            new_within_wrong=[list(e) for e in NEW_EDGES],
        ),
        blocks=blocks,
        token_ids_by_sha256=streams,
    )
    validate(result)
    return result


def validate(receipt):
    """Check the full factorial, literal truth conditions and actual (un-padded) token pairs."""
    blocks, streams = receipt["blocks"], receipt["token_ids_by_sha256"]
    need(
        tuple((b["queried_trial"], b["queried_entity"], b["sentence_order"]) for b in blocks)
        == FACTORS,
        "complete ordered factorial; never omit a block",
    )
    need(all(sha(canonical(ids)) == k for k, ids in streams.items()), "token stream digest")
    used_ids = set()
    for b in blocks:
        trial, entity, order = b["queried_trial"], b["queried_entity"], b["sentence_order"]
        other = "south" if entity == "north" else "north"
        need(b["question"] == f"In trial {trial}, was the {entity} beacon lit?", "literal query")
        cells = b["cells"]
        need(tuple(c["condition"] for c in cells) == CONDITIONS, "all four repeated conditions")
        memory = []
        for i, c in enumerate(cells):
            need(c["id"] == b["id"] + "-" + CONDITIONS[i] and c["id"] not in used_ids, "cell ID")
            used_ids.add(c["id"])
            n = trial if i < 2 else (9 if trial == 7 else 7)
            positive, negative = (entity, other) if i % 2 == 0 else (other, entity)
            statements = [f"The {positive} beacon was lit.", f"The {negative} beacon was not lit."]
            if order == "negative_first":
                statements.reverse()
            need(c["record"] == f"Trial {n}. " + " ".join(statements), "explicit scoped assertion")
            need(c["record"].split().count("not") == 1, "one explicit negation per record")
            need(c["expected"] == ("Yes", "No", "Unknown", "Unknown")[i], "record-only gold")
            need(c["workspace_query"] == b["empty_query"], "identical tokenized workspace query")
            memory.append(streams[c["workspace_memory"]])
        need(
            len(set(map(len, memory))) == 1 and len(set(map(tuple, memory))) == 4,
            "equal packed lengths but four distinct memories",
        )
        for i, j in ((0, 1), (2, 3)):
            need(
                Counter(cells[i]["record"].split()) == Counter(cells[j]["record"].split())
                and Counter(memory[i]) == Counter(memory[j]),
                "within-trial multiset",
            )
        for i, j in ((0, 2), (1, 3)):
            need(
                sum(x != y for x, y in zip(memory[i], memory[j], strict=True)) == 1,
                "fixed assignment: the single trial token changes, not a matched multiset",
            )


def receipt_bytes(result):
    return (json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True, help="local pinned tokenizer.json")
    parser.add_argument("--emit", action="store_true", help="print receipt; default: byte-verify")
    args = parser.parse_args()
    raw = receipt_bytes(build(tokenizer(args.tokenizer)))
    if args.emit:
        sys.stdout.buffer.write(raw)
    else:
        need(RECEIPT.read_bytes() == raw, "saved input receipt differs")
        print(f"Verified 1 family, 8 blocks, 32 cells; receipt SHA-256 {sha(raw)}")


if __name__ == "__main__":
    main()
