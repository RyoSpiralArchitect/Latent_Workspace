"""V26 Phase B contamination guard and partition on small fixtures: whole-group
exclusion by exact, normalized and 13-gram matches (12 words never suffice),
BoolQ union-find groups, cross-dataset references, refusal of a reference or
group without words, the canonical guard hash that binds every reference, and
the hash-ranked v1_reserve / panel / train split."""

import hashlib
import json
import os
import random
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from latent_workspace import contamination as ct
from latent_workspace.natural_memory import squad_normalize

SRC = Path(__file__).resolve().parents[1] / "src"


def run(prefix, n, start=0):
    """``n`` distinct article-free words: prefix<start>, prefix<start + 1>, ..."""
    return [f"{prefix}{i}" for i in range(start, start + n)]


def text(*runs):
    return " ".join(word for words in runs for word in words)


def reference_counts(summary):
    """Each reference's (texts given, distinct normalized texts, 13-gram positions)."""
    return {name: (s["texts"], s["normalized"], s["grams"]) for name, s in summary.items()}


def named(*texts):
    """SHA-256 of the distinct texts' text_sha256 values, sorted, joined by newlines."""
    joined = "\n".join(sorted({ct.text_sha256(t) for t in texts}))
    return hashlib.sha256(joined.encode()).hexdigest()


SHARED = run("s", 13)
REFERENCE = text(run("r", 10), SHARED, run("t", 10))


# -- words and grams -------------------------------------------------------------


def test_grams_are_13_consecutive_squad_normalized_words():
    raw = "The " + ", ".join(w.upper() for w in run("w", 14)) + "!"
    assert squad_normalize(raw).split() == run("w", 14)
    assert ct.grams(raw) == [text(run("w", 13)), text(run("w", 13, 1))]
    assert ct.grams(text(run("w", 12))) == [] and ct.grams("A an the.") == []
    assert ct.NGRAM == 13 and ct.KINDS == ("exact", "normalized", "ngram13")


# -- exclusion -------------------------------------------------------------------


@pytest.mark.parametrize(
    "member,kind",
    [
        (REFERENCE, "exact"),
        ("The " + REFERENCE.upper().replace(" ", ",  ") + "!", "normalized"),
        (text(run("m", 4), SHARED, run("n", 4)), "ngram13"),
    ],
)
def test_each_kind_of_match_excludes_the_whole_group(member, kind):
    groups = {
        "hit": [text(run("p", 30)), member, "Does it match?"],
        "clean": [text(run("c", 30)), "Does it match?"],
    }
    out = ct.exclusions("squad", groups, {"squad_validation_contexts": [REFERENCE]})
    assert out["excluded"] == [
        dict(
            dataset="squad",
            group="hit",
            reference="squad_validation_contexts",
            kind=kind,
            member_sha256=ct.text_sha256(member),
            matches={"squad_validation_contexts": kind},
        )
    ]
    assert out["groups"] == 2 and out["members"] == 5


def test_the_13_gram_boundary_counts_normalized_words():
    """12 shared words never exclude; an article inside a 13-token span is not a word."""
    reference = text(run("r", 10), SHARED[:6], ["the"], SHARED[6:], run("t", 10))
    groups = {
        "twelve": [text(run("m", 10), SHARED[:12], run("n", 10))],
        "thirteen": [text(run("m", 10), SHARED, run("n", 10))],
        "punctuated": [" ".join(w.upper() + "," for w in SHARED) + " and then more words"],
        "article": [text(run("m", 10), SHARED[:6], ["the"], SHARED[6:12], run("n", 10))],
    }
    out = ct.exclusions("squad", groups, {"ref": [reference]})
    assert {r["group"]: r["kind"] for r in out["excluded"]} == dict(
        punctuated="ngram13", thirteen="ngram13"
    )


