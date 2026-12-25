"""Factor isolation, deferred joins, passive first-step reads and explicit missingness."""

import copy
import io
import json
import os
import sys
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import read_v27_card_name_content as read  # noqa: E402
import v23_generation_cache as cache  # noqa: E402
import v27_card_first_decision as first  # noqa: E402
import v27_card_name_content_panel as p  # noqa: E402


@pytest.fixture(scope="module")
def frozen():
    tok = p.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, p.verified(tok)


def test_factorial_and_no_query_leak(frozen):
    tok, rows = frozen
    ws = list(map(json.loads, p.WS.read_bytes().splitlines()))
    assert len(rows) == 256 and [v["id"] for v in ws] == [r["id"] for r in rows]
    assert len({r["join_sha256"] for r in rows}) == 256
    for r, w in zip(rows, ws, strict=True):
        assert (
            w["record"] == r["record"] and w["question"] == r["question"] and w["gold"] == r["gold"]
        )
        assert w["join_sha256"] == r["join_sha256"] and w["target_ids"] == r["target_ids"]
        assert w["query_ids"] == p.ids_for(tok, p.form.render(p.INSTRUCTION, r["question"]))
        assert w["memory_ids"] == p.ids_for(tok, "Record: " + r["record"])
        assert all(c not in tok.decode(w["query_ids"]).lower() for c in p.PALETTE)
        assert r["memory_ids"] == [] and w["query_ids"] != r["query_ids"] and w["memory_ids"]
    assert (
        Counter(
            (r["card"], r["content"], r["card_line"], r["position"]) for r in rows
        ).most_common()[-1][1]
        == 16
    )


@pytest.mark.parametrize("axis", p.AXES)
def test_orthogonal_pairs(frozen, axis):
    _, rows = frozen
    idx = {r["id"]: r for r in rows}
    edges = [e for e in p.matches(rows) if e["axis"] == axis]
    assert len(edges) == 128
    assert Counter(k for e in edges for k in (e["a"], e["b"])) == Counter(idx.keys())
    for e in edges:
        a, b = (idx[e[k]] for k in ("a", "b"))
        diffs = [k for k in ("group", "x", "y", "n", "b", "l", "s") if a[k] != b[k]]
        assert diffs == [p.BIT[axis]]
        if axis == "name":
            assert (a["gold"], a["neighbor"]) == (b["gold"], b["neighbor"])
            assert (a["card"], b["card"]) == ("permit", "current pass")
        if axis == "content":
            assert (
                a["question"] == b["question"]
                and a["gold"] != b["gold"]
                or (a["question"] == b["question"] and a["gold_shared"] and b["gold_shared"])
            )
    assert sum(e["gold_changes"] for e in edges) == dict(name=0, line=0, slot=128, content=96)[axis]


@pytest.mark.parametrize("which", ["query", "memory", "id", "gold"])
def test_tampered_deferred_route_fails(tmp_path, monkeypatch, frozen, which):
    tok, _ = frozen
    lines = p.WS.read_bytes().splitlines(keepends=True)
    obj = json.loads(lines[0])
    obj[{"query": "query_ids", "memory": "memory_ids"}.get(which, which)] = "tampered"
    path = tmp_path / "wrong.jsonl"
    path.write_bytes(p.encoded(obj) + b"".join(lines[1:]))
    monkeypatch.setattr(p, "WS", path)
    with pytest.raises(ValueError, match="frozen route"):
        p.verified(tok)


def observation(r, tok, word=None):
    word = word or r["gold"]
    scores = dict.fromkeys(p.ALTERNATIVES, 1.0)
    scores[word] = 5.0
    return {k: r[k] for k in ("id", "query_ids", "memory_ids")} | dict(
        text=word,
        token_ids=[p.ALTERNATIVES[word], 2],
        stop_reason="eos",
        first_decision=dict(
            argmax_id=p.ALTERNATIVES[word],
            argmax_logit=5.0,
            top_ties=1,
            vocab_size=tok.get_vocab_size(),
            native_dtype="torch.bfloat16",
            alternatives=scores,
        ),
    )


def test_whole_panel_and_score_separation(frozen):
    tok, rows = frozen
    obs = [
        observation(
            r,
            tok,
            r["neighbor"].capitalize() if (r["n"], r["l"], r["s"]) == (0, 0, 1) else r["gold"],
        )
        for r in rows
    ]
    rep = read.summarize(rows, obs, tok)
    assert rep["sections"]["focal"]["labels"]["neighbor"] == 32
    assert rep["sections"]["focal"]["strict"]["other_bare_word"] == 32
    assert rep["sections"]["focal"]["first_step"]["case_max_margin"]["neighbor"] == 32
    assert rep["contrasts"]["name/focal"]["neighbor_pair"] == dict(
        both=0, a_only=32, b_only=0, neither=0
    )
    assert rep["contrasts"]["line/slot2"]["neighbor_pair"]["a_only"] == 32
    assert rep["workspace"]["model_calls"] == 0
    assert len(read.literal_panel(rows, obs, rep).split(" | eos |")) - 1 == 256
    with pytest.raises(ValueError):
        read.summarize(rows, obs[:-1], tok)


@pytest.mark.parametrize(
    "change",
    ["wrong_argmax", "nonfinite", "too_many", "fake_tie", "spelling", "global_max", "decode"],
)
def test_corrupt_telemetry_or_reply_rejected(frozen, change):
    tok, rows = frozen
    r = rows[0]
    o = observation(r, tok)
    d = o["first_decision"]
    if change == "wrong_argmax":
        d["argmax_id"] = 2
    if change == "nonfinite":
        d["alternatives"]["blue"] = float("nan")
    if change == "too_many":
        d["top_ties"] = tok.get_vocab_size() + 1
    if change == "fake_tie":
        d["top_ties"] = 0
    if change == "spelling":
        d["alternatives"].pop("Red")
    if change == "global_max":
        d["argmax_logit"] = 0
    if change == "decode":
        o["text"] = "bad decoded suffix"
        with pytest.raises(ValueError):
            read.summarize(rows, [o] + [observation(q, tok) for q in rows[1:]], tok)
    else:
        with pytest.raises(ValueError):
            read.decision(r, o, tok)


def test_observer_is_transparent_and_has_no_extra_forwards(frozen):
    import torch

    tok, rows = frozen
    r = rows[0]

    class Dummy(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.marker = torch.nn.Parameter(torch.ones(1), requires_grad=False)
            self.calls = 0

        def forward(self, input_ids, attention_mask):
            self.calls += 1
            v = torch.zeros(1, 1, tok.get_vocab_size(), dtype=torch.bfloat16)
            v[0, 0, p.PALETTE[r["gold"]] if input_ids.shape[-1] == len(r["query_ids"]) else 2] = 5
            return SimpleNamespace(logits=v)

    graph = Dummy()
    args = dict(journal=io.StringIO(), guard=lambda phase: None)
    plain = cache.generate(graph, r["query_ids"], [], **p.POLICY, **args)
    answer, d = first.observe_generation(graph, r, cache.generate, **args)
    assert plain == answer and graph.calls == 4 and not graph._forward_hooks
    first.validate(d, answer, tok.get_vocab_size())
    assert d["argmax_id"] == p.PALETTE[r["gold"]]
    bad = copy.deepcopy(r)
    bad["memory_ids"] = [11]
    with pytest.raises(ValueError):
        first.observe_generation(graph, bad, cache.generate, **args)
    assert graph.calls == 4
