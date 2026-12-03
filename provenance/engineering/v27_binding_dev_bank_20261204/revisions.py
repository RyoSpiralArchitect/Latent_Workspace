"""Development stimuli: resolve a named subject's log, then take its newest revision."""

import re
from itertools import product

_GROUP_NAMES = (
    ("Ash", "Elm"),
    ("Birch", "Pine"),
    ("Finch", "Lark"),
    ("Wren", "Gull"),
    ("Reed", "Fern"),
    ("Moth", "Bee"),
    ("Lynx", "Hare"),
    ("Crow", "Dove"),
)
_CODES = ("red", "blue", "green", "black")
_CALIBRATION_NAMES = (("Sage", "Moss"), ("Rook", "Seal"))
_QUESTION = r"What is the current code for ([A-Z][a-z]+)\?"
_RULE = "In each log, the larger revision number gives the current code."
# Some numbers can be old in one log and current in another.
_NUMBERS = ((2, 4), (1, 3), (4, 7), (3, 5), (2, 6), (5, 8), (3, 7), (6, 9))
_CALIBRATION_NUMBERS = ((2, 5), (5, 7), (1, 4))


def solve(record, question):
    """Solve from the printable record/query alone; fail closed on malformed logs."""
    q = re.fullmatch(_QUESTION, question)
    sentences = record.removesuffix(".").split(". ")
    if not q or not record.endswith(".") or len(sentences) != 7 or sentences[0] + "." != _RULE:
        raise ValueError("unexpected question or record structure")
    assignments = {}
    for sentence in sentences[1:3]:
        match = re.fullmatch(r"([A-Z][a-z]+) uses log ([A-Z])", sentence)
        if not match or match[1] in assignments or match[2] in assignments.values():
            raise ValueError("invalid subject-to-log assignment")
        assignments[match[1]] = match[2]
    logs = {log: {} for log in assignments.values()}
    for sentence in sentences[3:]:
        match = re.fullmatch(r"Log ([A-Z]) revision ([1-9][0-9]*): ([a-z]+)", sentence)
        if not match or match[1] not in logs or match[3] not in _CODES:
            raise ValueError("invalid revision")
        log, number, code = match[1], int(match[2]), match[3]
        if number in logs[log]:
            raise ValueError("duplicate revision")
        logs[log][number] = code
    if q[1] not in assignments or any(len(log) != 2 for log in logs.values()):
        raise ValueError("missing subject or revision")
    selected = logs[assignments[q[1]]]
    return selected[max(selected)]


def _rows(groups, phase, tag):
    rows = []
    primary = tag == "revisions"
    numbers = _NUMBERS if primary else _CALIBRATION_NUMBERS
    log_names = ("J", "K") if primary else ("L", "R")
    for i, names in enumerate(groups):
        g = phase + i
        changed = i // 4 if primary else i % 2
        before, after, fixed, unused = (_CODES[(g + i) % 4] for i in range(4))
        aliases = log_names if g % 2 == 0 else log_names[::-1]
        bindings = [f"{name} uses log {log}." for name, log in zip(names, aliases, strict=True)]
        for side, subject_order, value_order in product(range(2), repeat=3):
            current = (before, after)[side]
            evidence = []
            for subject, alias in enumerate(aliases):
                old, new = (
                    ((after, before)[side], current) if subject == changed else (unused, fixed)
                )
                low, high = numbers[(g + subject + 1) % len(numbers)]
                pair = [f"Log {alias} revision {n}: {c}." for n, c in ((low, old), (high, new))]
                if (g + subject) % 2:
                    pair.reverse()
                evidence.extend(pair)
            clauses = [
                *bindings[:: -1 if subject_order else 1],
                *evidence[:: -1 if value_order else 1],
            ]
            record = " ".join([_RULE, *clauses])
            role_subject_gold = (("changed", changed, current), ("stable", 1 - changed, fixed))
            for role, subject, gold in role_subject_gold:
                question = f"What is the current code for {names[subject]}?"
                if solve(record, question) != gold:
                    raise ValueError("authored target disagrees with the visible record")
                rows.append(
                    dict(
                        family="revisions",
                        group_id=f"{tag}-{i + 1:02d}",
                        side=side,
                        question_role=role,
                        subject_order=subject_order,
                        value_order=value_order,
                        record=record,
                        question=question,
                        gold=gold,
                    )
                )
    return rows


def make_rows():
    return _rows(_GROUP_NAMES, 0, "revisions")


def make_calibration_rows():
    return _rows(_CALIBRATION_NAMES, 8, "revisions-cal")
