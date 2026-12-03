"""V26 natural-text memory: SQuAD scoring, readability, partners, the frozen branch
rule, and the depth-sweep runner's cells on tiny hosts at every planned cut."""

import copy
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
import torch

from latent_workspace import natural_memory as nm
from latent_workspace.native_memory import NativeMemoryCausalLM
from latent_workspace.optimizer_state import tree_hash

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v26_depth_sweep as runner  # noqa: E402

PLAN = json.loads((ROOT / runner.PLAN).read_text())
RULE = PLAN["branch_rule"]


def device():
    return os.environ.get("LTWS_TEST_DEVICE", "cpu")


@pytest.fixture(autouse=True)
def threads():
    before = torch.get_num_threads()
    torch.set_num_threads(2)
    yield
    torch.set_num_threads(before)


def deep_mistral(layers=18):
    """A tiny Mistral deep enough for every planned cut (0..16)."""
    from transformers import MistralConfig, MistralForCausalLM

    policy = os.environ.get("LTWS_CPU_MKLDNN_ENABLED")
    if policy is not None:
        torch.backends.mkldnn.enabled = policy == "1"
    torch.manual_seed(5)
    config = MistralConfig(
        vocab_size=43,
        hidden_size=16,
        intermediate_size=32,
        num_hidden_layers=layers,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
        pad_token_id=0,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    return MistralForCausalLM(config).to(device()).eval().requires_grad_(False)


# -- SQuAD v1.1 scoring ---------------------------------------------------------


@pytest.mark.parametrize(
    "prediction,golds,exact,f1,contains",
    [
        ("the Denver Broncos", ["Denver Broncos"], 1.0, 1.0, 1.0),
        ("Denver Broncos!", ["The Denver Broncos."], 1.0, 1.0, 1.0),
        ("Broncos win", ["Denver Broncos"], 0.0, 0.5, 0.0),
        ("", ["Denver Broncos"], 0.0, 0.0, 0.0),
        ("Santa Clara", ["Levi's Stadium", "Santa Clara, California"], 0.0, 0.8, 0.0),
        ("an apple", ["apple", "a pear"], 1.0, 1.0, 1.0),
        ("It was the Denver Broncos, in 2016.", ["Denver Broncos"], 0.0, 0.5, 1.0),
        ("Broncosx", ["Broncos"], 0.0, 0.0, 0.0),
    ],
)
def test_squad_metrics_match_official_semantics(prediction, golds, exact, f1, contains):
    assert nm.squad_exact(prediction, golds) == exact
    assert nm.squad_f1(prediction, golds) == pytest.approx(f1)
    assert nm.squad_contains(prediction, golds) == contains


@pytest.mark.parametrize(
    "golds",
    [[], {"text": ["Denver Broncos"], "answer_start": [0]}, "Denver Broncos", [""], [3]],
)
def test_squad_metrics_reject_anything_but_a_list_of_answers(golds):
    for metric in (nm.squad_f1, nm.squad_exact, nm.squad_contains):
        with pytest.raises(ValueError):
            metric("Denver Broncos", golds)


@pytest.mark.parametrize(
    "decoded,answer",
    [("  Denver Broncos.\nBecause", "Denver Broncos."), ("\n\n Paris \n", "Paris"), ("", "")],
)
def test_answer_text_is_first_nonempty_line_only(decoded, answer):
    assert nm.answer_text(decoded) == answer


# -- readability, intervals, partners ------------------------------------------


def test_readability_share_and_undefined_without_benefit():
    assert nm.readability(0.831, 0.668, 0.850) == pytest.approx(0.163 / 0.182)
    assert nm.readability(0.60, 0.70, 0.80) == pytest.approx(-1.0)
    assert nm.readability(0.9, 0.8, 0.8) is None
    assert nm.readability(0.9, 0.8, 0.7) is None


def test_conservative_is_the_smaller_readability_or_undefined():
    assert nm.conservative(0.7, 0.4) == 0.4
    assert nm.conservative(0.7, None) is None


def test_paired_interval_mean_and_bounds():
    out = nm.paired_interval([0.1, 0.3, 0.2, 0.4])
    assert out["n"] == 4 and out["mean"] == pytest.approx(0.25)
    assert out["low"] < 0.25 < out["high"]
    assert nm.paired_interval([0.0, 0.0])["low"] == 0.0
    with pytest.raises(ValueError):
        nm.paired_interval([0.1])


def test_wrong_partners_never_share_a_group_and_are_deterministic():
    groups = ["a", "a", "b", "c", "c", "c", "d"]
    partners = nm.wrong_partners(groups)
    assert partners == nm.wrong_partners(groups)
    assert len(partners) == len(groups)
    assert all(groups[i] != groups[j] for i, j in enumerate(partners))
    with pytest.raises(ValueError):
        nm.wrong_partners(["a", "a", "a"])


# -- the frozen branch rule -----------------------------------------------------

GAIN = dict(n=1000, mean=0.05, low=0.02, high=0.08)
NO_GAIN = dict(n=1000, mean=0.05, low=-0.01, high=0.11)
SMALL_GAIN = dict(n=1000, mean=0.015, low=0.005, high=0.025)


def scores(**cuts):
    base = {str(c): dict(boolq=0.0, squad=0.0) for c in (0, 2, 4, 6, 8, 12, 16)}
    for name, (b, s) in cuts.items():
        base[name[1:]] = dict(boolq=b, squad=s)
    return base


@pytest.mark.parametrize(
    "per_cut,detail,branch,eligible",
    [
        (scores(c6=(0.9, 0.6), c8=(0.6, 0.3), c12=(0.4, 0.3)), NO_GAIN, 8, [6, 8]),
        (scores(c6=(0.9, 0.6), c8=(0.6, 0.2), c12=(0.5, 0.25)), NO_GAIN, 12, [6, 12]),
        (scores(c16=(0.5, 0.25)), NO_GAIN, 16, [16]),
        (scores(c6=(0.49, 0.9), c8=(0.9, 0.24)), GAIN, 2, []),
        (scores(c6=(0.49, 0.9), c8=(0.9, 0.24)), NO_GAIN, None, []),
        (scores(c6=(0.49, 0.9)), SMALL_GAIN, None, []),
    ],
)
def test_branch_rule_deepest_eligible_then_conditional_fallback(per_cut, detail, branch, eligible):
    out = nm.choose_branch(per_cut, RULE, detail)
    assert out["branch_a"] == 4
    assert out["branch_b"] == branch
    assert out["eligible"] == eligible
    assert out["fallback_detail"] == detail


def test_branch_rule_survives_json_and_skips_undefined():
    per_cut = scores(c6=(0.9, 0.9))
    per_cut["8"] = dict(boolq=None, squad=0.9)
    assert nm.choose_branch(json.loads(json.dumps(per_cut)), RULE, NO_GAIN)["branch_b"] == 6
    ints = {int(k): v for k, v in per_cut.items()}
    assert nm.choose_branch(ints, RULE, NO_GAIN)["branch_b"] == 6
    for bad in (dict(RULE, deeper=[4, 6]), dict(RULE, fallback=4)):
        with pytest.raises(ValueError):
            nm.choose_branch(per_cut, bad, NO_GAIN)


# -- the frozen plan ------------------------------------------------------------


def test_committed_plan_validates_and_any_rule_change_fails():
    runner.validate(PLAN)
    for path, value in (
        (("branch_rule", "boolq_min"), 0.4),
        (("branch_rule", "deeper"), [6, 8]),
        (("branch_rule", "fallback_min_gain"), 0.0),
        (("branch_rule", "anchors"), ["closed"]),
        (("cuts",), [0, 4, 8]),
        (("planned", "new_sequences"), 0),
        (("squad_generation", "temperature"), 0.7),
    ):
        changed = copy.deepcopy(PLAN)
        node = changed
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value
        with pytest.raises(Exception):
            runner.validate(changed)


def test_conditions_cover_every_cell_once_per_dataset():
    items = [
        dict(prompts=dict(closed=[1], inline=[2], latent=[3]), memory_ids=[4, 5], wrong=1),
        dict(prompts=dict(closed=[1], inline=[2], latent=[3]), memory_ids=[6], wrong=0),
    ]
    boolq = runner.conditions(items[0], items, "boolq")
    right = runner.conditions(items[0], items, "squad_right")
    wrong = runner.conditions(items[0], items, "squad_wrong")
    n = len(runner.CUTS)
    assert len(boolq) == 3 + 2 * n == len(right) + len(wrong)
    assert [c[:2] for c in boolq] == [c[:2] for c in right + wrong]
    assert ("latent_empty", None, [3], []) in right
    assert all(m == [6] for route, _, _, m in wrong if route == "wrong")
    assert all(m == [4, 5] for route, _, _, m in right if route == "right")


def test_guard_runs_every_eighth_generation_step():
    seen = []
    check = runner.every(seen.append, 8)
    for step in range(20):
        check(f"generation:{step}")
    assert seen == ["generation:0", "generation:8", "generation:16"]


def test_input_tokenizer_must_equal_the_runtime_tokenizer():
    data = dict(tokenizer=dict(repository="m", revision="r", eos=2, chat_template="t"))
    tokenizer = SimpleNamespace(eos_token_id=2, chat_template="t")
    runner.same_tokenizer(data, tokenizer, dict(repository="m", revision="r"))
    for backbone, tok in (
        (dict(repository="m", revision="other"), tokenizer),
        (dict(repository="m", revision="r"), SimpleNamespace(eos_token_id=2, chat_template="x")),
    ):
        with pytest.raises(Exception):
            runner.same_tokenizer(data, tok, backbone)


# -- runner cells on a tiny host at every planned cut ---------------------------


def test_every_planned_cut_shares_one_frozen_host_and_reads_memory():
    model = deep_mistral()
    base = NativeMemoryCausalLM(model, cut=4)
    by_cut = runner.graphs(base)
    assert sorted(by_cut) == runner.CUTS and by_cut[4] is base
    before = tree_hash(model.state_dict())
    row, candidates = dict(label=1), dict(no=5, yes=6)
    with torch.no_grad():
        plain = runner.boolq_cell(base, row, [1, 7, 8], [], candidates, device())
        for cut, graph in by_cut.items():
            right = runner.boolq_cell(graph, row, [1, 7, 8], [9, 10, 11], candidates, device())
            again = runner.boolq_cell(graph, row, [1, 7, 8], [9, 10, 11], candidates, device())
            assert right == again
            assert right["logits_sha256"] != plain["logits_sha256"], f"memory unread at {cut}"
            assert right["correct"] == (right["predicted"] == 1)
    assert tree_hash(model.state_dict()) == before
    assert all(p.grad is None for p in model.parameters())


def test_cut_zero_memory_matches_the_text_before_the_query():
    from latent_workspace import native_evaluation as ev

    model = deep_mistral(layers=3)
    graph = NativeMemoryCausalLM(model, cut=0)
    with torch.no_grad():
        latent = graph(**ev.tensor_batch([1, 7, 8], [9, 10], device())).logits[0, -1]
        inline = graph(**ev.tensor_batch([9, 10, 1, 7, 8], [], device())).logits[0, -1]
    torch.testing.assert_close(latent, inline, rtol=1e-5, atol=1e-6)


class Tokenizer:
    eos_token_id = 42

    def decode(self, ids, skip_special_tokens=True):
        return " ".join(f"t{i}" for i in ids if not (skip_special_tokens and i == 42))


def test_squad_cell_is_greedy_deterministic_guarded_and_scored():
    model = deep_mistral(layers=6)
    graph = NativeMemoryCausalLM(model, cut=4)
    spec = dict(PLAN["squad_generation"], max_new_tokens=4)
    row = dict(golds=["t1 t2"])
    phases = []
    with torch.no_grad():
        a = runner.squad_cell(graph, row, [1, 7, 8], [9, 10], Tokenizer(), spec, device())
        b = runner.squad_cell(
            graph, row, [1, 7, 8], [9, 10], Tokenizer(), spec, device(), guard=phases.append
        )
    assert a == b
    assert len(phases) == a["generated_tokens"]
    assert 0 < a["generated_tokens"] <= 4 and a["temperature"] == 0
    assert a["answer"] == nm.answer_text(a["text"])
    assert a["answer_words"] == len(a["answer"].split())
    assert a["f1"] == nm.squad_f1(a["answer"], row["golds"])
    assert a["contains"] == nm.squad_contains(a["answer"], row["golds"])


def write_roles(folder, boolq, squad_right, squad_wrong):
    for role, records in (
        ("boolq", boolq),
        ("squad_right", squad_right),
        ("squad_wrong", squad_wrong),
    ):
        (folder / role).mkdir()
        (folder / role / "cells.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records))
        sequences = 0 if role == "boolq" else len(records)
        outcome = dict(new_sequences=sequences, generated_tokens=3 * sequences)
        (folder / role / "FINISHED.json").write_text(json.dumps(dict(outcome=outcome)))


def sweep(boolq_hit, squad_f1, items=2):
    """Synthetic sealed cells: BoolQ correctness and SQuAD F1 by (route, cut)."""
    cells = [("closed", None), ("inline", None), ("latent_empty", None)]
    cells += [(r, c) for r in ("right", "wrong") for c in runner.CUTS]
    boolq, right, wrong = [], [], []
    for i in range(items):
        for route, cut in cells:
            boolq.append(
                dict(
                    id=f"b{i}",
                    route=route,
                    cut=cut,
                    own_memory_tokens=50,
                    correct=boolq_hit(route, cut, i),
                )
            )
            value = squad_f1(route, cut, i)
            record = dict(
                id=f"s{i}",
                route=route,
                cut=cut,
                own_memory_tokens=200,
                exact=value,
                f1=value,
                contains=value,
            )
            (wrong if route == "wrong" else right).append(record)
    return boolq, right, wrong


def plan_for(items):
    plan = copy.deepcopy(PLAN)
    n = 3 + 2 * len(runner.CUTS)
    plan["planned"].update(
        boolq_cells=items * n, squad_generations=items * n, new_sequences=items * n
    )
    return plan


def test_summary_applies_the_frozen_rule_with_both_anchors(tmp_path):
    acc = {0: 1.0, 2: 1.0, 4: 1.0, 6: 1.0, 8: 1.0, 12: 0.5, 16: 0.5}
    f1 = {0: 1.0, 2: 1.0, 4: 1.0, 6: 0.5, 8: 0.5, 12: 0.0, 16: 0.0}

    def hit(route, cut, i):
        return route == "inline" or (route == "right" and (acc[cut] == 1.0 or i == 0))

    def value(route, cut, i):
        return 1.0 if route == "inline" else f1[cut] if route == "right" else 0.0

    write_roles(tmp_path, *sweep(hit, value))
    out = runner.summary(tmp_path, plan_for(2))
    rule = out["all"]["rule_readability"]
    assert rule["8"] == dict(boolq=1.0, squad=0.5) and rule["12"]["squad"] == 0.0
    assert out["branch"]["branch_b"] == 8 and out["branch"]["eligible"] == [6, 8]
    assert out["memory_at_most_128"]["squad"] == {}
    assert out["new_sequences"] == 2 * (3 + 2 * len(runner.CUTS))
    assert json.loads(json.dumps(out))["branch"]["branch_b"] == 8


def test_summary_instruction_effect_cannot_make_a_deep_cut_eligible(tmp_path):
    """latent_empty already scores what the deep cut scores: no memory is read there."""

    def hit(route, cut, i):
        if route in ("inline",):
            return True
        if route == "latent_empty":
            return i == 0
        return route == "right" and (cut <= 4 or i == 0)

    def value(route, cut, i):
        if route == "inline":
            return 1.0
        if route == "latent_empty":
            return 0.5
        return 1.0 if route == "right" and cut <= 4 else 0.5 if route == "right" else 0.0

    write_roles(tmp_path, *sweep(hit, value))
    out = runner.summary(tmp_path, plan_for(2))
    by_zero = out["all"]["readability"]
    assert by_zero["closed"]["boolq"]["8"] == 0.5 and by_zero["latent_empty"]["boolq"]["8"] == 0.0
    assert out["all"]["rule_readability"]["8"]["boolq"] == 0.0
    assert out["branch"]["eligible"] == []
    assert out["branch"]["branch_b"] is None  # cut 2 keeps no more detail than cut 4
