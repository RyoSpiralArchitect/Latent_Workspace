"""V26 Phase B rows: Phase A's natural-passage rendering promoted into the engine, and
the distillation layouts with their logit-position maps.

The tokenizer is a real fast tokenizer (word level, Mistral v0.3's special ids 0-4 and
the pinned candidate ids " no" = 1476, " yes" = 5849); hosts are tiny Mistrals. No
pretrained weights, downloads or network.
"""

import ast
import copy
import hashlib
import inspect
import json
import os
import platform
import sys
from pathlib import Path

import pytest
import torch

from latent_workspace import execution as ex
from latent_workspace import native_evaluation as ev
from latent_workspace import natural_rows as nr
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.preservation_binding import bind_preservation_targets

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v26_depth_sweep as prep  # noqa: E402

PLAN = ex.read(ROOT / prep.PLAN)
SEALED = ex.read(ROOT / "configs/v26/depth_sweep_20261201/MANIFEST.json")
CUTS = PLAN["cuts"]
BOUNDS = dict(max_memory_tokens=128, max_query_tokens=1024)
VOCAB = nr.CANDIDATES["yes"] + 1
# Source of native_evaluation.encode_chat as it prepared Phase A's sealed inputs.
ENCODE_CHAT_SHA256 = "e761e8d7bf2429f23115a2e78fba08eea09579e587137f31217f586cfa4dfc3a"

BOOLQ = [
    dict(
        question="is the harbor bridge older than the tower",
        passage="The harbor bridge opened in 1932. The tower beside it was finished in 1950.",
        answer=True,
    ),
    dict(
        question="  can the small ferry carry cars \n",
        passage="The small ferry crosses the bay every hour. It carries bicycles, but no cars.",
        answer=False,
    ),
    dict(
        question="Does a {braced} question keep its own mark?",
        passage="A passage with {passage} braces, a café in Zürich and 東京.",
        answer=True,
    ),
    dict(  # internal capitals: Phase A upper-cases the first character and keeps the rest
        question="is the BBC older than NBC",
        passage="The BBC began broadcasting in 1922. NBC began broadcasting in 1926.",
        answer=True,
    ),
]
SQUAD = [
    dict(
        id="sq2",
        title="Harbor",
        context="The harbor bridge opened in 1932 and was designed by Ada Marsh, an engineer.",
        question="  Who designed the harbor bridge? ",
        answers=["Ada Marsh"],
    ),
    dict(
        id="sq1",
        title="Ferry",
        context="The small ferry crosses the bay every hour and carries bicycles.",
        question="How often does the ferry cross the bay?",
        answers=[" every hour "],
    ),
    dict(  # a tab and a newline: Phase A strips all surrounding whitespace, not only spaces
        id="sq3",
        title="Harbor",
        context="The harbor bridge opened in 1932 and was designed by Ada Marsh, an engineer.",
        question="\tWhen did the harbor bridge open?\n",
        answers=["1932"],
    ),
]
QUESTIONS = {
    ("boolq", "is the harbor bridge older than the tower"): (
        "Is the harbor bridge older than the tower?"
    ),
    ("boolq", "  can the small ferry carry cars \n"): "Can the small ferry carry cars?",
    ("boolq", "Does a {braced} question keep its own mark?"): (
        "Does a {braced} question keep its own mark??"
    ),
    ("boolq", "is the BBC older than NBC"): "Is the BBC older than NBC?",
    ("squad", "  Who designed the harbor bridge? "): "Who designed the harbor bridge?",
    ("squad", "How often does the ferry cross the bay?"): "How often does the ferry cross the bay?",
    ("squad", "\tWhen did the harbor bridge open?\n"): "When did the harbor bridge open?",
}
WORDS = [f"word{i}" for i in range(160)]
# Every Phase B selection in both datasets; the first item of each kind is a D-train row.
SELECTED = dict(
    boolq=("d_train", "d_dev", "canary", "d_train"), squad=("d_train", "d_dev", "canary")
)
ITEMS = [
    dict(
        kind="boolq",
        key=f"boolq:train:{i}",
        group=f"passage-{i}",
        selection=selection,
        question=r["question"],
        passage=r["passage"],
        answer=r["answer"],
    )
    for i, (r, selection) in enumerate(zip(BOOLQ, SELECTED["boolq"], strict=True))
] + [
    dict(
        kind="squad",
        key=f"squad:{r['id']}",
        group=r["title"],
        selection=selection,
        question=r["question"],
        passage=r["context"],
        answer=r["answers"][0],
    )
    for r, selection in zip(SQUAD, SELECTED["squad"], strict=True)
]
TEMPLATE = (
    "{{ bos_token }}{% for m in messages %}{% if m['role'] == 'user' %}"
    "{{ '[INST] ' + m['content'] + '[/INST]' }}{% endif %}{% endfor %}"
)


