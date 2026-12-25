"""Post-hoc question-only lookup ceiling and observed splits for the exposed pilot."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_v27_station as score  # noqa: E402

bank = score.bank
HERE = bank.HERE.parent / "v27_station02_pilot01_20261219"
REPLIES = "f92c900eb589d75010925ded783143ed87d378246f6b53277e4df598fec69b9b"


def breakdown():
    questions = defaultdict(lambda: defaultdict(Counter))
    cells = defaultdict(list)
    for row in bank.records():
        if not bank.pilot(row):
            continue
        for kind, j, pos, question, answer in bank.questions(row):
            questions[kind][question][answer] += 1
            cells[row["group"], kind, pos].append((bank.physical(row), kind, j, pos))
    for k, keys in cells.items():
        bank.need(len(keys) == len(set(keys)) == 16, f"pilot cell {k}")
    limits = {
        kind: (
            sum(max(c.values()) for c in groups.values()),
            sum(c.total() for c in groups.values()),
        )
        for kind, groups in questions.items()
    }
    return limits, cells


def counts(tokenizer, labels):
    blob = (HERE / "REPLIES.jsonl").read_bytes()
    bank.need(bank.sha(blob) == REPLIES, "pilot replies")
    truth, answers = score.loaded(
        score.read_labels(labels, True), list(map(json.loads, blob.splitlines())), tokenizer
    )
    limits, cells = breakdown()
    keys = [k for group in cells.values() for k in group]
    bank.need(len(keys) == 320 and truth.keys() == set(keys), "physical labels")
    print("lookup only, best single answer per question:", limits)
    print("ID group, kind, zero-based ordinal, bare /16: inline, workspace")
    for cell, group in sorted(cells.items()):
        print(*cell, *(sum(answers[rt][k]["bare"] for k in group) for rt in bank.ROUTES))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tokenizer", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    args = parser.parse_args()
    counts(bank.tokenizer(args.tokenizer), args.labels)
