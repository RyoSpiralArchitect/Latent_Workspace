"""V26 Phase B passage readout: the condition, byte-replay and census contracts."""

import gzip
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v26_passage_readout as passage  # noqa: E402


def items(task):
    return [
        dict(
            id=f"{task}:{i}",
            group=f"group {i}",
            wrong=(i + 1) % 3,
            memory_ids=[3 + i],
            prompts={"closed": [1, 1], "inline": [1, 2, 3 + i], "latent": [1, 2]},
            **({"label": i % 2} if task == "boolq" else {"golds": ["answer"]}),
        )
        for i in range(3)
    ]


def fixture_score(row, task, cell):
    route, cut, prompt, memory = cell
    score = (
        dict(correct=bool(memory), predicted=int(bool(memory)))
        if task == "boolq"
        else dict(exact=1.0, f1=0.5, contains=1.0, answer="answer", generated_tokens=2)
    )
    return dict(
        id=row["id"],
        route=route,
        cut=cut,
        memory_tokens=len(memory),
        own_memory_tokens=len(row["memory_ids"]),
        query_tokens=len(prompt),
        **score,
    )


@pytest.mark.parametrize(
    "split,task,arm,n,expected_cuts",
    [
        ("main", "boolq", "A", 7, {None, 4, 8}),
        ("main", "boolq", "B", 7, {None, 4, 8}),
        ("main", "squad", "A", 5, {None, 4}),
        ("main", "squad", "B", 5, {None, 8}),
        ("replication", "boolq", "A", 2, {4}),
        ("replication", "squad", "B", 2, {8}),
    ],
)
def test_route_stream(tmp_path, split, task, arm, n, expected_cuts):
    rows, guards = items(task), []
    path = tmp_path / "cells.jsonl"

    def score(row, task, cell):
        route, _, prompt, memory = cell
        assert memory == (
            row["memory_ids"]
            if route == "right"
            else rows[row["wrong"]]["memory_ids"]
            if route == "wrong"
            else []
        )
        assert prompt == row["prompts"][route if route in ("closed", "inline") else "latent"]
        return fixture_score(row, task, cell)

    result = passage._write_arm_task(path, split, task, arm, rows, score, guards.append)
    records = [json.loads(line) for line in path.read_bytes().splitlines()]
    assert len(records) == result["cells"] == 3 * n
    assert {r["cut"] for r in records} == expected_cuts
    assert result["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert result["new_sequences"] == (len(records) if task == "squad" else 0)
    assert {a["n"] for a in result["table"].values()} == {3}
    assert [r["id"] for r in records] == [row["id"] for row in rows for _ in range(n)]
    assert len(guards) == 3
    with pytest.raises(FileExistsError):
        passage._write_arm_task(path, split, task, arm, rows, score, guards.append)


def test_frozen_and_replication_contracts_reject_bad_inputs():
    rows = items("boolq")
    passage._validate_items(rows, 3, "boolq")
    with pytest.raises(ValueError, match="census"):
        passage._validate_items(rows[:-1], 3, "boolq")
    rows[1]["id"] = rows[0]["id"]
    with pytest.raises(ValueError, match="Unique"):
        passage._validate_items(rows, 3, "boolq")
    rows = items("squad")
    rows[0]["wrong"] = 0
    with pytest.raises(ValueError, match="partner"):
        passage._validate_items(rows, 3, "squad")


@pytest.mark.parametrize("task,n", [("boolq", 256), ("squad", 64)])
def test_score_blind_sentinel_fixed_and_stratified(task, n):
    ids = [f"item:{i}" for i in range(60)]
    keys = passage.sentinel_keys(task, ids)
    assert len(keys) == n and keys == passage.sentinel_keys(task, list(reversed(ids)))
    counts = Counter(k[1:] for k in keys)
    assert len(counts) == 17
    assert max(counts.values()) - min(counts.values()) == 1


def test_bytewise_sentinel_mismatch_survives_and_disables_gain(tmp_path):
    rows = items("boolq")
    selected = passage.sentinel_keys("boolq", [r["id"] for r in rows], count=20)
    refs = {}
    for row in rows:
        for cell in passage._cells(row, rows, "boolq"):
            key = row["id"], *cell[:2]
            if key in selected:
                refs[key] = fixture_score(row, "boolq", cell)
    # True and 1 compare equal in Python dicts, but not as canonical Phase A records.
    key = next(k for k, r in refs.items() if r["correct"])
    refs[key]["correct"] = 1
    path = tmp_path / "sentinel.jsonl"
    result = passage._sentinel_task(
        path, "boolq", rows, selected, refs, fixture_score, lambda _: None
    )
    assert (result["matched"], result["mismatched"], result["cells"]) == (19, 1, 20)
    assert sum(not json.loads(s)["match"] for s in path.read_text().splitlines()) == 1


def test_reference_decompression_bound_and_selection_complete(tmp_path, monkeypatch):
    monkeypatch.setattr(passage, "ARCHIVE", tmp_path)
    folder = tmp_path / "boolq"
    folder.mkdir()
    raw = b'{"id":"x","cut":4,"route":"right"}\n'
    (folder / "cells.jsonl.gz").write_bytes(gzip.compress(raw))
    receipt = {"boolq/cells.jsonl": dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())}
    keys = {("x", "right", 4)}
    result, evidence = passage._frozen("boolq", keys, {"files": receipt})
    assert set(result) == keys and receipt == evidence
    with pytest.raises(ValueError, match="present"):
        passage._frozen("boolq", keys | {("missing", "wrong", 4)}, {"files": receipt})
    (folder / "cells.jsonl.gz").write_bytes(gzip.compress(raw + b" "))
    with pytest.raises((ValueError, json.JSONDecodeError)):
        passage._frozen("boolq", keys, {"files": receipt})


