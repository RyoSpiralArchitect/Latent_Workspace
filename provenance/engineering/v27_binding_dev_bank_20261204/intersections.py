"""Input-only development family: intersect a permit with a current pass.

The first ordering factor reverses the two *permit* entries; the second
independently reverses the two *pass blocks*. Both move evidence used in
the answer. Within a block, current/spare order and code order are fixed
for a subject within a group, not factorially crossed. For the changed
subject we exchange one code on the current pass with one on the spare:
even the per-subject word bag is invariant across sides. The spare pass
is a real distractor, not a missing-answer condition. Choosing the code
that repeats across the two relevant lists is a valid solution, so this
family alone cannot identify an internal implementation of intersection.
"""

import re
from itertools import product

_CODES = ("green", "blue", "red", "black")
_PRIMARY = (
    ("Iris", "Otto"),
    ("Cara", "Leon"),
    ("Nina", "Bram"),
    ("Elin", "Hugo"),
    ("Theo", "Mara"),
    ("Ivan", "Zora"),
    ("Cora", "Ugo"),
    ("Odin", "Ruth"),
)
_CALIBRATION = (("Faye", "Paco"), ("Erin", "Lars"))
_QUESTION = "Which code is on both {name}'s permit and current pass?"
_QUERY = re.compile(r"Which code is on both ([A-Z][a-z]+)'s permit and current pass\?")
_ENTRY = re.compile(r"([A-Z][a-z]+)'s (permit|current pass|spare pass): ([a-z]+), ([a-z]+)\.")


def solve(record, question):
    """Recover the one common code from the literal record, failing closed."""
    match = _QUERY.fullmatch(question)
    if match is None:
        raise ValueError("invalid intersection query")
    subject = match.group(1)
    cards = {}
    for line in record.splitlines():
        entry = _ENTRY.fullmatch(line)
        if entry is None:
            raise ValueError("invalid card line")
        name, kind, first, second = entry.groups()
        deck = cards.setdefault(name, {})
        if kind in deck or first == second or first not in _CODES or second not in _CODES:
            raise ValueError("duplicate card or invalid code pair")
        deck[kind] = {first, second}
    if len(cards) != 2 or subject not in cards:
        raise ValueError("expected two subjects including the queried subject")
    answers = {}
    for name, deck in cards.items():
        if set(deck) != {"permit", "current pass", "spare pass"}:
            raise ValueError("incomplete card deck")
        overlap = deck["permit"] & deck["current pass"]
        if len(overlap) != 1:
            raise ValueError("missing or ambiguous intersection")
        answers[name] = next(iter(overlap))
    return answers[subject]


def _card(name, kind, ordered, reverse):
    first, second = ordered[::-1] if reverse else ordered
    return f"{name}'s {kind}: {first}, {second}."


def _rows(split, pairs, offset):
    rows = []
    for i, names in enumerate(pairs):
        j = i + offset
        a, b, c, d = (_CODES[(j + k) % 4] for k in range(4))
        edited = (j % 2) ^ ((j // 4) % 2)
        group_id = f"intersections-{split}-{i + 1:02d}"
        for side, subject_order, value_order in product(range(2), repeat=3):
            permits, passes, answers = [], [], []
            for who, name in enumerate(names):
                # Reading the other subject's current pass must not fix the
                # bystander by accident. Its intersection with that permit
                # is the *wrong* alternative d, on both sides. In the other
                # direction the wrong subject returns a constant a or b.
                if who == edited:
                    x, y, u, v = a, b, d, c
                else:
                    filler, extra = (a, b) if j % 2 else (b, a)
                    x, y, u, v = c, d, filler, extra
                live, spare = (y, x) if who == edited and side else (x, y)
                permits.append(_card(name, "permit", (x, y), (j // 2 + who) % 2))
                block = [
                    _card(name, "current pass", (live, u), (j + who) % 2),
                    _card(name, "spare pass", (spare, v), (j // 2 + who + 1) % 2),
                ]
                passes.append(block[::-1] if (j // 2 + who) % 2 else block)
                answers.append(live)
            permit_lines = permits[::-1] if subject_order else permits
            pass_blocks = passes[::-1] if value_order else passes
            record = "\n".join([*permit_lines, *pass_blocks[0], *pass_blocks[1]])
            for who, name in enumerate(names):
                question = _QUESTION.format(name=name)
                # Expected keys come from the construction, while the solver
                # uses only the rendered strings and knows no layout or side.
                if solve(record, question) != answers[who]:
                    raise ValueError("constructed key and visible record disagree")
                rows.append(
                    {
                        "family": "intersections",
                        "group_id": group_id,
                        "side": side,
                        "question_role": "changed" if who == edited else "stable",
                        "subject_order": subject_order,
                        "value_order": value_order,
                        "record": record,
                        "question": question,
                        "gold": answers[who],
                    }
                )
    return rows


def make_rows():
    """Eight development groups; the 16 rerenderings/group are not replications."""
    return _rows("dev", _PRIMARY, 0)


def make_calibration_rows():
    """Two separately named calibration groups, never members of the main 128."""
    return _rows("cal", _CALIBRATION, 9)