def test_questions_are_members_and_short_texts_match_only_by_equality():
    contains = text(run("r", 10), ["is sky blue in summer"], run("t", 10))
    refs = {"boolq_validation": ["is sky blue", contains]}
    groups = {
        "question": [text(run("p", 30)), "Is the Sky blue?"],
        "inside": [text(run("c", 30)), "is sky blue in summer"],
    }
    out = ct.exclusions("boolq", groups, refs)
    assert [(r["group"], r["kind"]) for r in out["excluded"]] == [("question", "normalized")]
    assert out["excluded"][0]["member_sha256"] == ct.text_sha256("Is the Sky blue?")


def test_first_reference_follows_priority_and_every_match_is_listed():
    member = text(run("m", 20))
    refs = {
        "mmlu570": [text(run("z", 3), run("m", 13))],
        "boolq_validation": [member],
        "mmlu_pro280": ["entirely unrelated words"],
    }
    groups = {"g": [member, "A question?"]}
    first = ct.exclusions("boolq", groups, refs)["excluded"][0]
    assert (first["reference"], first["kind"]) == ("mmlu570", "ngram13")
    assert first["matches"] == dict(mmlu570="ngram13", boolq_validation="exact")
    swapped = ct.exclusions("boolq", groups, dict(reversed(list(refs.items()))))["excluded"][0]
    assert (swapped["reference"], swapped["kind"]) == ("boolq_validation", "exact")
    assert swapped["matches"] == first["matches"]


def test_strongest_kind_then_smallest_member_hash_names_the_match():
    a, b = text(run("a", 15)), text(run("b", 15))
    weak = text(run("x", 2), run("a", 13))
    out = ct.exclusions("squad", {"g": [weak, a, b]}, {"ref": [a, b]})
    record = out["excluded"][0]
    assert record["kind"] == "exact"
    assert record["member_sha256"] == min(ct.text_sha256(a), ct.text_sha256(b))
    only_weak = ct.exclusions("squad", {"g": [weak]}, {"ref": [a, b]})["excluded"][0]
    assert only_weak["kind"] == "ngram13" and only_weak["member_sha256"] == ct.text_sha256(weak)


def test_cross_dataset_matches_exclude_on_both_sides():
    shared = run("x", 13)
    boolq_passages = [text(run("b", 5), shared, run("c", 5)), text(run("d", 40))]
    squad_rows = [
        ("Article_A", text(run("e", 5), shared, run("f", 5)), "What is shared?"),
        ("Article_A", text(run("e", 40, 5)), "What else?"),
        ("Article_B", text(run("g", 40)), "What is clean?"),
    ]
    boolq_ids = ct.passage_groups(boolq_passages)
    boolq_groups = {g: [p, "Is it clean?"] for g, p in zip(boolq_ids, boolq_passages, strict=True)}
    squad_groups = {}
    for title, context, question in squad_rows:
        squad_groups.setdefault(title, []).extend([context, question])
    validation = {"squad_validation_contexts": [text(run("v", 30))]}
    boolq = ct.exclusions(
        "boolq", boolq_groups, dict(validation, squad_train=[c for _, c, _ in squad_rows])
    )
    squad = ct.exclusions("squad", squad_groups, dict(validation, boolq_train=boolq_passages))
    assert [(r["group"], r["reference"]) for r in boolq["excluded"]] == [
        (boolq_ids[0], "squad_train")
    ]
    assert [(r["group"], r["reference"]) for r in squad["excluded"]] == [
        ("Article_A", "boolq_train")
    ]


def test_texts_without_words_match_and_merge_nothing():
    """Raw-equal ``The.`` on both sides is no match: it carries no word."""
    groups = {"g": ["The.", "?", "a an the", "Real words?"]}
    out = ct.exclusions("boolq", groups, {"r": ["The.", "!!", "", "other words"]})
    assert out["excluded"] == [] and reference_counts(out["references"]) == {"r": (4, 1, 0)}
    first, second = ct.passage_groups(["The.", "An!"])
    assert first != second


