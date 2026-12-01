"""The V26 Phase B contamination guard and partition (docs/v26/PHASE_B.md).

Phase B distils inline answers into latent memory on BoolQ and SQuAD v1.1 train
passages. Before any teacher forward, a whole passage group is excluded when any
member text (a passage or a question) matches a reference text: BoolQ
validation, every SQuAD validation context, the other dataset's train passages,
the MMLU-570 and MMLU-Pro-280 items. The kept groups are ranked by
``sha256("v26-phaseb-part:" + dataset + ":" + group)`` into the sealed v1.0
confirmation reserve, Phase B's replication panel and the train pool.

- **Words** come from ``natural_memory.squad_normalize`` (lowercase, no
  punctuation, no articles, single spaces). A text without words carries no
  content: it matches nothing and merges with nothing. A reference or a group
  with no such text is refused, because the guard could not check it (an empty
  or misread input must not pass as clean).
- **A 13-gram** is 13 consecutive words, keyed by the 16-byte BLAKE2b digest of
  the words joined by single spaces (``preservation_bank``'s span key). Masks
  and owners only accumulate, so a key collision (below 1e-25 at Phase B's
  scale) could add a match or a merge, never hide one.
- **Kinds of match**, strongest first: ``exact`` (equal strings), ``normalized``
  (equal words) and ``ngram13`` (a shared 13-gram). Below 13 words a text can
  match only by equality.
- **Groups:** a SQuAD group is a connected component of article titles whose
  contexts are normalized-equal or share a 13-gram (``article_groups``), so no
  linked text can straddle the reserve, the panel and the train pool; a BoolQ
  group is a connected component of passages that are normalized-equal or share
  a 13-gram (``passage_groups``). BoolQ has no titles, so paragraphs of one
  article that share no 13-gram stay apart (disclosed in the design).

Pure functions: no model, tokenizer, file or state.
"""

from __future__ import annotations

import hashlib
from collections.abc import Collection, Mapping

from .execution import canonical
from .natural_memory import squad_normalize

NGRAM = 13
KINDS = ("exact", "normalized", "ngram13")
PARTITION_PREFIX = "v26-phaseb-part:"
BUCKETS = ("v1_reserve", "panel", "train")
SHARE = 10  # v1_reserve and panel each take ceil(n / SHARE) of n kept groups


def _require(ok, why):
    if not ok:
        raise ValueError(why)


def _name(value, what):
    _require(isinstance(value, str) and value != "", f"{what} must be a nonempty string")
    return value


def _dataset(value):
    _require(":" not in _name(value, "dataset"), "dataset must not contain ':' (rank separator)")
    return value


def _collection(values, what):
    """A sized collection that is not itself a string (a string iterates characters)."""
    _require(
        isinstance(values, Collection) and not isinstance(values, (str, bytes)),
        f"{what}: a collection, not a single string",
    )
    return values


def _texts(values, what):
    _require(all(isinstance(v, str) for v in _collection(values, what)), f"{what}: strings only")
    return values


def _sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


def _words(text):
    return squad_normalize(text).split()


def _grams(words):
    return (" ".join(words[i : i + NGRAM]) for i in range(len(words) - NGRAM + 1))


def _key(gram):
    return hashlib.blake2b(gram.encode(), digest_size=16).digest()


def text_sha256(text):
    """SHA-256 hex of a text's UTF-8 bytes: how records name a member or passage."""
    _require(isinstance(text, str), "text must be a string")
    return _sha256(text)


def grams(text):
    """A text's 13-grams of normalized words, in order; none below 13 words."""
    _require(isinstance(text, str), "text must be a string")
    return list(_grams(_words(text)))


def canonical_sha256(value):
    """SHA-256 hex of a JSON value's canonical form (``execution.canonical``)."""
    return _sha256(canonical(value))


