"""V26 Phase B row preparation: guard, partition, selection, pairs, panel and the bundle.

Tokenizer only. The tokenizer is a real fast tokenizer (word level, Mistral v0.3's
special ids 0-4 and the pinned candidate ids " no" = 1476, " yes" = 5849); the data
are tiny JSONL fixtures written to ``tmp_path`` with their pins computed here. The
fixture recipe is ``APPROVED`` with small counts and fixture paths; only
``validate_recipe`` demands the frozen values. CPU, offline, deterministic.
"""

import ast
import copy
import gzip
import hashlib
import json
import math
import random
import shutil
import sys
from pathlib import Path

import pytest

from latent_workspace import contamination as cg
from latent_workspace import execution as ex
from latent_workspace import natural_rows as nr

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import prepare_v26_phase_b_rows as prep  # noqa: E402

VOCAB = nr.CANDIDATES["yes"] + 1
TEMPLATE = (
    "{{ bos_token }}{% for m in messages %}{% if m['role'] == 'user' %}"
    "{{ '[INST] ' + m['content'] + '[/INST]' }}{% endif %}{% endfor %}"
)
COUNTS = {
    "d_train": {"boolq": 4, "squad": 4},
    "d_dev": {"boolq": 2, "squad": 2},
    "canary": {"boolq": 2, "squad": 2},
}

# -- fixture texts ---------------------------------------------------------------------

MMLU_GRAM = [f"mg{i}" for i in range(13)]  # one MMLU question's 13 words
LINK = [f"lk{i}" for i in range(13)]  # links the planted MMLU paragraph to a second one
CROSS = [f"cx{i}" for i in range(13)]  # a BoolQ passage and a SQuAD context share these
VALID_PASSAGE = "Valid passage vp0 vp1 vp2 about the old mill."
HARBOR_VALID = "Harbor gate hv1 opened early"
HARBOR_TRAIN = "harbor GATE hv1, opened early!"  # normalized-equal to HARBOR_VALID


def boolq_train():
    rows = []
    for i in range(24):
        words = [f"b{i}w{j}" for j in range(2 + i % 6)]
        passage = "Story " + " ".join(words) + "."
        rows.append(dict(question=f"is {words[0]} real", passage=passage, answer=i % 2 == 0))
        if i % 4 == 1:  # a second question on the same passage
            rows.append(dict(question=f"was {words[-1]} seen", passage=passage, answer=i % 3 == 0))
    planted = [
        ("is the copy clean", VALID_PASSAGE, True),  # exact BoolQ validation passage
        ("does it cite a quiz", "Intro " + " ".join(MMLU_GRAM + LINK) + " ends", False),
        ("is it the second paragraph", " ".join(LINK) + " more pb0 pb1", True),
        ("is it crossed", "Cross " + " ".join(CROSS) + " done", False),
    ]
    rows += [dict(question=q, passage=p, answer=a) for q, p, a in planted]
    return [dict(r, index=i) for i, r in enumerate(rows)]


def squad_train():
    rows, n = [], 0

    def add(title, context, question, gold):
        nonlocal n
        rows.append(
            dict(id=f"sq{n:03d}", title=title, context=context, question=question, answers=[gold])
        )
        n += 1

    for k in range(22):
        words = [f"s{k}w{j}" for j in range(2 + k % 5)]
        context = "Note " + " ".join(words) + "."
        gold = " ".join(words[1 : 2 + k % 3])
        add(f"T{k}", context, f"what is {words[0]}", gold)
        if k % 5 == 2:  # a second question on the same context
            add(f"T{k}", context, f"where is {words[-1]}", words[-1])
        if k % 7 == 3:  # a second context in the same article
            add(f"T{k}", f"Also s{k}x0 s{k}x1.", f"which s{k}x0", f"s{k}x1")
    add("Cross", "Bridge " + " ".join(CROSS) + " end", "what bridges", "cx0 cx1")
    add("Cross", "Later cl0 cl1 here.", "what is later", "cl1")  # same article: excluded too
    add("Harbor", HARBOR_TRAIN, "when did it open", "early")
    return rows


def boolq_validation():
    rows = [
        dict(question=f"is v{i}w0 ok", passage=f"Check v{i}w0 v{i}w1 v{i}w2.", answer=i % 2 == 0)
        for i in range(3)
    ]
    return rows + [dict(question="is the mill old", passage=VALID_PASSAGE, answer=True)]


def squad_validation():
    return [
        dict(id="v1", title="Harbor", context=HARBOR_VALID, question="q one", answers=["early"]),
        dict(
            id="v2", title="Other", context="Other text ot0 ot1.", question="q two", answers=["a"]
        ),
    ]


def mmlu570():
    return [
        dict(
            id=f"mmlu:{i}",
            question=("Quiz " + " ".join(MMLU_GRAM)) if i == 0 else f"Question mq{i} here",
            choices=[f"c{i}{x}" for x in "abcd"],
        )
        for i in range(3)
    ]


def mmlu_pro():
    rows = [
        dict(question=f"Pro question pq{i}", options=[f"o{i}{x}" for x in "abcde"]) for i in (0, 1)
    ]
    return dict(rows=rows, examples=[])


def world_texts():
    out = [*nr.RENDERING.values(), *MMLU_GRAM, *LINK, *CROSS]
    for r in boolq_train() + boolq_validation():
        out += [r["question"], r["passage"]]
    for r in squad_train() + squad_validation():
        out += [r["question"], r["context"], *r["answers"]]
    return out