def test_an_input_without_words_is_refused_by_name():
    """The guard fails closed: an empty or misread input never passes as clean."""
    passage, good = text(run("p", 30)), {"boolq_validation": [text(run("v", 30))]}
    for empty in ([], ["", "?", "The."]):
        with pytest.raises(ValueError, match="reference 'mmlu570': no text with words"):
            ct.exclusions("boolq", {"g": [passage]}, dict(good, mmlu570=empty))
    for empty in ([], ["", "The?"]):
        with pytest.raises(ValueError, match="group 'g': no member text with words"):
            ct.exclusions("boolq", {"f": [passage], "g": empty}, good)


def test_reference_summary_counts_texts_distinct_words_and_gram_positions():
    long = text(run("w", 20))
    given = [long, long, long.upper() + ".", "short text", "The"]
    out = ct.exclusions("squad", {"g": ["x"]}, {"ref": given, "other": ["more words"]})
    assert out["references"]["ref"] == dict(
        priority=0, texts=5, normalized=2, grams=8, sha256=named(*given)
    )
    assert out["references"]["other"] == dict(
        priority=1, texts=1, normalized=1, grams=0, sha256=named("more words")
    )


def test_the_guard_hash_binds_every_reference_and_the_dataset():
    """The list alone would not show a reference that was reordered, changed or misread."""
    member, other = text(run("m", 20)), text(run("u", 20))
    groups = {"g": [member, "A question?"], "h": [text(run("h", 20)), "Clean?"]}
    refs = {"one": [member, "unrelated words"], "two": [other]}
    out = ct.exclusions("boolq", groups, refs)
    assert [(r["group"], r["reference"]) for r in out["excluded"]] == [("g", "one")]
    lookalike = dict(refs, two=[text(run("w", 20))])  # the same counts, other content
    summary = ct.exclusions("boolq", groups, lookalike)["references"]
    assert reference_counts(summary) == reference_counts(out["references"])
    for changed in (lookalike, dict(refs, two=[other, "more words"]), dict(reversed(refs.items()))):
        again = ct.exclusions("boolq", groups, changed)
        assert again["excluded"] == out["excluded"] and again["sha256"] != out["sha256"]
    clean = {"h": groups["h"]}
    boolq, squad = ct.exclusions("boolq", clean, refs), ct.exclusions("squad", clean, refs)
    assert boolq["excluded"] == squad["excluded"] == [] and boolq["sha256"] != squad["sha256"]


def test_the_guard_and_its_hash_are_canonical_and_order_free():
    groups = {
        "Beta": [REFERENCE, "q1?"],
        "Alpha": [text(run("a", 4), SHARED, run("b", 4)), "q2?"],
        "Gamma": [text(run("g", 30)), "q3?"],
        "Delta": ["Q4?", text(run("d", 30))],
    }
    refs = {"one": [REFERENCE, "unrelated text"], "two": ["q4"]}
    out = ct.exclusions("squad", groups, refs)
    assert [(r["group"], r["kind"]) for r in out["excluded"]] == [
        ("Alpha", "ngram13"),
        ("Beta", "exact"),
        ("Delta", "normalized"),
    ]
    shuffled = {g: list(reversed(m)) for g, m in reversed(list(groups.items()))}
    assert ct.exclusions("squad", shuffled, {n: t[::-1] for n, t in refs.items()}) == out
    body = {key: value for key, value in out.items() if key != "sha256"}
    assert set(body) == {"dataset", "groups", "members", "excluded", "references"}
    blob = json.dumps(body, sort_keys=True, separators=(",", ":"))
    assert out["sha256"] == hashlib.sha256(blob.encode()).hexdigest() == ct.canonical_sha256(body)
    edited = dict(body, excluded=[dict(out["excluded"][0], kind="exact"), *out["excluded"][1:]])
    assert ct.canonical_sha256(edited) != out["sha256"]


# -- BoolQ groups ----------------------------------------------------------------