def device():
    return os.environ.get("LTWS_TEST_DEVICE", "cpu")


@pytest.fixture(autouse=True)
def threads():
    before = torch.get_num_threads()
    torch.set_num_threads(2)
    yield
    torch.set_num_threads(before)


@pytest.fixture(scope="module")
def tokenizer():
    """Word-level text; every word of the fixtures and templates is in the vocabulary."""
    from tokenizers import Tokenizer as Backend
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from transformers import PreTrainedTokenizerFast

    texts = [*nr.RENDERING.values(), *WORDS, *QUESTIONS.values()]
    texts += [t for r in BOOLQ for t in (r["question"], r["passage"])]
    texts += [t for r in SQUAD for t in (r["question"], r["context"], *r["answers"])]
    words = {w for text in texts for w, _ in Whitespace().pre_tokenize_str(text)}
    tokens = ["<unk>", "<s>", "</s>", "[INST]", "[/INST]", *sorted(words - {"no", "yes"})]
    assert len(tokens) < nr.CANDIDATES["no"]
    tokens += [f"<unused{i}>" for i in range(len(tokens), VOCAB)]
    tokens[nr.CANDIDATES["no"]], tokens[nr.CANDIDATES["yes"]] = "no", "yes"
    backend = Backend(WordLevel({t: i for i, t in enumerate(tokens)}, unk_token="<unk>"))
    backend.pre_tokenizer = Whitespace()
    fast = PreTrainedTokenizerFast(
        tokenizer_object=backend,
        bos_token="<s>",
        eos_token="</s>",
        unk_token="<unk>",
        chat_template=TEMPLATE,
    )
    fast.add_special_tokens({"additional_special_tokens": ["[INST]", "[/INST]"]})
    return fast


class Shifted:
    """The fixture tokenizer, except that every chat prompt gains one token."""

    def __init__(self, inner):
        self.inner, self.eos_token_id = inner, inner.eos_token_id

    def encode(self, text, add_special_tokens):
        return self.inner.encode(text, add_special_tokens=add_special_tokens)

    def apply_chat_template(self, *args, **kwargs):
        return [*self.inner.apply_chat_template(*args, **kwargs), 5]


def of_kind(kind):
    return [i for i in ITEMS if i["kind"] == kind]


def build(tokenizer, item, bounds=BOUNDS):
    return nr.distillation_pair(tokenizer, **item, bounds=bounds)


def phase_a(tokenizer, item, bounds=BOUNDS):
    """The frozen preparation's own rendering of the same item."""
    normalize = nr.boolq_question if item["kind"] == "boolq" else nr.squad_question
    return prep.item(
        tokenizer,
        PLAN["rendering"],
        kind=item["kind"],
        question=normalize(item["question"]),
        passage=item["passage"],
        bounds=bounds,
    )


def canonical_sha256(value):
    text = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(text.encode()).hexdigest()


def rehash(pair):
    """Make every hash consistent again: only the content checks remain."""
    for layout in ("student", "teacher"):
        pair[f"{layout}_sha256"] = ex.plan_hash(pair[layout])
    pair["sha256"] = ex.plan_hash({k: v for k, v in pair.items() if k != "sha256"})
    return pair