@pytest.fixture(scope="module")
def tokenizer():
    """Word-level text; every word of the fixtures and templates is in the vocabulary."""
    from tokenizers import Tokenizer as Backend
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    from transformers import PreTrainedTokenizerFast

    words = {w for text in world_texts() for w, _ in Whitespace().pre_tokenize_str(text)}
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


class Spy:
    """A tokenizer that counts every tokenization."""

    def __init__(self, inner):
        self.inner, self.eos_token_id, self.calls = inner, inner.eos_token_id, 0
        self.chat_template = inner.chat_template

    def encode(self, *args, **kwargs):
        self.calls += 1
        return self.inner.encode(*args, **kwargs)

    def apply_chat_template(self, *args, **kwargs):
        self.calls += 1
        return self.inner.apply_chat_template(*args, **kwargs)


# -- fixture files and recipe -----------------------------------------------------------


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    return path


def pin(path, rows):
    return dict(path=str(path), sha256=ex.digest(path), bytes=path.stat().st_size, rows=rows)


def make_world(folder, *, boolq=None, squad=None, boolq_val=None, squad_val=None, mmlu=None):
    """Write the fixture files under ``folder``; return a recipe pinned to them."""
    folder.mkdir(parents=True, exist_ok=True)
    boolq = boolq_train() if boolq is None else boolq
    squad = squad_train() if squad is None else squad
    boolq_val = boolq_validation() if boolq_val is None else boolq_val
    squad_val = squad_validation() if squad_val is None else squad_val
    mmlu = mmlu570() if mmlu is None else mmlu
    files = {}
    for name, rows in (
        ("boolq_train", boolq),
        ("squad_train", squad),
        ("boolq_validation", boolq_val),
        ("squad_validation", squad_val),
    ):
        files[name] = pin(write_jsonl(folder / f"{name}.jsonl", rows), len(rows))
    (folder / "mmlu.json").write_text(json.dumps(mmlu))
    (folder / "PANEL.json.gz").write_bytes(gzip.compress(json.dumps(mmlu_pro()).encode(), mtime=0))
    phase_a = dict(
        data=dict(
            boolq={k: files["boolq_validation"][k] for k in ("path", "sha256", "rows")},
            squad={k: files["squad_validation"][k] for k in ("path", "sha256", "rows")},
        )
    )
    (folder / "phase_a.json").write_text(json.dumps(phase_a))
    recipe = copy.deepcopy(prep.APPROVED)
    recipe["counts"] = copy.deepcopy(COUNTS)
    recipe["panel"]["squad"] = 2
    for dataset in ("boolq", "squad"):
        recipe["train"][dataset].update(files[f"{dataset}_train"])
    recipe["validation_plan"] = str(folder / "phase_a.json")
    recipe["validation_plan_sha256"] = ex.plan_hash(phase_a)
    recipe["mmlu570"] = dict(
        path=str(folder / "mmlu.json"), sha256=ex.digest(folder / "mmlu.json"), items=len(mmlu)
    )
    recipe["mmlu_pro280"] = dict(
        path=str(folder / "PANEL.json.gz"), sha256=ex.digest(folder / "PANEL.json.gz"), items=2
    )
    return recipe


@pytest.fixture(scope="module")
def world(tmp_path_factory, tokenizer):
    folder = tmp_path_factory.mktemp("world")
    recipe = make_world(folder / "data")
    sources = prep.load_sources(recipe)
    data = prep.build(recipe, sources, tokenizer)
    bundle = folder / "bundle"
    manifest = prep.write_bundle(bundle, data, recipe)
    return dict(
        folder=folder, recipe=recipe, sources=sources, data=data, bundle=bundle, manifest=manifest
    )


def rewrite(world, tmp_path, *, data=None, manifest=None):
    """A copy of the bundle with replaced INPUTS and/or MANIFEST, files entry re-pinned."""
    out = tmp_path / "copy"
    out.mkdir(parents=True)
    if data is None:
        shutil.copyfile(world["bundle"] / prep.INPUTS, out / prep.INPUTS)
    else:
        ex.write_gz(out / prep.INPUTS, data)
    manifest = copy.deepcopy(world["manifest"] if manifest is None else manifest)
    manifest["files"] = ex.manifest(out)
    ex.write_new(out / prep.MANIFEST, manifest)
    return out


def rehash(pair):
    for layout in ("student", "teacher"):
        pair[f"{layout}_sha256"] = ex.plan_hash(pair[layout])
    pair["sha256"] = ex.plan_hash({k: v for k, v in pair.items() if k != "sha256"})
    return pair


def by_passage(sources):
    return {
        "boolq": {r["passage"]: r for r in sources["texts"]["boolq_train"]},
        "squad": {r["context"]: r for r in sources["texts"]["squad_train"]},
    }


# -- 1. frozen recipe ----------------------------------------------------------------


def test_the_committed_plan_carries_the_approved_recipe():
    prep.validate_recipe(copy.deepcopy(prep.APPROVED))
    plan = ex.read(ROOT / prep.PLAN)
    assert prep.validate_recipe(plan["rows"]) == prep.APPROVED