def test_production_selector_and_references_replay_offline():
    terminal = passage.ex.read(passage.ARCHIVE / "FINISHED.json")
    assert passage.ex.digest(passage.ARCHIVE / "FINISHED.json") == passage.PHASE_A_TERMINAL
    for task, role in (("boolq", "boolq"), ("squad", "squad_right")):
        with gzip.open(passage.ARCHIVE / role / "cells.jsonl.gz", "rb") as stream:
            ids = [r["id"] for line in stream if (r := json.loads(line))["route"] == "closed"]
        keys = passage.sentinel_keys(task, ids)
        assert (
            passage.ex.plan_hash(sorted(keys, key=passage.ex.canonical))
            == passage.SELECTION_SHA256[task]
        )
        records, _ = passage._frozen(task, keys, terminal)
        assert set(records) == keys


def test_reused_scoring_matches_phase_a_on_actual_tiny_graph():
    import torch
    from transformers import MistralConfig, MistralForCausalLM

    from latent_workspace.native_memory import NativeMemoryCausalLM

    previous_threads = torch.get_num_threads()
    torch.set_num_threads(2)
    try:
        config = MistralConfig(
            vocab_size=31,
            hidden_size=16,
            intermediate_size=24,
            num_hidden_layers=9,
            num_attention_heads=4,
            num_key_value_heads=2,
            use_cache=False,
        )
        config._attn_implementation = "eager"
        device = os.environ.get("LTWS_TEST_DEVICE", "cpu")
        base = NativeMemoryCausalLM(MistralForCausalLM(config).to(device), cut=4)
        base.eval().requires_grad_(False)
        graphs = passage.sweep.graphs(base, cuts=[4, 8])
        plan = dict(
            candidate_tokens={"no": 7, "yes": 8},
            squad_generation=dict(seed=42, max_new_tokens=2, temperature=0, top_p=1),
        )
        tokenizer = SimpleNamespace(eos_token_id=30, decode=lambda *_args, **_kw: "Answer")
        with torch.no_grad():
            for task in ("boolq", "squad"):
                rows = items(task)
                cell = next(c for c in passage._cells(rows[0], rows, task) if c[:2] == ("wrong", 8))
                actual = passage._score(
                    rows[0], task, cell, graphs, 4, tokenizer, plan, device, lambda _: None
                )
                if task == "boolq":
                    ref = passage.sweep.boolq_cell(
                        graphs[8], rows[0], cell[2], cell[3], plan["candidate_tokens"], device
                    )
                else:
                    ref = passage.sweep.squad_cell(
                        graphs[8],
                        rows[0],
                        cell[2],
                        cell[3],
                        tokenizer,
                        plan["squad_generation"],
                        device,
                    )
                assert all(actual[k] == v for k, v in ref.items())
    finally:
        torch.set_num_threads(previous_threads)