def test_boolq_union_find_merges_transitively_and_names_components_by_members():
    g1, g2 = run("g", 13), run("h", 13)
    a = text(run("a", 5), g1, run("a", 5, 5))
    b = text(g1, run("b", 3), g2)
    c = text(run("c", 4), g2, run("c", 4, 4))
    d = text(run("d", 20))
    e = "The " + d.upper() + "!"
    f = text(run("f", 20))
    passages = [a, b, c, d, e, f, a]
    ids = ct.passage_groups(passages)
    assert ids[0] == ids[1] == ids[2] == ids[6] and ids[3] == ids[4]
    assert len({ids[0], ids[3], ids[5]}) == 3
    assert not set(ct.grams(a)) & set(ct.grams(c))
    assert len(set(ct.passage_groups([a, c]))) == 2
    assert (ids[0], ids[3], ids[5]) == (named(a, b, c), named(d, e), named(f))
    order = [5, 2, 6, 0, 4, 1, 3]
    assert ct.passage_groups([passages[i] for i in order]) == [ids[i] for i in order]


def test_short_normalized_equal_passages_merge_without_a_shared_13_gram():
    """Below 13 words only normalized equality joins two passages (d and e above
    also share 13-grams, so they cannot show this path)."""
    same, alike, other = "Yes, it is the same river.", "yes it is same river", "Yes, a river."
    assert ct.grams(same) == ct.grams(alike) == []
    first, second, third = ct.passage_groups([same, alike, other])
    assert first == second == named(same, alike) and third == named(other)


def test_guarded_partition_drops_whole_groups_and_splits_the_rest():
    """BoolQ rows -> components -> guard -> partition of the kept groups only."""
    leak, chain = run("v", 13), run("k", 13)
    contaminated, chained = text(run("a", 3), leak, chain), text(chain, run("b", 10))
    rows = [(contaminated, "q one?"), (chained, "q two?"), (chained, "q three?")]
    rows += [(text(run(f"o{i}x", 20)), f"question {i}?") for i in range(30)]
    ids = ct.passage_groups([p for p, _ in rows])
    groups = {}
    for (passage, question), group in zip(rows, ids, strict=True):
        groups.setdefault(group, []).extend([passage, question])
    out = ct.exclusions("boolq", groups, {"boolq_validation": [text(run("z", 2), leak)]})
    excluded = {r["group"] for r in out["excluded"]}
    assert excluded == {ids[0]} and ids[0] == ids[1] == ids[2]
    split = ct.partition("boolq", [g for g in groups if g not in excluded])
    assert set(split) | excluded == set(groups) and not excluded & set(split)
    assert Counter(split.values()) == dict(v1_reserve=3, panel=3, train=24)
    assert [split.get(g, "excluded") for g in ids[:3]] == ["excluded"] * 3


# -- partition -------------------------------------------------------------------


def test_partition_rank_is_the_documented_sha256():
    expected = hashlib.sha256(b"v26-phaseb-part:squad:Normans").hexdigest()
    assert ct.partition_rank("squad", "Normans") == expected
    assert ct.partition_rank("boolq", "Normans") != expected


@pytest.mark.parametrize(
    "n,sizes",
    [
        (0, (0, 0, 0)),
        (1, (1, 0, 0)),
        (2, (1, 1, 0)),
        (9, (1, 1, 7)),
        (10, (1, 1, 8)),
        (11, (2, 2, 7)),
        (20, (2, 2, 16)),
        (21, (3, 3, 15)),
        (442, (45, 45, 352)),
        (1000, (100, 100, 800)),
        (1001, (101, 101, 799)),
    ],
)
def test_partition_sizes_take_the_ceiling_of_each_tenth(n, sizes):
    counts = Counter(ct.partition("boolq", [f"group-{i}" for i in range(n)]).values())
    assert tuple(counts[bucket] for bucket in ct.BUCKETS) == sizes


def test_partition_is_deterministic_disjoint_exhaustive_and_order_free():
    ids = [f"Article_{i}" for i in range(437)]
    out = ct.partition("squad", ids)
    assert set(out) == set(ids) and len(out) == len(ids)
    shuffled = random.Random(3).sample(ids, len(ids))
    for again in (ct.partition("squad", shuffled), ct.partition("squad", set(ids))):
        assert again == out and list(again) == list(out)
    ranks = {
        bucket: sorted(ct.partition_rank("squad", g) for g, b in out.items() if b == bucket)
        for bucket in ct.BUCKETS
    }
    assert [len(ranks[b]) for b in ct.BUCKETS] == [44, 44, 349]
    assert ranks["v1_reserve"][-1] < ranks["panel"][0] and ranks["panel"][-1] < ranks["train"][0]
    assert ct.partition("boolq", ids) != out