def _mutations():
    def at(*path, value):
        def mutate(recipe):
            node = recipe
            for key in path[:-1]:
                node = node[key]
            node[path[-1]] = value(node[path[-1]]) if callable(value) else value

        return mutate

    return {
        "count": at("counts", "d_train", "boolq", value=767),
        "dev_count": at("counts", "d_dev", "squad", value=129),
        "bound": at("bounds", "max_query_tokens", value=257),
        "memory_bound": at("bounds", "max_memory_tokens", value=127),
        "panel_bound": at("panel_bounds", "max_memory_tokens", value=1024),
        "prefix": at("rank_prefixes", "select", value="v26-phaseb-select2:"),
        "partition_prefix": at("partition_prefix", value="v26-phaseb-part2:"),
        "reference_order": at("references", "boolq", value=lambda v: v[::-1]),
        "reference_dropped": at("references", "squad", value=lambda v: v[:-1]),
        "path": at("train", "boolq", "path", value="/tmp/boolq_train.jsonl"),
        "sha": at("train", "squad", "sha256", value="0" * 64),
        "rows": at("train", "squad", "rows", value=87598),
        "squad_golds": at("squad_golds", value=2),
        "bool_for_int": at("squad_golds", value=True),
        "float_for_int": at("vocabulary", value=32768.0),
        "panel": at("panel", "squad", value=999),
        "canary_rule": at("canary_rule", value=lambda v: v[::-1]),
        "bank_order": at("bank_order", value=lambda v: v[1:] + v[:1]),
        "mmlu_sha": at("mmlu570", "sha256", value="f" * 64),
        "validation_plan": at("validation_plan_sha256", value="e" * 64),
        "runtime": at("expected_runtime", "python", value="3.12.13"),
        "extra_key": at("extra", value=1),
    }


@pytest.mark.parametrize("name", sorted(_mutations()))
def test_any_change_to_the_recipe_is_refused(name):
    recipe = copy.deepcopy(prep.APPROVED)
    _mutations()[name](recipe)
    with pytest.raises(ValueError, match="approved recipe"):
        prep.validate_recipe(recipe)


def _repo_references(root):
    exporter = prep.APPROVED["train"]["export"]["path"]
    for path in [*prep.SOURCES, exporter]:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, root / path)


def test_the_recipe_pins_the_repo_references(tmp_path):
    """validate_recipe reads the Phase A plan, both MMLU files and the exporter under root."""
    _repo_references(tmp_path)
    prep.validate_recipe(copy.deepcopy(prep.APPROVED), root=tmp_path)
    with (tmp_path / prep.APPROVED["mmlu570"]["path"]).open("a") as stream:
        stream.write(" ")
    with pytest.raises(ValueError, match="mmlu570"):
        prep.validate_recipe(copy.deepcopy(prep.APPROVED), root=tmp_path)


def test_the_recipe_pins_the_committed_train_exporter(tmp_path):
    """The exporter pin is the repo's exporter; a changed exporter is refused."""
    export = prep.APPROVED["train"]["export"]
    assert ex.digest(ROOT / export["path"]) == export["sha256"]
    _repo_references(tmp_path)
    prep.validate_recipe(copy.deepcopy(prep.APPROVED), root=tmp_path)
    with (tmp_path / export["path"]).open("a") as stream:
        stream.write("\n")
    with pytest.raises(ValueError, match="Pinned train exporter"):
        prep.validate_recipe(copy.deepcopy(prep.APPROVED), root=tmp_path)


# -- 2. end to end -------------------------------------------------------------------


def test_build_is_deterministic_and_reads_back(world, tokenizer, tmp_path):
    recipe = world["recipe"]
    again = prep.build(recipe, prep.load_sources(recipe), tokenizer)
    out = tmp_path / "again"
    manifest = prep.write_bundle(out, again, recipe)
    assert (out / prep.INPUTS).read_bytes() == (world["bundle"] / prep.INPUTS).read_bytes()
    assert manifest == world["manifest"]
    assert ex.read(out / prep.MANIFEST) == manifest
    data = prep.read_bundle(world["bundle"], recipe)
    assert data == json.loads(ex.canonical(world["data"]))
    assert set(data) == prep._INPUT_KEYS and data["schema"] == prep.INPUTS_SCHEMA
    assert set(data["sources"]) == set(prep.SOURCE_NAMES)
    assert set(manifest["source"]) == set(prep.SOURCES)
    assert prep.PLAN not in prep.SOURCES


def test_row_order_changes_nothing_but_boolq_ids(world, tokenizer, tmp_path):
    shuffled = random.Random(7)
    boolq = boolq_train()
    shuffled.shuffle(boolq)
    boolq = [dict(r, index=i) for i, r in enumerate(boolq)]  # index is the line number
    squad = squad_train()
    shuffled.shuffle(squad)
    recipe = make_world(tmp_path / "data", boolq=boolq, squad=squad)
    data = prep.build(recipe, prep.load_sources(recipe), tokenizer)
    base = world["data"]
    assert data["partition"] == base["partition"]
    assert data["guard"] == base["guard"]
    assert data["keys"]["d_train"]["squad"] == base["keys"]["d_train"]["squad"]
    assert data["keys"]["canary"]["squad"] == base["keys"]["canary"]["squad"]
    assert data["panel"]["squad"] == base["panel"]["squad"]
    squad_pairs = [p for p in data["pairs"] if p["kind"] == "squad"]
    assert squad_pairs == [p for p in base["pairs"] if p["kind"] == "squad"]
    texts = lambda d: sorted(  # noqa: E731
        (i["prompts"]["inline"], i["label"]) for i in d["panel"]["boolq"]
    )
    assert texts(data) == texts(base)


# -- 3. pairs ------------------------------------------------------------------------