def passage_groups(passages):
    """BoolQ's groups: components of passages that are normalized-equal or share a 13-gram.

    Union-find over the distinct passages. Returns one group id per passage, in
    input order. A group's id is the SHA-256 of its distinct member passages'
    ``text_sha256`` values, sorted and joined by newlines, so it names the
    component alone, whatever the input order or duplication.
    """
    texts = _texts(passages, "passages")
    parent, node_of_words, node_of_text, owner = [], {}, {}, {}

    def root(node):
        top = node
        while parent[top] != top:
            top = parent[top]
        while parent[node] != top:
            parent[node], node = top, parent[node]
        return top

    for text in dict.fromkeys(texts):
        words = _words(text)
        normalized = " ".join(words)
        node = node_of_words.get(normalized) if words else None
        if node is None:
            node = len(parent)
            parent.append(node)
            if words:
                node_of_words[normalized] = node
            for gram in _grams(words):
                first = owner.setdefault(_key(gram), node)
                if first != node:
                    a, b = root(first), root(node)
                    if a != b:
                        parent[max(a, b)] = min(a, b)
        node_of_text[text] = node
    members = {}
    for text, node in node_of_text.items():
        members.setdefault(root(node), []).append(text_sha256(text))
    ids = {top: _sha256("\n".join(sorted(hashes))) for top, hashes in members.items()}
    return [ids[root(node_of_text[text])] for text in texts]


def article_groups(titles, contexts):
    """SQuAD's groups: titles joined when any of their contexts are linked.

    Items (one title and one context each) share a group when they share a
    title or when their contexts fall in one ``passage_groups`` component
    (normalized-equal or a shared 13-gram), transitively. Returns one group id
    per item, in input order: the SHA-256 of the component's distinct titles'
    ``text_sha256`` values, sorted and joined by newlines, so it names the
    component alone, whatever the input order or duplication.
    """
    titles = _texts(titles, "titles")
    contexts = _texts(contexts, "contexts")
    _require(len(titles) == len(contexts), "One title per context")
    linked = passage_groups(contexts)
    parent = {}

    def root(node):
        parent.setdefault(node, node)
        top = node
        while parent[top] != top:
            top = parent[top]
        while parent[node] != top:
            parent[node], node = top, parent[node]
        return top

    for title, component in zip(titles, linked, strict=True):
        a, b = root(("title", title)), root(("context", component))
        if a != b:
            parent[max(a, b)] = min(a, b)
    members = {}
    for title in dict.fromkeys(titles):
        members.setdefault(root(("title", title)), set()).add(text_sha256(title))
    ids = {top: _sha256("\n".join(sorted(hashes))) for top, hashes in members.items()}
    return [ids[root(("title", title))] for title in titles]


def _index(references):
    """One bit per reference, OR-ed into masks by raw text, words and 13-gram key.

    Each reference's summary gives its ``priority`` (0 is first), what it
    contributed (texts given, distinct normalized texts, 13-gram positions) and
    ``sha256``, the SHA-256 of its distinct texts' ``text_sha256`` values sorted
    and joined by newlines (named like a BoolQ group: free of order and duplicates).
    """
    _require(
        isinstance(references, Mapping) and len(references) > 0,
        "references: a nonempty mapping of name to texts",
    )
    exact, normal, keyed, summary = {}, {}, {}, {}
    for bit, (name, texts) in enumerate(references.items()):
        _name(name, "reference name")
        flag, words_of, distinct = 1 << bit, {}, set(_texts(texts, f"reference {name!r}"))
        for text in distinct:
            words = _words(text)
            if words:
                exact[text] = exact.get(text, 0) | flag
                words_of.setdefault(" ".join(words), words)
        _require(words_of, f"reference {name!r}: no text with words (empty or misread)")
        positions = 0
        for normalized, words in words_of.items():
            normal[normalized] = normal.get(normalized, 0) | flag
            positions += max(0, len(words) - NGRAM + 1)
            for gram in _grams(words):
                key = _key(gram)
                keyed[key] = keyed.get(key, 0) | flag
        summary[name] = dict(
            priority=bit,
            texts=len(texts),
            normalized=len(words_of),
            grams=positions,
            sha256=_sha256("\n".join(sorted(map(_sha256, distinct)))),
        )
    return list(references), exact, normal, keyed, summary