# -- validation and process independence -----------------------------------------


@pytest.mark.parametrize(
    "call",
    [
        lambda: ct.partition("boolq", ["a", "a"]),
        lambda: ct.partition("bool:q", ["a"]),
        lambda: ct.partition("", []),
        lambda: ct.partition("boolq", "ab"),
        lambda: ct.partition("boolq", ["a", 3]),
        lambda: ct.partition("boolq", [""]),
        lambda: ct.exclusions("boolq", {"g": "one passage, not a list"}, {"r": ["x"]}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {"r": "x"}),
        lambda: ct.exclusions("boolq", {"g": [None]}, {"r": ["x"]}),
        lambda: ct.exclusions("boolq", {"": ["x"]}, {"r": ["x"]}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {"": ["x"]}),
        lambda: ct.exclusions("boolq", [("g", ["x"])], {"r": ["x"]}),
        lambda: ct.exclusions("squad:train", {"g": ["x"]}, {"r": ["x"]}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {"r": []}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {"r": ["", "?", "The."]}),
        lambda: ct.exclusions("boolq", {"g": ["x"]}, {"r": ["x"], "s": []}),
        lambda: ct.exclusions("boolq", {"g": []}, {"r": ["x"]}),
        lambda: ct.exclusions("boolq", {"g": ["", "?"]}, {"r": ["x"]}),
        lambda: ct.passage_groups("one passage"),
        lambda: ct.passage_groups([b"bytes"]),
        lambda: ct.grams(None),
    ],
)
def test_malformed_inputs_are_refused(call):
    with pytest.raises(ValueError):
        call()


def linked(prefix, m, lead):
    """``m`` passages in one BoolQ component: passage j opens with its own ``lead``
    words ``{prefix}{j}x0 ...``, then holds the 13-word links it shares with passages
    j - 1 and j + 1, and shares no other 13-gram."""
    links = [run(f"{prefix}l{j}x", 13) for j in range(m - 1)]
    return [text(run(f"{prefix}{j}x", lead), *links[max(j - 1, 0) : j + 1]) for j in range(m)]


def fixture():
    """BoolQ-like rows and references. In four groups (``ties``) several members match
    the group's first reference with the same kind, so only the smallest member hash,
    never the order a set yields them in, may name the match."""
    leak, chain = run("v", 13), run("k", 13)
    exact, gram, mixed = linked("e", 4, 3), linked("g", 4, 13), linked("m", 4, 13)
    asked, questions = linked("n", 3, 3), ["Is it N0?", "Was it N1?", "Can it N2?"]
    passages = [
        text(run("a", 3), leak, chain),
        text(chain, run("b", 10)),
        "The " + text(run("c", 20)).upper() + ".",
        text(run("c", 20)),
        *[text(run(f"o{i}x", 16)) for i in range(12)],
        *exact,
        *gram,
        *mixed,
    ]
    rows = [(p, f"question {i}?") for i, p in enumerate(passages)]
    rows += zip(asked, questions, strict=True)
    leads = [text(run("y", 2), p.split()[:13]) for p in gram + mixed[1:]]  # 13-word openings
    references = {
        "boolq_validation": [
            text(run("z", 2), leak),
            "Is it?",
            *leads,
            *[squad_normalize(q) for q in questions],
        ],
        "squad_validation_contexts": [text(run("o3x", 16)), text(run("q", 2), run("o5x", 13, 2))],
        "mmlu570": [text(run("c", 20)), *exact, mixed[0]],
    }
    ties = [
        (exact, "mmlu570", "exact"),
        (gram, "boolq_validation", "ngram13"),
        (mixed[1:], "boolq_validation", "ngram13"),
        (questions, "boolq_validation", "normalized"),
    ]
    return dict(rows=rows, references=references, ties=ties)


