"""One exposed worked example for a proposed V27 contrast. No model or training."""

import argparse
import json
import sys
from itertools import product
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v27_selectivity_inputs as form  # noqa: E402

INSTRUCTION = "Use only the desk records. Answer with the code word alone."
CODE_IDS = {"red": 3528, "blue": 5813, "green": 6112}


def layout(side, order):
    carry = {"P": "A", "Q": "B"}
    codes = {"A": ("red", "blue")[side], "B": "green"}
    packets = [f"Packet {p} is handled by desk {desk}." for p, desk in carry.items()]
    desks = [f"Desk {desk} has code {col}." for desk, col in codes.items()]
    if order == 1:
        packets.reverse()
        desks.reverse()
    return " ".join(packets + desks), carry, codes


def build(tok):
    def encode(text):
        return tok.encode(text, add_special_tokens=False).ids

    rows = []
    for order, side, packet in product(range(2), range(2), ("P", "Q")):
        record, carry, codes = layout(side, order)
        answer = codes[carry[packet]]
        question = f"What is the code at the desk handling packet {packet}?"
        mem = encode("Record: " + record)
        target = encode(" " + answer) + [2]
        form.need(target == [CODE_IDS[answer], 2], "code/EOS")
        views = {}
        for route in ("inline", "workspace"):
            prompt = form.render(INSTRUCTION, question, record if route == "inline" else None)
            q = encode(prompt)
            full = encode(prompt + " " + answer + "</s>")
            form.need(
                q[:2] == [1, 3] and q[-1:] == [4] and full == q + target,
                "actual full chat prefix + target and EOS must match",
            )
            m = mem if route == "workspace" else []
            form.need(
                len(m) <= 128 and len(q) + len(target) + len(m) <= 256, "untruncated total bound"
            )
            views[route] = dict(
                query_tokens=len(q),
                memory_tokens=len(m),
                query_sha256=form.sha(form.canonical(q)),
                memory_sha256=form.sha(form.canonical(m)),
            )
        rows.append(
            dict(
                order=order,
                side=side,
                packet=packet,
                question=question,
                record=record,
                gold=answer,
                target_ids=target,
                routes=views,
            )
        )
    validate(rows)
    return dict(
        status="EXPOSED_DESIGN_EXAMPLE_NOT_TRAIN_OR_DEV",
        tokenizer_sha256=form.TOKENIZER_HASH,
        chat_template_sha256=form.TEMPLATE_HASH,
        instruction=INSTRUCTION,
        prohibited_use=(
            "This exposed group and its order variants are excluded from all future training, "
            "development, and release data."
        ),
        distinct_groups=1,
        logical_rows_per_arm=8,
        changed_question_rows=4,
        stable_question_rows=4,
        token_ce_denominator_per_arm_if_used_once=sum(len(r["target_ids"]) for r in rows),
        template_note=(
            "Both statement pairs are reversed together; their two order effects "
            "are not independently identified."
        ),
        weight_updates=0,
        model_calls=0,
        rows=rows,
    )


def validate(rows):
    all_keys = set(product(range(2), range(2), ("P", "Q")))
    cells = {(r["order"], r["side"], r["packet"]): r for r in rows}
    form.need(len(rows) == len(cells) == 8 and set(cells) == all_keys, "missing/duplicate row")
    for order, side, packet in sorted(all_keys):
        r = cells[order, side, packet]
        other_q = cells[order, side, "Q" if packet == "P" else "P"]
        other_side = cells[order, 1 - side, packet]
        other_order = cells[1 - order, side, packet]
        rec, carry, codes = layout(side, order)
        form.need(r["record"] == other_q["record"] == rec, "both questions must see same record")
        form.need(
            r["gold"] == codes[carry[packet]] and r["target_ids"] == [CODE_IDS[r["gold"]], 2],
            "wrong target or EOS",
        )
        form.need(
            r["question"] == other_side["question"]
            and r["routes"]["workspace"]["query_sha256"]
            == other_side["routes"]["workspace"]["query_sha256"],
            "query changed across record edit",
        )
        form.need(
            sorted(rec.removesuffix(".").split(". "))
            == sorted(other_order["record"].removesuffix(".").split(". "))
            and rec != other_order["record"],
            "order control",
        )
        form.need((r["gold"] != other_side["gold"]) == (packet == "P"), "selectivity")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", type=Path)
    mode.add_argument("--verify", type=Path)
    args = parser.parse_args()
    b = (
        json.dumps(build(form.tokenizer(args.tokenizer)), indent=2, sort_keys=True) + "\n"
    ).encode()
    if args.write:
        with args.write.open("xb") as f:
            f.write(b)
    else:
        form.need(args.verify.read_bytes() == b, "worksheet does not reproduce")


if __name__ == "__main__":
    main()