def test_every_pair_checks_out(world, tokenizer):
    data, recipe = world["data"], world["recipe"]
    pairs = data["pairs"]
    assert len(pairs) == sum(COUNTS[s][d] for s in COUNTS for d in ("boolq", "squad"))
    for p in pairs:
        assert nr.validate_pair(p, recipe["bounds"], tokenizer=tokenizer) is p
        prefix = "boolq-train:" if p["kind"] == "boolq" else "squad-train:"
        assert p["key"].startswith(prefix)
        assert data["partition"][p["kind"]][p["group_id"]] == "train"
    keys = [p["key"] for p in pairs]
    assert len(set(keys)) == len(keys)
    assert len({p["source"]["passage"] for p in pairs}) == len(pairs)  # one per passage
    blocks = [p["selection"] + ":" + p["kind"] for p in pairs]
    assert blocks == [
        b for b in recipe["bank_order"] for _ in range(COUNTS[b.split(":")[0]][b.split(":")[1]])
    ]
    for s in COUNTS:
        for d in ("boolq", "squad"):
            assert data["keys"][s][d] == [
                p["key"] for p in pairs if (p["selection"], p["kind"]) == (s, d)
            ]
    held = {g for d in ("boolq", "squad") for g, b in data["partition"][d].items() if b != "train"}
    assert not held & {p["group_id"] for p in pairs}
    texts = world["sources"]["texts"]
    source = {f"boolq-train:{r['index']}": r for r in texts["boolq_train"]}
    source |= {
        f"squad-train:{r['id']}": dict(r, passage=r["context"]) for r in texts["squad_train"]
    }
    for p in pairs:
        row = source[p["key"]]
        assert (p["source"]["question"], p["source"]["passage"]) == (
            row["question"],
            row["passage"],
        )
        if p["kind"] == "boolq":
            assert p["source"]["answer"] is row["answer"]
        else:
            assert [p["source"]["answer"]] == row["answers"]


