import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import v27_free_readout as free  # noqa: E402


def test_census_and_native_depth_pairs():
    p = free.load_plan()
    sets = {role: {free.key(r) for r in free.specs(p, role)} for role in free.CUTS}
    assert {k: len(v) for k, v in sets.items()} == free.PLANNED_SEQUENCES
    assert sets["base"] == sets["arm_A"] | sets["arm_B"]
    assert len(sets["arm_A"] & sets["arm_B"]) == 168
    assert sum(free.PLANNED_SEQUENCES.values()) == 824


def test_crossover_no_question_leak_or_empty_duplication():
    rows = list(free.specs(free.load_plan(), "base"))
    m = [r for r in rows if r["id"] == "f01" and r["seed"] == 173]
    assert len({r["prompt"] for r in m if r["route"] in ("workspace", "empty")}) == 1
    assert len({r["memory"] for r in m if r["route"] == "workspace"}) == 5
    assert all(r["memory"] == "" for r in m if r["route"] != "workspace")
    assert sum(r["route"] == "empty" for r in m) == 1
    assert len({r["prompt"] for r in m if r["route"] == "inline"}) == 5


def test_strict_labels_completely_missing_and_numbers():
    assert free.score({"kind": "fact", "gold": "No"}, " No. The ledger says otherwise.")["correct"]
    assert free.score({"kind": "fact", "gold": "Unknown"}, "Unknown: not enough information.")[
        "correct"
    ]
    assert free.score({"kind": "fact", "gold": "No"}, "There is no evidence.") == {
        "correct": False,
        "parsed": None,
    }
    assert free.score({"kind": "reasoning", "gold": "4"}, "4. Four boxes are enough.")["correct"]
    assert not free.score({"kind": "reasoning", "gold": "4"}, "4.5 boxes are needed.")["correct"]
    assert free.score({"kind": "writing"}, "yes") == {"correct": None, "parsed": None}


def fake_folder(folder, role, *, imperfect=False):
    p = free.load_plan()
    folder.mkdir()
    rows = []
    for r in free.specs(p, role):
        text = r["gold"] or "A string with literal punctuation! "
        if imperfect and r["kind"] == "fact" and r["route"] == "workspace":
            text = "No."
        rows.append(
            dict(
                r,
                role=role,
                text=text,
                query_ids=[1],
                memory_ids=[8] if r["memory"] else [],
                token_ids=[2],
                generated_tokens=1,
                max_new_tokens=r["cap"],
                top_p=p["top_p"],
                temperature=p["temperature"],
                stop_reason="eos",
                **free.score(r, text),
            )
        )
    path = folder / "free.jsonl"
    with path.open("x") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    free.ex.write_new(
        folder / "FREE.json",
        dict(
            schema="v27-free-complete-01",
            role=role,
            corpus_sha256=free.CORPUS_SHA256,
            sha256=free.ex.digest(path),
            new_sequences=len(rows),
            num_sequences=len(rows),
            generated_tokens=len(rows),
            stop_counts={"eos": len(rows)},
        ),
    )


def test_analysis_full_denominators_and_a_no_prior(tmp_path):
    base, ft = tmp_path / "base", tmp_path / "arm"
    fake_folder(base, "base")
    fake_folder(ft, "arm_B", imperfect=True)
    report = free.write_comparison(base, ft, "arm_B", tmp_path / "comparison")
    assert report["paired"]["sequences"] == 248 and report["same_cut"] == 8
    native = report["fact"]["ft"]["workspace"]
    assert native["neutral"] == {"No": 16} and native["empty"] == {"Unknown": 16}
    assert native["both_opposite_facts_correct"] == 0 and native["both_paraphrases_correct"] == 16
    assert native["source_families"] == 8
    assert report["fact"]["base"]["workspace"]["both_opposite_facts_correct"] == 32
    assert report["fact"]["ft"]["inline"]["both_opposite_facts_correct"] == 32
    assert (
        report["groups"]["fact"]["losses"] == 48
        and report["groups"]["reasoning"]["base_correct"] == 18
    )
    assert len((tmp_path / "comparison/all_pairs.jsonl").read_text().splitlines()) == 248
    assert report["reading_sheet_pairs"] == 48
    assert (tmp_path / "comparison/READING.txt").read_text().count("=====\nQUESTION\n") == 48
    with pytest.raises(FileExistsError):
        free.write_comparison(base, ft, "arm_B", tmp_path / "comparison")


def test_corrupted_bytes_do_not_produce_report(tmp_path):
    fake_folder(tmp_path / "a", "arm_A")
    with (tmp_path / "a/free.jsonl").open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="closed pair input"):
        free.observed(tmp_path / "a", "arm_A", free.load_plan())


def test_tiny_native_generation_has_exact_shared_seed_and_empty_bypass():
    import torch
    from transformers import MistralConfig, MistralForCausalLM

    from latent_workspace.native_memory import NativeMemoryCausalLM

    device = os.environ.get("LTWS_TEST_DEVICE", "cpu")
    config = MistralConfig(
        vocab_size=23,
        hidden_size=16,
        intermediate_size=24,
        num_hidden_layers=9,
        num_attention_heads=4,
        num_key_value_heads=2,
        use_cache=False,
    )
    config._attn_implementation = "eager"
    old = torch.get_num_threads()
    torch.set_num_threads(2)
    try:
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(91)
            model = MistralForCausalLM(config).eval().requires_grad_(False).to(device)
        graphs = [NativeMemoryCausalLM(model, cut=c).eval() for c in (4, 8)]
        tok = SimpleNamespace(
            apply_chat_template=lambda *_a, **_k: [1, 10], encode=lambda *_a, **_k: [11, 6]
        )
        r = next(r for r in free.specs(free.load_plan(), "base") if r["route"] == "workspace")
        q, m = free.ids(tok, r)
        assert q == [1, 10] and m == [11, 6]
        policy = dict(
            seed=r["seed"], cap=3, eos=2, temperature=0.7, top_p=0.9, guard=lambda _: None
        )
        assert free.ev.generate(graphs[0], q, [], **policy) == free.ev.generate(
            graphs[1], q, [], **policy
        )
        rec = free.ev.generate(graphs[1], q, m, **policy)
        assert len(rec["token_ids"]) == rec["generated_tokens"]
    finally:
        torch.set_num_threads(old)