def tiny_mistral(layers):
    from transformers import MistralConfig, MistralForCausalLM

    policy = os.environ.get("LTWS_CPU_MKLDNN_ENABLED")
    if policy is not None:
        torch.backends.mkldnn.enabled = policy == "1"
    torch.manual_seed(5)
    config = MistralConfig(
        vocab_size=VOCAB,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=layers,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=512,
        pad_token_id=0,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    return MistralForCausalLM(config).to(device()).eval().requires_grad_(False)


def batch(row, memory=True):
    """A row as a training step sends it to the graph: query layout, labels unshifted."""
    ids = torch.tensor([row["input_ids"]], device=device())
    out = dict(
        input_ids=ids,
        attention_mask=torch.ones_like(ids),
        labels=torch.tensor([row["labels"]], device=device()),
    )
    if memory and row["memory_ids"]:
        mem = torch.tensor([row["memory_ids"]], device=device())
        out.update(memory_ids=mem, memory_mask=torch.ones_like(mem))
    return out


# -- promotion: Phase A's rendering ----------------------------------------------


def test_parity_references_are_the_sources_that_prepared_phase_a():
    sealed = SEALED["source"]
    assert ex.digest(ROOT / nr.ORIGIN["path"]) == nr.ORIGIN["sha256"] == sealed[nr.ORIGIN["path"]]
    for name in ("scripts/bench_ltws_beta.py", prep.PLAN):
        assert ex.digest(ROOT / name) == sealed[name]
    digest = hashlib.sha256(inspect.getsource(ev.encode_chat).encode()).hexdigest()
    assert digest == ENCODE_CHAT_SHA256, "encode_chat changed: Phase B would not render as Phase A"
    formats = {k: v for k, v in PLAN["rendering"].items() if k not in ("chat", "boolq_question")}
    assert nr.RENDERING == formats
    assert nr.CANDIDATES == PLAN["candidate_tokens"]


def test_item_is_the_phase_a_function_verbatim():
    def tree(function):
        return ast.dump(ast.parse(inspect.getsource(function)))

    assert tree(nr.item) == tree(prep.item)


class OwnQuestion(ast.NodeTransformer):
    """Phase A reads ``row["question"]`` where the engine's functions take ``question``."""

    def visit_Subscript(self, node):
        if ast.unparse(node) == "row['question']":
            return ast.Name(id="question", ctx=ast.Load())
        return self.generic_visit(node)


def test_question_normalization_is_the_phase_a_code_verbatim():
    """The statements prep.build applies to each raw question are the engine functions'
    statements, ``row["question"]`` read as the argument."""
    tree = ast.parse(inspect.getsource(prep.build))
    loops = {ast.unparse(n.iter): n for n in ast.walk(tree) if isinstance(n, ast.For)}
    boolq = loops["enumerate(rows(plan['data']['boolq']))"].body[:2]
    entry = loops["squad_sample(rows(plan['data']['squad']), plan['data']['squad'])"].body[0]
    (squad,) = [k.value for k in entry.value.keywords if k.arg == "question"]
    assert [[ast.unparse(t) for t in s.targets] for s in boolq] == [["question"]] * 2

    def statements(function):
        (node,) = ast.parse(inspect.getsource(function)).body
        assert isinstance(node.body[0].value, ast.Constant), "a docstring, then the code"
        return node.body[1:]

    def own(node):
        return ast.dump(OwnQuestion().visit(copy.deepcopy(node)))

    *engine, returned = statements(nr.boolq_question)
    assert [ast.dump(s) for s in engine] == [own(s) for s in boolq]
    assert ast.unparse(returned) == "return question"
    (returned,) = statements(nr.squad_question)
    assert isinstance(returned, ast.Return) and ast.dump(returned.value) == own(squad)


@pytest.mark.parametrize("item", ITEMS, ids=[i["key"] for i in ITEMS])
def test_rendering_equals_phase_a_and_for_boolq_the_beta_bench(tokenizer, item):
    kind = item["kind"]
    normalize = nr.boolq_question if kind == "boolq" else nr.squad_question
    question = normalize(item["question"])
    assert question == QUESTIONS[kind, item["question"]]
    engine = nr.item(
        tokenizer,
        nr.RENDERING,
        kind=kind,
        question=question,
        passage=item["passage"],
        bounds=PLAN["bounds"],
    )
    assert engine == phase_a(tokenizer, item, PLAN["bounds"])
    if kind == "boolq":
        bench = prep.bench_boolq(tokenizer, question, item["passage"])
        assert bench == dict(engine["prompts"], memory=engine["memory_ids"])
    sequences = [engine["memory_ids"], *engine["prompts"].values()]
    assert all(s and 0 not in s for s in sequences), "the fixture must know every word"
    assert all(p[:2] == [1, 3] and p[-1] == 4 for p in engine["prompts"].values())


def test_engine_reproduces_the_frozen_phase_a_preparation(tokenizer, tmp_path, monkeypatch):
    """Run the frozen build() on fixture rows; the engine renders every item identically."""
    import transformers

    calls = []

    class Auto:
        @staticmethod
        def from_pretrained(*args, **kwargs):
            calls.append((args, kwargs))
            return tokenizer

    monkeypatch.setattr(transformers, "AutoTokenizer", Auto)
    for name, value in ex.OFFLINE.items():
        monkeypatch.setenv(name, value)  # build() sets them; restored afterwards
    plan = copy.deepcopy(PLAN)
    plan["expected_runtime"].update(
        python=platform.python_version(), transformers=transformers.__version__
    )
    for name, records in (("boolq", BOOLQ), ("squad", SQUAD)):
        path = tmp_path / f"{name}.jsonl"
        path.write_text("".join(json.dumps(r) + "\n" for r in records))
        plan["data"][name].update(path=str(path), sha256=ex.digest(path), rows=len(records))
    plan["data"]["squad"]["sample"] = len(SQUAD)
    plan["planned"].update(boolq_items=len(BOOLQ), squad_items=len(SQUAD))

    frozen = prep.build(plan)

    backbone = ex.read(ROOT / prep.TRAINING_PLAN)["backbone"]
    pinned = dict(revision=backbone["revision"], local_files_only=True, trust_remote_code=False)
    assert calls == [((backbone["repository"],), pinned)]
    assert frozen["audit"]["bench_rendering_parity"] == len(BOOLQ)
    by_id = {f"squad:{r['id']}": r for r in SQUAD}
    for kind, rows in (("boolq", BOOLQ), ("squad", [by_id[e["id"]] for e in frozen["squad"]])):
        for row, entry in zip(rows, frozen[kind], strict=True):
            passage = row["passage"] if kind == "boolq" else row["context"]
            normalize = nr.boolq_question if kind == "boolq" else nr.squad_question
            engine = nr.item(
                tokenizer,
                nr.RENDERING,
                kind=kind,
                question=normalize(row["question"]),
                passage=passage,
                bounds=plan["bounds"],
            )
            assert engine == dict(memory_ids=entry["memory_ids"], prompts=entry["prompts"])
            answer = row["answer"] if kind == "boolq" else row["answers"][0]
            pair = build(
                tokenizer,
                dict(
                    kind=kind,
                    key="k",
                    group="g",
                    selection="d_train",
                    question=row["question"],
                    passage=passage,
                    answer=answer,
                ),
            )
            n = len(pair["answer_ids"])
            assert pair["student"]["memory_ids"] == entry["memory_ids"]
            assert pair["student"]["input_ids"][:-n] == entry["prompts"]["latent"]
            assert pair["teacher"]["input_ids"][:-n] == entry["prompts"]["inline"]
    assert [e["id"] for e in frozen["squad"]] == ["squad:sq1", "squad:sq2", "squad:sq3"]


# -- answers -----------------------------------------------------------------------


def test_answers_are_the_pinned_candidates_or_the_bounded_gold_then_eos(tokenizer):
    assert tokenizer.encode(" yes", add_special_tokens=False) == [5849]
    assert nr.boolq_answer_ids(tokenizer, True) == [5849, 2]
    assert nr.boolq_answer_ids(tokenizer, False) == [1476, 2]
    expected = tokenizer.encode(" every hour", add_special_tokens=False) + [2]
    assert nr.squad_answer_ids(tokenizer, "  every hour ") == expected and len(expected) == 3
    assert len(nr.squad_answer_ids(tokenizer, " ".join(WORDS[:15]))) == 16
    with pytest.raises(ValueError, match="at most 15"):
        nr.squad_answer_ids(tokenizer, " ".join(WORDS[:16]))
    with pytest.raises(ValueError, match="Answer token IDs before EOS"):
        nr.squad_answer_ids(tokenizer, "word1 </s> word2")
    for answer in (1, 0, "yes", None):
        with pytest.raises(ValueError, match="bools"):
            nr.boolq_answer_ids(tokenizer, answer)
    for gold in ("", "  \n", None, ["word1"]):
        with pytest.raises(ValueError, match="Nonempty gold"):
            nr.squad_answer_ids(tokenizer, gold)

    class Other:
        eos_token_id = 2

        def __init__(self):
            self.calls = []

        def encode(self, text, add_special_tokens):
            self.calls.append((text, add_special_tokens))
            return [10 + len(text)]

    class OtherEos(Other):
        eos_token_id = 3

    recorder = Other()  # the word-level fixture cannot see a leading space; this can
    assert nr.squad_answer_ids(recorder, "  every hour ") == [10 + len(" every hour"), 2]
    assert recorder.calls == [(" every hour", False)]
    with pytest.raises(ValueError, match="Candidate token"):
        nr.boolq_answer_ids(Other(), True)
    with pytest.raises(ValueError, match="Pinned EOS"):
        nr.squad_answer_ids(OtherEos(), "word1")


# -- distillation layouts ----------------------------------------------------------


@pytest.mark.parametrize("item", ITEMS, ids=[i["key"] for i in ITEMS])
def test_student_and_teacher_share_the_answer_and_supervise_only_it(tokenizer, item):
    pair = build(tokenizer, item)
    entry = phase_a(tokenizer, item)
    answer, n = pair["answer_ids"], len(pair["answer_ids"])
    student, teacher = pair["student"], pair["teacher"]
    assert answer[-1] == nr.EOS and (n == 2 if item["kind"] == "boolq" else 2 <= n <= 16)
    assert student["memory_ids"] == entry["memory_ids"] and teacher["memory_ids"] == []
    assert student["input_ids"] == entry["prompts"]["latent"] + answer
    assert teacher["input_ids"] == entry["prompts"]["inline"] + answer
    assert student["input_ids"][-n:] == teacher["input_ids"][-n:] == answer
    for layout, row in (("student", student), ("teacher", teacher)):
        prompt = len(row["input_ids"]) - n
        positions = pair["position_map"][layout]
        assert row["labels"] == [-100] * prompt + answer
        assert row["supervised_tokens"] == n
        assert row["key"] == f"{item['key']}:{layout}"
        assert (row["split"], row["selection"]) == ("train", item["selection"])
        assert positions == list(range(prompt - 1, prompt - 1 + n))
        assert positions == nr.causal_logit_positions(row["labels"])
        assert [row["input_ids"][p + 1] for p in positions] == answer
        same = ev.tensor_batch(row["input_ids"][:prompt], row["memory_ids"], "cpu", answer)
        assert same["input_ids"][0].tolist() == row["input_ids"]
        assert same["labels"][0].tolist() == row["labels"]
        assert ("memory_ids" in same) == (layout == "student")
    # The design's map: student answer position k -> teacher len(teacher_prefix) - 1 + k.
    gap = len(teacher["input_ids"]) - len(student["input_ids"])
    assert pair["position_map"]["teacher"] == [p + gap for p in pair["position_map"]["student"]]


def test_every_selection_binds_through_the_v23_target_binding_and_the_d_registry(tokenizer):
    """D-dev and canary rows bind exactly as D-train rows do: every row's dataset split is
    "train", the only split either binding admits, and the selection travels in the row
    hash. The D bank needs the D-dev targets for the per-cut gap and the D-dev KL."""
    from latent_workspace import distillation_targets as dt

    pairs = [build(tokenizer, i) for i in ITEMS]
    assert sorted({p["selection"] for p in pairs}) == sorted(nr.SELECTIONS)
    for pair in pairs:
        for layout in ("student", "teacher"):
            assert pair[layout]["split"] == nr.SOURCE_SPLIT == "train"
            assert pair[layout]["selection"] == pair["selection"]
    vocabulary = 32768
    targets = [
        dict(
            index=str(i),
            key=p["teacher"]["key"],
            row_sha256=p["teacher_sha256"],
            shape=[len(p["answer_ids"]), vocabulary],
            supervised_tokens=len(p["answer_ids"]),
        )
        for i, p in enumerate(pairs)
    ]
    tensor_bytes = sum(t["supervised_tokens"] for t in targets) * vocabulary * 4
    receipt = dict(
        bytes=tensor_bytes + 64,
        input_sha256="1" * 64,
        native_sha256="2" * 64,
        sha256="3" * 64,
        source_commit="4" * 40,
        rows=targets,
        target_dtype="float32",
        teacher_policy="fixture",
        temperature=1,
        tensor_bytes=tensor_bytes,
        vocabulary=vocabulary,
    )
    binding = bind_preservation_targets(
        receipt, [p["teacher"] for p in pairs], expected_receipt_plan_sha256=ex.plan_hash(receipt)
    )
    for pair, bound in zip(pairs, binding.rows, strict=True):
        assert bound.row_sha256 == pair["teacher_sha256"]
        assert list(bound.causal_logit_positions) == pair["position_map"]["teacher"]
        assert bound.query_tokens == len(pair["teacher"]["input_ids"])
        assert binding.require_row(pair["teacher"]) == bound
    registry = dt.student_registry(
        [
            dict(
                student=p["student"],
                teacher=p["teacher"],
                student_positions=p["position_map"]["student"],
                teacher_positions=p["position_map"]["teacher"],
            )
            for p in pairs
        ],
        vocabulary=vocabulary,
    )
    assert registry["rows"] == [
        dict(
            key=p["student"]["key"],
            teacher_key=p["teacher"]["key"],
            student_row_sha256=p["student_sha256"],
            teacher_context_sha256=p["teacher_sha256"],
            student_positions=p["position_map"]["student"],
            teacher_positions=p["position_map"]["teacher"],
            shape=[len(p["answer_ids"]), vocabulary],
        )
        for p in pairs
    ]


def test_pairs_are_deterministic_canonical_json_and_bind_their_metadata(tokenizer):
    pairs = [build(tokenizer, i) for i in ITEMS]
    assert pairs == [build(tokenizer, i) for i in ITEMS]
    assert len({p["sha256"] for p in pairs}) == len(pairs)
    for item, pair in zip(ITEMS, pairs, strict=True):
        source = {k: item[k] for k in ("kind", "question", "passage", "answer")}
        assert pair["source"] == source and pair["source_sha256"] == canonical_sha256(source)
        for layout in ("student", "teacher"):
            assert pair[f"{layout}_sha256"] == canonical_sha256(pair[layout])
        assert pair["sha256"] == canonical_sha256({k: v for k, v in pair.items() if k != "sha256"})
        loaded = json.loads(json.dumps(pair))
        assert loaded == pair
        for check in (None, tokenizer):
            assert nr.validate_pair(loaded, BOUNDS, tokenizer=check) == pair
    with pytest.raises(TypeError):
        nr.validate_pair(pairs[0], BOUNDS)  # each caller states which check it gets
    with pytest.raises(ValueError, match="rendered by this tokenizer"):
        nr.validate_pair(pairs[0], BOUNDS, tokenizer=Shifted(tokenizer))
    # The selection is hashed with the rows; the dataset split stays "train".
    assert ITEMS[0]["selection"] == "d_train"
    moved = build(tokenizer, dict(ITEMS[0], selection="d_dev"))
    for layout in ("student", "teacher"):
        assert moved[layout]["input_ids"] == pairs[0][layout]["input_ids"]
        assert moved[layout]["split"] == pairs[0][layout]["split"] == "train"
        assert moved[f"{layout}_sha256"] != pairs[0][f"{layout}_sha256"]
    assert moved["sha256"] != pairs[0]["sha256"]


def other_teacher_answer(pair, other):
    row, n = pair["teacher"], len(pair["answer_ids"])
    token = 1476 if row["input_ids"][-n] != 1476 else 5849
    row["input_ids"][-n] = row["labels"][-n] = token


def supervised_prompt_token(pair, other):
    row = pair["student"]
    row["labels"][1] = row["input_ids"][1]


def swapped_layouts(pair, other):
    """The inline prompt in the student row, the latent prompt in the teacher's."""
    student, teacher, maps = pair["student"], pair["teacher"], pair["position_map"]
    for field in ("input_ids", "labels"):
        student[field], teacher[field] = teacher[field], student[field]
    maps["student"], maps["teacher"] = maps["teacher"], maps["student"]


def relabelled(pair, other):
    """Another first answer token, in both rows and in answer_ids alike."""
    n, old = len(pair["answer_ids"]), pair["answer_ids"][0]
    new = nr.CANDIDATES["no" if old == nr.CANDIDATES["yes"] else "yes"]
    pair["answer_ids"][0] = new
    for layout in ("student", "teacher"):
        row = pair[layout]
        row["input_ids"][-n] = row["labels"][-n] = new


def reselected(pair, other):
    """D-train rows marked D-dev with fresh row hashes, the pair's own hash left stale: the
    selection is an input, so only the pair hash shows the change."""
    for layout in ("student", "teacher"):
        pair[layout]["selection"] = "d_dev"
        pair[f"{layout}_sha256"] = ex.plan_hash(pair[layout])
    pair["selection"] = "d_dev"


def resourced(**change):
    """Change the stored source and recompute its hash: only the source checks remain."""

    def mutate(pair, other):
        pair["source"].update(change)
        pair["source_sha256"] = ex.plan_hash(pair["source"])

    return mutate


def untyped_answer(pair, other):
    """A BoolQ label as the int 1 (canonical JSON tells it from true), a blank SQuAD gold."""
    resourced(answer=1 if pair["kind"] == "boolq" else "  ")(pair, other)


def floats(row, field):
    value = row[field]
    row[field] = [float(v) for v in value] if type(value) is list else float(value)


EVERY = ("boolq", "squad")
# name: (alteration, rehashed afterwards, kinds whose structure check alone refuses it)
TAMPERING = dict(
    unhashed_label=(lambda p, o: p["student"]["labels"].__setitem__(-1, 7), False, EVERY),
    reselected=(reselected, False, EVERY),
    # Canonical JSON hashes a tuple as the list it holds: only the type check sees it.
    tuple_ids=(
        lambda p, o: p["student"].update(input_ids=tuple(p["student"]["input_ids"])),
        False,
        EVERY,
    ),
    source_hash=(lambda p, o: p.update(source_sha256="0" * 64), True, EVERY),
    source_kind=(lambda p, o: resourced(kind="mmlu")(p, o), True, EVERY),
    source_answer=(untyped_answer, True, EVERY),
    shifted_map=(
        lambda p, o: p["position_map"].update(
            student=[i + 1 for i in p["position_map"]["student"]]
        ),
        True,
        EVERY,
    ),
    other_teacher_answer=(other_teacher_answer, True, EVERY),
    teacher_memory=(lambda p, o: p["teacher"].update(memory_ids=[5]), True, EVERY),
    no_student_memory=(lambda p, o: p["student"].update(memory_ids=[]), True, EVERY),
    prompt_label=(supervised_prompt_token, True, EVERY),
    no_eos=(lambda p, o: p.update(answer_ids=p["answer_ids"][:-1]), True, EVERY),
    row_split=(lambda p, o: p["student"].update(split="dev"), True, EVERY),
    row_selection=(lambda p, o: p["teacher"].update(selection="d_dev"), True, EVERY),
    other_rendering=(lambda p, o: p.update(rendering_sha256="0" * 64), True, EVERY),
    float_labels=(lambda p, o: floats(p["student"], "labels"), True, EVERY),
    float_map=(lambda p, o: floats(p["position_map"], "student"), True, EVERY),
    float_count=(lambda p, o: floats(p["teacher"], "supervised_tokens"), True, EVERY),
    swapped_layouts=(swapped_layouts, True, EVERY),
    relabelled=(relabelled, True, ("boolq",)),
    foreign_memory=(
        lambda p, o: p["student"].update(memory_ids=o["student"]["memory_ids"]),
        True,
        (),
    ),
    foreign_passage=(lambda p, o: resourced(passage=o["source"]["passage"])(p, o), True, ()),
)


@pytest.mark.parametrize("name", sorted(TAMPERING))
@pytest.mark.parametrize("kind", EVERY)
def test_altered_pairs_are_refused_even_when_rehashed(tokenizer, name, kind):
    """The pinned tokenizer refuses every alteration. Structure alone refuses all but those
    of token content: a foreign memory or passage, or another SQuAD gold token."""
    pair, other = (build(tokenizer, i) for i in of_kind(kind)[:2])
    mutate, rehashed, structural = TAMPERING[name]
    bad = copy.deepcopy(pair)
    mutate(bad, other)
    if rehashed:
        rehash(bad)
    with pytest.raises(ValueError):
        nr.validate_pair(bad, BOUNDS, tokenizer=tokenizer)
    if kind in structural:
        with pytest.raises(ValueError):
            nr.validate_pair(bad, BOUNDS, tokenizer=None)
    assert nr.validate_pair(pair, BOUNDS, tokenizer=tokenizer) == pair


def test_rows_are_refused_beyond_the_memory_envelope_or_the_query_bound(tokenizer):
    base = of_kind("squad")[0]
    fits = build(tokenizer, dict(base, passage=" ".join(WORDS[:126])))
    assert len(fits["student"]["memory_ids"]) == nr.MEMORY_ENVELOPE == 128
    with pytest.raises(ValueError, match="Memory bound"):
        build(tokenizer, dict(base, passage=" ".join(WORDS[:127])))
    for bounds in (
        dict(BOUNDS, max_memory_tokens=129),
        dict(BOUNDS, max_memory_tokens=128.0),
        dict(BOUNDS, max_query_tokens=0),
        dict(max_memory_tokens=128),
    ):
        with pytest.raises(ValueError, match="Bounds"):
            build(tokenizer, base, bounds)
        with pytest.raises(ValueError, match="Bounds"):
            nr.validate_pair(fits, bounds, tokenizer=None)
    with pytest.raises(ValueError, match="Student memory bound"):
        nr.validate_pair(fits, dict(BOUNDS, max_memory_tokens=127), tokenizer=None)

    # Only the answer makes this student row too long: Phase A's prompt checks pass.
    short = dict(base, passage="word0", answer=" ".join(WORDS[:15]))
    pair = build(tokenizer, short)
    student = len(pair["student"]["input_ids"])
    assert max(map(len, phase_a(tokenizer, short)["prompts"].values())) < student
    with pytest.raises(ValueError, match="Student prompt and answer within the query bound"):
        build(tokenizer, short, dict(BOUNDS, max_query_tokens=student - 1))
    assert build(tokenizer, short, dict(BOUNDS, max_query_tokens=student)) == pair

    # The teacher row carries the passage inline, so it is the longer of the two.
    long = dict(base, passage=" ".join(WORDS[:12]))
    pair = build(tokenizer, long)
    student, teacher = (len(pair[k]["input_ids"]) for k in ("student", "teacher"))
    assert student < teacher
    with pytest.raises(ValueError, match="Teacher prompt and answer within the query bound"):
        build(tokenizer, long, dict(BOUNDS, max_query_tokens=teacher - 1))
    assert build(tokenizer, long, dict(BOUNDS, max_query_tokens=teacher)) == pair
    with pytest.raises(ValueError, match="teacher query bound"):
        nr.validate_pair(pair, dict(BOUNDS, max_query_tokens=teacher - 1), tokenizer=None)

    with pytest.raises(ValueError, match="at most 15"):
        build(tokenizer, dict(base, answer=" ".join(WORDS[:16])))
    for change, message in (
        (dict(kind="mmlu"), "BoolQ or SQuAD"),
        (dict(selection="train"), "A Phase B selection"),
        (dict(selection="dev"), "A Phase B selection"),
        (dict(key=""), "Nonempty key"),
        (dict(group=""), "Nonempty key"),
        (dict(question="   "), "Nonempty question"),
        (dict(passage="\n"), "Nonempty question"),
        (dict(answer="  "), "Nonempty gold"),
    ):
        with pytest.raises(ValueError, match=message):
            build(tokenizer, dict(base, **change))
    with pytest.raises(ValueError, match="bools"):
        build(tokenizer, dict(of_kind("boolq")[0], answer=1))


# -- the maps on tiny hosts ----------------------------------------------------------


def test_position_maps_select_the_logits_that_predict_the_answer_at_every_cut(tokenizer):
    """At every Phase A cut, the graph's own shifted labels at the mapped logits are the
    answer ids, and its loss is exactly the cross-entropy read at those logits."""
    model = tiny_mistral(layers=max(CUTS) + 1)
    pairs = [build(tokenizer, i) for i in ITEMS]
    with torch.no_grad():
        for cut in CUTS:
            graph = NativeMemoryCausalLM(model, cut=cut)
            for pair in pairs:
                answer = torch.tensor(pair["answer_ids"], device=device())
                for layout in ("student", "teacher"):
                    row, positions = pair[layout], pair["position_map"][layout]
                    inputs = batch(row)
                    out = graph(**inputs)
                    assert out.logits.shape == (1, len(row["input_ids"]), VOCAB)
                    assert out.supervised_tokens == len(positions) == len(answer)
                    assert torch.equal(inputs["labels"][0, 1:][positions], answer)
                    picked = out.logits[0, positions].float().log_softmax(-1)
                    nll = -picked.gather(1, answer[:, None]).sum()
                    torch.testing.assert_close(nll, out.loss_sum, rtol=1e-5, atol=1e-5)
                positions = pair["position_map"]["student"]
                read = graph(**batch(pair["student"])).logits[0, positions]
                bare = graph(**batch(pair["student"], memory=False)).logits[0, positions]
                assert not torch.equal(read, bare), f"memory unread at cut {cut}"


def test_mapped_positions_read_the_same_context_at_cut_zero(tokenizer):
    """At cut 0 memory is text before the query: the student's mapped logits equal those
    of memory + latent prompt + answer read as one row at its own answer positions."""
    graph = NativeMemoryCausalLM(tiny_mistral(layers=3), cut=0)
    for pair in [build(tokenizer, i) for i in ITEMS]:
        student, n = pair["student"], len(pair["answer_ids"])
        memory = student["memory_ids"]
        joined = dict(
            student,
            memory_ids=[],
            input_ids=memory + student["input_ids"],
            labels=[-100] * len(memory) + student["labels"],
        )
        positions = nr.answer_positions(len(joined["input_ids"]) - n, n)
        assert positions == nr.causal_logit_positions(joined["labels"])
        with torch.no_grad():
            latent = graph(**batch(student)).logits[0, pair["position_map"]["student"]]
            text = graph(**batch(joined)).logits[0, positions]
        torch.testing.assert_close(latent, text, rtol=1e-5, atol=1e-6)