def test_eligibility_filters_by_the_bounds(world, tokenizer):
    recipe = copy.deepcopy(world["recipe"])
    rows = world["sources"]["texts"]["squad_train"]
    rows = rows + [
        dict(
            id="long",
            title="L",
            context="Long ln0 ln1.",
            question="what is long",
            answers=[" ".join(f"s{k}w0" for k in range(16))],
        ),
    ]
    groups = [f"g{i}" for i in range(len(rows))]
    everything = dict(group_of_row=groups, partition={g: "train" for g in groups})
    found = prep.eligible(tokenizer, "squad", rows, everything, recipe)
    assert "squad-train:long" not in {c["id"] for c in found}  # a 16-token gold is a filter
    assert len(found) == len(rows) - 1
    memories = sorted({c["memory_tokens"] for c in found})
    recipe["bounds"]["max_memory_tokens"] = memories[len(memories) // 2]
    fewer = prep.eligible(tokenizer, "squad", rows, everything, recipe)
    assert fewer and all(c["memory_tokens"] <= recipe["bounds"]["max_memory_tokens"] for c in fewer)
    assert len(fewer) < len(found)
    queries = sorted(c["teacher_tokens"] for c in found)
    recipe["bounds"] = dict(max_memory_tokens=128, max_query_tokens=queries[len(queries) // 2])
    short = prep.eligible(tokenizer, "squad", rows, everything, recipe)
    assert short and all(
        max(c["teacher_tokens"], c["student_tokens"]) <= recipe["bounds"]["max_query_tokens"]
        for c in short
    )
    assert len(short) < len(found)
    for c in found:
        pair = nr.distillation_pair(
            tokenizer,
            kind="squad",
            key=c["id"],
            group=c["group"],
            selection="d_train",
            question=c["question"],
            passage=c["passage"],
            answer=c["answer"],
            bounds=world["recipe"]["bounds"],
        )
        assert len(pair["teacher"]["input_ids"]) == c["teacher_tokens"]
        assert len(pair["student"]["input_ids"]) == c["student_tokens"]
        assert len(pair["answer_ids"]) == c["answer_tokens"]
    # Only train-bucket rows are candidates.
    nothing = dict(group_of_row=groups, partition={g: "panel" for g in groups})
    assert prep.eligible(tokenizer, "squad", rows, nothing, recipe) == []


# -- 4. contamination ----------------------------------------------------------------


def test_contaminated_groups_are_excluded_whole(world):
    data, sources = world["data"], world["sources"]
    lookup = by_passage(sources)
    boolq = {r["reference"]: r for r in data["guard"]["boolq"]["excluded"]}
    squad = {r["reference"]: r for r in data["guard"]["squad"]["excluded"]}
    assert set(boolq) == {"boolq_validation", "squad_train_contexts", "mmlu570"}
    assert boolq["boolq_validation"]["kind"] == "exact"
    assert boolq["mmlu570"]["kind"] == "ngram13"
    assert boolq["squad_train_contexts"]["kind"] == "ngram13"
    assert set(squad) == {"squad_validation_contexts", "boolq_train_passages"}
    assert squad["squad_validation_contexts"]["kind"] == "normalized"
    assert squad["boolq_train_passages"]["kind"] == "ngram13"
    # The MMLU paragraph's linked second paragraph shares its group and is excluded too.
    guards = prep.guard(sources, world["recipe"])
    rows = sources["texts"]["boolq_train"]
    group = dict(zip([r["passage"] for r in rows], guards["boolq"]["group_of_row"]))
    first = next(p for p in group if p.startswith("Intro "))
    second = next(p for p in group if p.startswith("lk0 "))
    assert group[first] == group[second] == boolq["mmlu570"]["group"]
    assert data["audit"]["excluded"]["boolq"]["rows"] == 4
    # The whole Cross article, including its uncontaminated second context.
    squad_rows = sources["texts"]["squad_train"]
    cross = {
        g for r, g in zip(squad_rows, guards["squad"]["group_of_row"]) if r["title"] == "Cross"
    }
    assert cross == {squad["boolq_train_passages"]["group"]}
    assert data["audit"]["excluded"]["squad"]["rows"] == 3
    excluded = {r["group"] for d in ("boolq", "squad") for r in data["guard"][d]["excluded"]}
    for p in data["pairs"]:
        assert p["group_id"] not in excluded
    for d in ("boolq", "squad"):
        assert not excluded & {i["group"] for i in data["panel"][d]}
        assert not excluded & set(data["partition"][d])
        assert data["audit"]["guard_sha256"][d] == data["guard"][d]["sha256"]
        refs = prep.references(d, sources, world["recipe"])
        groups = {}
        for r, g in zip(prep._train(d, sources), guards[d]["group_of_row"]):
            groups.setdefault(g, []).extend(
                (r["passage"], r["question"]) if d == "boolq" else (r["context"], r["question"])
            )
        assert cg.exclusions(d, groups, refs) == data["guard"][d]
        assert list(refs) == world["recipe"]["references"][d]
    assert lookup["boolq"][VALID_PASSAGE]["question"] == "is the copy clean"


def test_reference_texts_follow_the_recipe(world):
    sources, recipe = world["sources"], world["recipe"]
    refs = prep.references("boolq", sources, recipe)
    val = sources["texts"]["boolq_validation"]
    assert refs["boolq_validation"] == [r["passage"] for r in val] + [r["question"] for r in val]
    items = sources["texts"]["mmlu570"]
    assert refs["mmlu570"] == [i["question"] for i in items] + [
        i["question"] + "\n" + "\n".join(i["choices"]) for i in items
    ]
    pro = sources["texts"]["mmlu_pro280"]
    assert refs["mmlu_pro280"][len(pro) :] == [
        r["question"] + "\n" + "\n".join(r["options"]) for r in pro
    ]
    assert refs["squad_train_contexts"] == [r["context"] for r in sources["texts"]["squad_train"]]
    other = prep.references("squad", sources, recipe)
    assert other["boolq_train_passages"] == [r["passage"] for r in sources["texts"]["boolq_train"]]
    assert other["squad_validation_contexts"] == [
        r["context"] for r in sources["texts"]["squad_validation"]
    ]


def test_an_empty_reference_is_refused(tmp_path):
    recipe = make_world(tmp_path / "data", mmlu=[])
    sources = prep.load_sources(dict(recipe, mmlu570=dict(recipe["mmlu570"], items=0)))
    with pytest.raises(ValueError, match="mmlu570.*no text with words"):
        prep.guard(sources, recipe)
    punctuation = [dict(id="m", question="?!", choices=["?", "!", ".", ","])]
    recipe = make_world(tmp_path / "other", mmlu=punctuation)
    with pytest.raises(ValueError, match="no text with words"):
        prep.guard(prep.load_sources(recipe), recipe)


# -- 5. partition --------------------------------------------------------------------


def test_partition_takes_a_tenth_each_and_the_reserve_is_never_read(world):
    data, sources = world["data"], world["sources"]
    for d in ("boolq", "squad"):
        part = data["partition"][d]
        n, k = len(part), math.ceil(len(part) / 10)
        counts = {b: sum(v == b for v in part.values()) for b in cg.BUCKETS}
        assert counts == dict(v1_reserve=k, panel=k, train=n - 2 * k)
        assert part == cg.partition(d, sorted(part))
        audit = data["audit"]["partition"][d]
        assert {b: audit[b]["groups"] for b in cg.BUCKETS} == counts
        assert sum(audit[b]["rows"] for b in cg.BUCKETS) + data["audit"]["excluded"][d][
            "rows"
        ] == len(prep._train(d, sources))
    reserve = {
        g for d in ("boolq", "squad") for g, b in data["partition"][d].items() if b == "v1_reserve"
    }
    assert reserve
    guards = prep.guard(sources, world["recipe"])
    reserved_texts = {
        r["passage"] if d == "boolq" else r["context"]
        for d in ("boolq", "squad")
        for r, g in zip(prep._train(d, sources), guards[d]["group_of_row"])
        if g in reserve
    }
    stored = ex.canonical({k: data[k] for k in ("pairs", "panel")})
    assert not reserve & {p["group_id"] for p in data["pairs"]}
    assert all(json.dumps(t)[1:-1] not in stored for t in reserved_texts)


# -- 6. canaries ---------------------------------------------------------------------


def candidate(i, *, passage=None, memory=10, student=20, teacher=40, answer=2):
    return dict(
        id=f"c{i}",
        kind="squad",
        group=f"g{i}",
        passage=passage or f"p{i}",
        question="q",
        answer="a",
        memory_tokens=memory,
        student_tokens=student,
        teacher_tokens=teacher,
        answer_tokens=answer,
    )


def test_canary_rules_and_tie_breaks(world):
    recipe = world["recipe"]
    rank = lambda c: prep.rank("v26-phaseb-select:", "squad", c["id"])  # noqa: E731
    pool = [candidate(i) for i in range(10)]
    pool[3].update(memory_tokens=90, student_tokens=50)
    pool[6].update(memory_tokens=90, student_tokens=60)  # longest memory; student breaks the tie
    pool[1].update(answer_tokens=9, teacher_tokens=70)
    pool[8].update(answer_tokens=9, teacher_tokens=80)  # longest answer; teacher breaks the tie
    chosen = prep.select(pool, "squad", recipe)
    assert [c["id"] for c in chosen["canary"]] == ["c6", "c8"]
    rest = sorted((c for c in pool if c["id"] not in ("c6", "c8")), key=rank)
    assert chosen["d_train"] == rest[:4] and chosen["d_dev"] == rest[4:6]
    assert chosen["eligible"] == dict(questions=10, passages=10)
    # Full ties: the earliest select rank wins, for either rule.
    flat = [candidate(i) for i in range(10)]
    ordered = sorted(flat, key=rank)
    chosen = prep.select(flat, "squad", recipe)
    assert chosen["canary"] == ordered[:2]
    # BoolQ: every answer is 2 tokens, so the teacher row decides the second canary.
    boolq = [dict(candidate(i), kind="boolq") for i in range(10)]
    boolq[2]["memory_tokens"] = 99
    boolq[4]["teacher_tokens"] = 77
    picked = prep.select(boolq, "boolq", recipe)["canary"]
    assert [c["id"] for c in picked] == ["c2", "c4"]


def test_one_question_per_passage_by_question_rank(world):
    recipe = world["recipe"]
    pool = [candidate(i, passage=f"p{i // 2}") for i in range(20)]  # two questions each
    chosen = prep.select(pool, "squad", recipe)
    kept = chosen["d_train"] + chosen["d_dev"] + chosen["canary"]
    assert len({c["passage"] for c in kept}) == len(kept)
    for c in kept:
        twins = [x for x in pool if x["passage"] == c["passage"]]
        assert c == min(twins, key=lambda x: prep.rank("v26-phaseb-question:", "squad", x["id"]))
    assert chosen["eligible"] == dict(questions=20, passages=10)
    canaries = {c["id"] for c in chosen["canary"]}
    assert not canaries & {c["id"] for c in chosen["d_train"] + chosen["d_dev"]}


def test_a_pool_smaller_than_the_counts_is_refused(world):
    pool = [candidate(i) for i in range(7)]
    with pytest.raises(ValueError, match="7 eligible passages; 8 needed"):
        prep.select(pool, "squad", world["recipe"])


def test_the_built_canaries(world):
    data = world["data"]
    for d in ("boolq", "squad"):
        canaries = data["audit"]["canary"][d]
        assert [c["rule"] for c in canaries] == ["longest_memory", "longest_answer"]
        trained = set(data["keys"]["d_train"][d]) | set(data["keys"]["d_dev"][d])
        assert not trained & {c["key"] for c in canaries}
        pool = [p for p in data["pairs"] if p["kind"] == d]
        assert canaries[0]["memory_tokens"] == max(len(p["student"]["memory_ids"]) for p in pool)


# -- 7. panel ------------------------------------------------------------------------


def test_panel_items(world, tokenizer):
    data, sources, recipe = world["data"], world["sources"], world["recipe"]
    guards = prep.guard(sources, recipe)
    rows = sources["texts"]["boolq_train"]
    expected = [
        f"boolq-train:{r['index']}"
        for r, g in zip(rows, guards["boolq"]["group_of_row"])
        if data["partition"]["boolq"].get(g) == "panel"
    ]
    assert [i["id"] for i in data["panel"]["boolq"]] == expected and len(expected) >= 2
    squad_rows = sources["texts"]["squad_train"]
    bucket = [
        f"squad-train:{r['id']}"
        for r, g in zip(squad_rows, guards["squad"]["group_of_row"])
        if data["partition"]["squad"].get(g) == "panel"
    ]
    assert len(bucket) > recipe["panel"]["squad"]
    lowest = sorted(bucket, key=lambda k: prep.rank("v26-phaseb-panel:", "squad", k))[:2]
    assert [i["id"] for i in data["panel"]["squad"]] == sorted(lowest)
    source = {f"boolq-train:{r['index']}": r for r in rows}
    source |= {f"squad-train:{r['id']}": r for r in squad_rows}
    for d in ("boolq", "squad"):
        items = data["panel"][d]
        for item in items:
            row = source[item["id"]]
            assert items[item["wrong"]]["group"] != item["group"]
            passage = row["passage"] if d == "boolq" else row["context"]
            question = (nr.boolq_question if d == "boolq" else nr.squad_question)(row["question"])
            rendered = nr.item(
                tokenizer,
                nr.RENDERING,
                kind=d,
                question=question,
                passage=passage,
                bounds=recipe["panel_bounds"],
            )
            assert (item["memory_ids"], item["prompts"]) == (
                rendered["memory_ids"],
                rendered["prompts"],
            )
            answer = row["answer"] if d == "boolq" else row["answers"][0]
            assert item["source_sha256"] == ex.plan_hash(
                dict(question=row["question"], passage=passage, answer=answer)
            )
            if d == "boolq":
                assert item["label"] == int(row["answer"])
            else:
                assert item["golds"] == row["answers"]
    audit = data["audit"]["panel"]
    assert audit["boolq"]["yes"] == sum(i["label"] for i in data["panel"]["boolq"])
    assert audit["squad"]["items"] == 2


def test_an_over_bound_panel_item_is_refused(world, tokenizer):
    recipe = copy.deepcopy(world["recipe"])
    guards = prep.guard(world["sources"], recipe)
    recipe["panel_bounds"]["max_memory_tokens"] = 4
    with pytest.raises(ValueError, match="Memory bound"):
        prep.panel(tokenizer, world["sources"], guards, recipe)
    recipe = copy.deepcopy(world["recipe"])
    recipe["panel"]["squad"] = 10_000
    with pytest.raises(ValueError, match="panel questions"):
        prep.panel(tokenizer, world["sources"], guards, recipe)


# -- 8. refusals ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "field,value",
    [("sha256", "0" * 64), ("rows", 1), ("bytes", 7)],
)
def test_a_source_pin_mismatch_is_refused_before_any_tokenization(
    world, tokenizer, tmp_path, field, value
):
    for dataset in ("boolq", "squad"):
        recipe = copy.deepcopy(world["recipe"])
        recipe["train"][dataset][field] = value
        spy = Spy(tokenizer)
        with pytest.raises(ValueError, match="Pinned"):
            prep.run(recipe, spy, tmp_path / f"out-{dataset}")
        assert spy.calls == 0 and not (tmp_path / f"out-{dataset}").exists()


def test_a_changed_validation_file_or_plan_is_refused(world, tmp_path):
    recipe = make_world(tmp_path / "data")
    with (tmp_path / "data" / "squad_validation.jsonl").open("a") as stream:
        stream.write(
            json.dumps(dict(id="v9", title="t", context="c", question="q", answers=["a"])) + "\n"
        )
    with pytest.raises(ValueError, match="Pinned bytes: squad_validation"):
        prep.load_sources(recipe)
    recipe = make_world(tmp_path / "again")
    recipe["validation_plan_sha256"] = "0" * 64
    with pytest.raises(ValueError, match="Phase A plan identity"):
        prep.load_sources(recipe)


@pytest.mark.parametrize(
    "mutate,match",
    [
        (lambda b, s: s[0].update(answers=["one", "two"]), "exactly 1 gold"),
        (lambda b, s: s[0].update(answers=["  "]), "nonempty gold"),
        (lambda b, s: s[1].update(id=s[0]["id"]), "unique ids"),
        (lambda b, s: s[0].update(extra=1), "record schema"),
        (lambda b, s: b[3].update(index=4), "index is the line number"),
        (lambda b, s: b[0].update(answer="true"), "bool answers"),
        (lambda b, s: b[0].update(passage=" "), "nonempty passages"),
        (lambda b, s: b[0].update(question=""), "nonempty text"),
    ],
)
def test_bad_records_are_refused(tmp_path, mutate, match):
    boolq, squad = boolq_train(), squad_train()
    mutate(boolq, squad)
    recipe = make_world(tmp_path / "data", boolq=boolq, squad=squad)
    with pytest.raises(ValueError, match=match):
        prep.load_sources(recipe)


def test_an_mmlu_file_of_the_wrong_shape_is_refused(tmp_path):
    items = mmlu570()
    items[1]["choices"] = items[1]["choices"][:3]
    recipe = make_world(tmp_path / "data", mmlu=items)
    with pytest.raises(ValueError, match="4 choices"):
        prep.load_sources(recipe)
    recipe = make_world(tmp_path / "again")
    recipe["mmlu570"]["items"] = 570
    with pytest.raises(ValueError, match="Pinned items: mmlu570"):
        prep.load_sources(recipe)


def test_too_few_train_passages_are_refused(world, tokenizer):
    recipe = copy.deepcopy(world["recipe"])
    recipe["counts"]["d_train"]["boolq"] = 400
    with pytest.raises(ValueError, match="boolq: .* eligible passages; 404 needed"):
        prep.build(recipe, world["sources"], tokenizer)


def test_an_existing_output_is_refused(world, tokenizer, tmp_path):
    out = tmp_path / "exists"
    out.mkdir()
    spy = Spy(tokenizer)
    with pytest.raises(ValueError, match="must be new"):
        prep.run(world["recipe"], spy, out)
    with pytest.raises(ValueError, match="must be new"):
        prep.write_bundle(out, world["data"], world["recipe"])
    with pytest.raises(ValueError, match="must be new"):
        prep.main(["--output", str(out)])
    with pytest.raises(ValueError, match="Absolute"):
        prep.main(["--output", "relative/out"])
    assert spy.calls == 0 and list(out.iterdir()) == []


def test_tampering_with_the_bundle_is_refused(world, tmp_path):
    recipe = world["recipe"]
    # One byte of INPUTS.
    out = rewrite(world, tmp_path)
    raw = bytearray((out / prep.INPUTS).read_bytes())
    raw[len(raw) // 2] ^= 1
    (out / prep.INPUTS).write_bytes(bytes(raw))
    with pytest.raises(ValueError, match="files and bytes"):
        prep.read_bundle(out, recipe)
    # An extra file.
    (tmp_path / "b").mkdir()
    out = rewrite(world, tmp_path / "b")
    (out / "NOTE.txt").write_text("x")
    with pytest.raises(ValueError, match="files and bytes"):
        prep.read_bundle(out, recipe)


def test_tampering_with_the_manifest_or_recipe_is_refused(world, tmp_path):
    recipe = world["recipe"]
    manifest = copy.deepcopy(world["manifest"])
    manifest["audit"]["eligible"]["boolq"]["questions"] += 1
    with pytest.raises(ValueError, match="audit equals the manifest"):
        prep.read_bundle(rewrite(world, tmp_path, manifest=manifest), recipe)
    other = copy.deepcopy(recipe)
    other["counts"]["d_dev"]["squad"] = 1
    with pytest.raises(ValueError, match="schema and recipe"):
        prep.read_bundle(world["bundle"], other)
    manifest = copy.deepcopy(world["manifest"])
    manifest["source"].pop(prep.SOURCES[-1])
    with pytest.raises(ValueError, match="source list"):
        prep.read_bundle(rewrite(world, tmp_path / "b", manifest=manifest), recipe)


def test_a_changed_source_file_is_refused(world, tokenizer, tmp_path):
    root = tmp_path / "root"
    for path in prep.SOURCES:
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, root / path)
    recipe = world["recipe"]
    out = tmp_path / "bundle"
    prep.write_bundle(out, world["data"], recipe, root=root)
    assert prep.read_bundle(out, recipe, root=root)["audit"] == world["data"]["audit"]
    with (root / "src/latent_workspace/contamination.py").open("a") as stream:
        stream.write("# changed\n")
    with pytest.raises(ValueError, match="Source unchanged: src/latent_workspace/contamination.py"):
        prep.read_bundle(out, recipe, root=root)


def test_a_rehashed_pair_is_refused(world, tmp_path):
    data = copy.deepcopy(world["data"])
    pair = data["pairs"][0]
    pair["source"]["question"] = pair["source"]["question"] + " again"
    pair["source_sha256"] = ex.plan_hash(pair["source"])
    rehash(pair)
    nr.validate_pair(pair, world["recipe"]["bounds"], tokenizer=None)  # structure still holds
    with pytest.raises(ValueError, match="Recomputed audit"):
        prep.read_bundle(rewrite(world, tmp_path, data=data), world["recipe"])
    data = copy.deepcopy(world["data"])
    data["pairs"][0]["selection"] = "d_dev"
    data["pairs"][0]["student"]["selection"] = data["pairs"][0]["teacher"]["selection"] = "d_dev"
    rehash(data["pairs"][0])
    with pytest.raises(ValueError, match="d_train:boolq block"):
        prep.read_bundle(rewrite(world, tmp_path / "b", data=data), world["recipe"])
    data = copy.deepcopy(world["data"])
    data["pairs"][0], data["pairs"][1] = data["pairs"][1], data["pairs"][0]
    with pytest.raises(ValueError, match="Key lists"):
        prep.read_bundle(rewrite(world, tmp_path / "c", data=data), world["recipe"])


def test_a_tampered_partition_or_panel_is_refused(world, tmp_path):
    data = copy.deepcopy(world["data"])
    group = next(g for g, b in data["partition"]["squad"].items() if b == "v1_reserve")
    data["partition"]["squad"][group] = "panel"
    with pytest.raises(ValueError, match="partition of the kept groups"):
        prep.read_bundle(rewrite(world, tmp_path, data=data), world["recipe"])
    data = copy.deepcopy(world["data"])
    data["panel"]["boolq"][0]["wrong"] = 0
    with pytest.raises(ValueError, match="wrong partners"):
        prep.read_bundle(rewrite(world, tmp_path / "b", data=data), world["recipe"])


def test_a_symlinked_or_relative_bundle_is_refused(world, tmp_path):
    link = tmp_path / "link"
    link.symlink_to(world["bundle"], target_is_directory=True)
    with pytest.raises(ValueError, match="not a symlink"):
        prep.read_bundle(link, world["recipe"])
    with pytest.raises(ValueError, match="absolute"):
        prep.read_bundle(Path("bundle"), world["recipe"])


# -- 9. registry ---------------------------------------------------------------------


def test_the_registry_and_its_bytes(world, tmp_path):
    data, audit = world["data"], world["data"]["audit"]
    assert audit["distillation_rows"] == len(data["pairs"])
    positions = sum(p["student"]["supervised_tokens"] for p in data["pairs"])
    assert audit["distillation_positions"] == audit["positions"]["bank"] == positions
    assert audit["distillation_tensor_bytes"] == positions * 4 * 32768
    assert audit["registry_sha256"] == ex.plan_hash(data["registry"])
    assert audit["pairs_sha256"] == ex.plan_hash([p["sha256"] for p in data["pairs"]])
    assert [e["key"] for e in data["registry"]["rows"]] == [
        p["student"]["key"] for p in data["pairs"]
    ]
    assert sum(audit["positions"][s][d] for s in COUNTS for d in ("boolq", "squad")) == positions
    assert audit["positions"]["d_train"]["boolq"] == 2 * COUNTS["d_train"]["boolq"]
    tampered = copy.deepcopy(data)
    assert prep.read_bundle(rewrite(world, tmp_path / "a", data=tampered), world["recipe"])
    tampered["registry"]["temperature"] = 2.0
    with pytest.raises(ValueError, match="Recomputed student registry"):
        prep.read_bundle(rewrite(world, tmp_path / "b", data=tampered), world["recipe"])


def test_the_audit_keys(world):
    assert set(world["data"]["audit"]) == {
        "rows",
        "groups",
        "excluded",
        "guard_sha256",
        "references",
        "partition",
        "partition_sha256",
        "eligible",
        "selected",
        "positions",
        "distillation_rows",
        "distillation_positions",
        "distillation_tensor_bytes",
        "registry_sha256",
        "pairs_sha256",
        "max_tokens",
        "canary",
        "panel",
    }
    assert world["manifest"]["audit"] == world["data"]["audit"]
    assert set(world["manifest"]) == {"schema", "recipe_sha256", "files", "source", "audit"}
    manifest = ex.canonical(world["manifest"])
    for r in world["sources"]["texts"]["boolq_train"] + world["sources"]["texts"]["squad_train"]:
        assert r["question"] not in manifest  # no text: counts and hashes only


# -- 10. tokenizer only ----------------------------------------------------------------


def test_the_script_is_tokenizer_only():
    tree = ast.parse((ROOT / "scripts/prepare_v26_phase_b_rows.py").read_text())
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported |= {f"{node.module}.{a.name}" for a in node.names}
    assert not any(
        name.split(".")[0] in ("torch", "safetensors") or "AutoModel" in name for name in imported
    )
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            assert not any("Module" in ast.unparse(b) for b in node.bases)
    assert hashlib.sha256  # the hash ranks are stdlib sha256