GUARD = """
import json, sys
from latent_workspace import contamination as ct

def grouped(fixture):
    ids = ct.passage_groups([passage for passage, _ in fixture["rows"]])
    groups = {}
    for group, (passage, question) in zip(ids, fixture["rows"]):
        groups.setdefault(group, []).extend([passage, question])
    return ids, groups

def digest(fixture):
    ids, groups = grouped(fixture)
    out = ct.exclusions("boolq", groups, fixture["references"])
    kept = sorted(set(ids) - {r["group"] for r in out["excluded"]})
    return ct.canonical_sha256([ids, out, ct.partition("boolq", kept)])

if __name__ == "__main__":
    print(digest(json.loads(sys.argv[1])))
"""


def test_results_do_not_depend_on_the_process_hash_seed():
    """Sets of strings iterate in a per-process order; nothing may depend on it. The
    fixture's tied groups make a set-order tie-break change the digest across seeds."""
    data = fixture()
    namespace = {"__name__": "in_process"}
    exec(GUARD, namespace)
    ids, groups = namespace["grouped"](data)
    out = ct.exclusions("boolq", groups, data["references"])
    assert len(set(ids)) == 18 and len(out["excluded"]) == 8
    for tied, reference, kind in data["ties"]:
        (record,) = [r for r in out["excluded"] if tied[0] in groups[r["group"]]]
        assert len(tied) >= 3 and set(tied) <= set(groups[record["group"]])
        assert (record["reference"], record["kind"]) == (reference, kind)
        assert record["member_sha256"] == min(map(ct.text_sha256, tied))
        for member in tied:  # each alone makes the group's match: a genuine tie
            (alone,) = ct.exclusions("boolq", {"g": [member]}, data["references"])["excluded"]
            assert (alone["reference"], alone["kind"]) == (reference, kind)
    expected = namespace["digest"](data)
    for seed in ("0", "1"):
        env = dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=str(SRC))
        done = subprocess.run(
            [sys.executable, "-B", "-c", GUARD, json.dumps(fixture())],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        assert done.stdout.strip() == expected


# -- SQuAD article groups (titles linked through their contexts) -------------------

LINKED = "red orange yellow green blue indigo violet black white grey pink brown cyan"  # 13 words


def test_titles_linked_by_a_shared_13_gram_form_one_group():
    titles = ["Alpha", "Alpha", "Beta", "Gamma", "Delta"]
    contexts = [
        "alpha one " + LINKED,
        "alpha two has its own words entirely different from all of the others here",
        "beta text " + LINKED + " and more",
        "gamma is linked to delta through this exact sentence of thirteen plain words ok",
        "delta: gamma is linked to delta through this exact sentence of thirteen plain words",
    ]
    ids = ct.article_groups(titles, contexts)
    assert ids[0] == ids[1] == ids[2]  # Alpha and Beta share a 13-gram
    assert ids[3] == ids[4] != ids[0]  # Gamma and Delta share another
    assert len(set(ids)) == 2


def test_unlinked_titles_stay_apart_and_ids_ignore_order():
    titles = ["A", "B", "A"]
    contexts = ["first article words here", "second article words here", "more first words"]
    ids = ct.article_groups(titles, contexts)
    assert ids[0] == ids[2] != ids[1]
    order = [2, 0, 1]
    again = ct.article_groups([titles[i] for i in order], [contexts[i] for i in order])
    assert [again[order.index(i)] for i in range(3)] == ids


def test_article_groups_are_transitive_and_validate_input():
    titles = ["T1", "T2", "T3"]
    a = "one two three four five six seven eight nine ten eleven twelve thirteen"
    b = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu"
    contexts = [a, a + " " + b, b + " tail"]
    ids = ct.article_groups(titles, contexts)
    assert len(set(ids)) == 1
    with pytest.raises(ValueError, match="One title per context"):
        ct.article_groups(["T1"], [a, b])