def exclusions(dataset, groups, references):
    """The whole groups that touch any reference text, and the guard's canonical hash.

    ``groups`` maps each group id to its member texts (passages and questions);
    ``references`` maps each reference name to its texts, in priority order. A
    reference or a group without a text that has words is refused (ValueError).
    A group is excluded when any member matches any reference text (``KINDS``).
    Its record names the first reference, in that order, that the group matches;
    the strongest kind of match with it; the ``text_sha256`` of a member making
    that match (the smallest, when several do); and every reference it matches,
    each with its strongest kind. Records are sorted by group id. ``references``
    summarizes each reference (``_index``: priority, counts and content hash).
    ``sha256`` is ``canonical_sha256`` of every other field of the result, so it
    binds the exclusion list to the dataset, the counts of groups and members, and
    each reference's priority, counts and content: a reference that is reordered,
    changed or misread changes it even when the list does not. Nothing depends on
    the order of groups, members or reference texts, or on the process hash seed.
    """
    _dataset(dataset)
    _require(isinstance(groups, Mapping), "groups: a mapping of group id to member texts")
    names, exact, normal, keyed, summary = _index(references)
    records, members = [], 0
    for group in sorted(_name(g, "group id") for g in groups):
        best, worded = {}, False
        for text in set(_texts(groups[group], f"group {group!r}")):
            members += 1
            words = _words(text)
            if not words:
                continue
            worded = True
            reach = 0
            for gram in _grams(words):
                reach |= keyed.get(_key(gram), 0)
            masks = (exact.get(text, 0), normal.get(" ".join(words), 0), reach)
            if not any(masks):
                continue
            member = text_sha256(text)
            for rank, mask in enumerate(masks):
                while mask:
                    bit = (mask & -mask).bit_length() - 1
                    mask &= mask - 1
                    best[bit] = min(best.get(bit, (rank, member)), (rank, member))
        _require(worded, f"group {group!r}: no member text with words (empty or misread)")
        if best:
            first = min(best)
            rank, member = best[first]
            records.append(
                dict(
                    dataset=dataset,
                    group=group,
                    reference=names[first],
                    kind=KINDS[rank],
                    member_sha256=member,
                    matches={names[bit]: KINDS[r] for bit, (r, _) in sorted(best.items())},
                )
            )
    guard = dict(
        dataset=dataset, groups=len(groups), members=members, excluded=records, references=summary
    )
    return dict(guard, sha256=canonical_sha256(guard))


def partition_rank(dataset, group):
    """The rank key ``sha256("v26-phaseb-part:" + dataset + ":" + group)``, hex."""
    return _sha256(f"{PARTITION_PREFIX}{_dataset(dataset)}:{_name(group, 'group id')}")


def partition(dataset, groups):
    """Split kept groups into ``v1_reserve``, ``panel`` and ``train`` by hash rank.

    Groups are ranked by ``partition_rank``, ascending (ties, which need a
    SHA-256 collision, by id). With ``n`` groups and ``k = ceil(n / 10)``, the
    lowest ``k`` are the sealed v1.0 confirmation reserve, the next ``k`` (or
    what remains) the replication panel, and the rest the train pool. Ceiling
    rather than floor: each held-out share is a full tenth or more whenever
    ``n >= 2``. Returns ``{group: bucket}`` in rank order: disjoint and
    exhaustive by construction, and independent of the input order.
    """
    _dataset(dataset)
    _collection(groups, "groups")
    ranked = sorted((partition_rank(dataset, group), group) for group in groups)
    _require(len({group for _, group in ranked}) == len(ranked), "group ids must be distinct")
    k = -(-len(ranked) // SHARE)
    return {group: BUCKETS[min(i // k, 2)] for i, (_, group) in enumerate(ranked)}
