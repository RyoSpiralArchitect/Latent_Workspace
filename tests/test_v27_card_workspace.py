"""No model body is needed to check the two delivery routes and their paired accounting."""

import copy
import io
import os
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest
import read_v27_card_workspace as read
import v23_generation_cache as cache
import v27_card_workspace_pair as p
from v27_card_workspace_observer import observe_generation


@pytest.fixture(scope="module")
def bank():
    tok = p.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, p.base.verified(tok), p.verified(tok)


def test_frozen_semantics_different_delivery(bank):
    tok, inline, workspace = bank
    assert len(workspace) == len(set(r["join_sha256"] for r in workspace)) == 256
    assert Counter((r["n"], r["b"], r["l"], r["s"]) for r in workspace).most_common()[-1][1] == 16
    for a, b in zip(inline, workspace, strict=True):
        for key in ("id", "join_sha256", "question", "record", "gold", "neighbor", "target_ids"):
            assert a[key] == b[key]
        assert a["query_sha256"] == b["inline_query_sha256"] != b["query_sha256"]
        assert not a["memory_ids"] and b["memory_ids"]
        assert not any(c in tok.decode(b["query_ids"]).lower() for c in p.base.PALETTE)
        assert b["memory_ids"] == p.base.ids_for(tok, "Record: " + b["record"])


def observation(tok, row, text):
    tokens = tok.encode(text, add_special_tokens=False).ids + [2]
    alt = p.base.ALTERNATIVES
    scores = {word: 5.0 if i == tokens[0] else 1.0 for word, i in alt.items()}
    o = {k: row[k] for k in ("id", "query_ids", "memory_ids", "join_sha256")} | dict(
        text=text,
        token_ids=tokens,
        stop_reason="eos",
        first_decision=dict(
            argmax_id=tokens[0],
            argmax_logit=5.0,
            top_ties=1,
            vocab_size=tok.get_vocab_size(),
            native_dtype="torch.bfloat16",
            alternatives=scores,
        ),
    )
    if row["memory_ids"]:
        o["route_witness"] = dict(
            cut=4,
            nonempty_memory_forwards=len(tokens),
            first_query_sha256=row["query_sha256"],
            memory_sha256=row["memory_sha256"],
            query_tokens=len(row["query_ids"]),
            memory_tokens=len(row["memory_ids"]),
        )
    return o


def test_bare_neighbor_loss_is_not_necessarily_a_repair(bank):
    tok, inline, ws = bank
    aa, bb = [], []
    seen = 0
    for r, s in zip(inline, ws, strict=True):
        focus = (r["n"], r["l"], r["s"]) == (0, 0, 1)
        aa.append(observation(tok, r, r["neighbor"] if focus else r["gold"]))
        result = s["gold"]
        if focus:
            result = (
                s["gold"],
                "The answer is " + s["gold"] + ".",
                s["neighbor"],
                s["gold"].capitalize(),
            )[seen % 4]
            seen += 1
        bb.append(observation(tok, s, result))
    iv = read.endpoints(inline, aa, tok, workspace=False)
    wv = read.endpoints(ws, bb, tok, workspace=True)
    rep = read.paired(inline, iv, wv)["sections"]
    f = rep["primary_permit_first_slot2"]
    assert f["n"] == seen == 32 and rep["other_224"]["n"] == 224
    assert f["neighbor_pair"] == dict(both=8, inline_only=24, workspace_only=0, neither=0)
    assert f["strict_pair"] == dict(both=0, inline_only=0, workspace_only=8, neither=24)
    ds = f["workspace_destinations_of_inline_neighbors"]
    assert ds["strict_exact"] == ds["target_non_strict"] == ds["neighbor"] == 8
    assert sum(ds.values()) == 32 and f["lower_margin"]["increased"] == 24
    assert rep["all"]["strict_pair"]["both"] == 224
    with pytest.raises(ValueError, match="full ordered"):
        read.endpoints(ws, bb[:-1], tok, workspace=True)
    with pytest.raises(ValueError, match="full ordered"):
        read.endpoints(ws, list(reversed(bb)), tok, workspace=True)
    with pytest.raises(ValueError, match="coverage"):
        read.paired(inline, iv, dict(list(wv.items())[1:]))


@pytest.mark.parametrize(
    "change",
    ["cut", "nonempty_memory_forwards", "memory_sha256", "join_sha256", "memory_ids", "argmax_id"],
)
def test_corrupt_observation_cannot_join(bank, change):
    tok, _, ws = bank
    obs = [observation(tok, r, r["gold"]) for r in ws]
    o = obs[0]
    if change in o["route_witness"]:
        o["route_witness"][change] = "wrong"
    elif change == "argmax_id":
        o["first_decision"][change] = 2
    else:
        o[change] = [] if change == "memory_ids" else "wrong"
    with pytest.raises(ValueError):
        read.endpoints(ws, obs, tok, workspace=True)


@pytest.mark.parametrize(
    "corrupt", ["none", "missing_mask", "memory_step2", "query_step1", "empty", "cut"]
)
def test_witness_checks_each_native_call_without_changing_generation(bank, corrupt):
    import torch

    tok, _, ws = bank
    r = copy.deepcopy(ws[0])

    class Dummy(torch.nn.Module):
        cut = 4

        def __init__(self):
            super().__init__()
            self.marker = torch.nn.Parameter(torch.ones(1), requires_grad=False)
            self.calls = 0

        def forward(self, input_ids, attention_mask, memory_ids, memory_mask=None):
            self.calls += 1
            v = torch.zeros(1, 1, tok.get_vocab_size(), dtype=torch.bfloat16)
            v[
                0, 0, p.base.PALETTE[r["gold"]] if input_ids.shape[-1] == len(r["query_ids"]) else 2
            ] = 5
            return SimpleNamespace(logits=v)

    graph = Dummy()
    args = dict(journal=io.StringIO(), guard=lambda phase: None)
    plain = cache.generate(graph, r["query_ids"], r["memory_ids"], **p.POLICY, **args)
    assert graph.calls == 2

    def edit(module, args, kw):
        if corrupt == "missing_mask":
            kw.pop("memory_mask")
        if corrupt == "memory_step2" and module.calls == 3:
            kw["memory_ids"] = kw["memory_ids"] + 1
        if corrupt == "query_step1":
            kw["input_ids"] = kw["input_ids"] + 1
        return args, kw

    graph.register_forward_pre_hook(edit, with_kwargs=True)
    if corrupt == "empty":
        r["memory_ids"] = []
    if corrupt == "cut":
        graph.cut = 0
    if corrupt == "none":
        result, d, witness = observe_generation(graph, r, cache.generate, **args)
        assert result == plain and graph.calls == 4 and d["argmax_id"] == plain["token_ids"][0]
        assert (
            witness["nonempty_memory_forwards"] == 2
            and witness["memory_sha256"] == r["memory_sha256"]
        )
    else:
        with pytest.raises(ValueError):
            observe_generation(graph, r, cache.generate, **args)
        assert graph.calls == {"cut": 2, "empty": 2, "memory_step2": 4}.get(corrupt, 3)
    assert not graph._forward_hooks
