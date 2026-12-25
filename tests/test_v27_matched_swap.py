"""No 7B weights. Exercise real split and inline paths, non-last prefixes and both directions."""

import json

import pytest
import torch
import v27_swap_panel as p
import v27_swap_pulse as sw
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


def test_isolated_reader_imports():
    import subprocess
    import sys
    from pathlib import Path

    reader = Path(__file__).resolve().parents[1] / "scripts/read_v27_matched_swap.py"
    subprocess.run([sys.executable, "-I", "-B", str(reader), "--help"], check=True)


def tiny():
    cfg = MistralConfig(
        vocab_size=48,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=8,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
    )
    cfg._attn_implementation = "eager"
    torch.manual_seed(11)
    return NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4).eval().requires_grad_(False)


def test_crossed_panel():
    rows = {r["id"]: r for r in map(json.loads, p.panel.INLINE.read_bytes().splitlines())}
    keys = [k for block in p.layouts() for k in block]
    assert len(set(keys)) == len(keys) == 96
    assert len(list(p.operations())) * 32 == p.COUNT == 4800
    for k in ("owner", "gold", "neighbor"):
        assert set(sum(rows[i][k] == x for i in keys) for x in {rows[j][k] for j in keys}) == {24}
    for ids in p.layouts():
        group = [rows[k] for k in ids]
        assert (
            len({(r["line"], r["other_slot"], r["owner"], r["neighbor"], r["gold"]) for r in group})
            == 1
        )
        for name, (a, b) in p.EDGES.items():
            assert group[a]["overlap"] == "none"
            if name == "name":
                assert group[a]["card"] == "current pass" and group[b]["card"] == "permit"
                assert group[b]["overlap"] == "none"
            else:
                assert group[a]["card"] == group[b]["card"]
                assert group[b]["overlap"] == name.split(".")[1]
            for d in p.DEPTHS:
                assert (name, d, b, a) in p.operations() and (name, d, a, b) in p.operations()


@pytest.mark.parametrize("m", [[], [8, 9, 10]])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_actual_intervention(m, dtype):
    torch.set_num_threads(1)
    g = tiny().to(dtype)
    a = dict(query_ids=[1, 2, 7, 3], memory_ids=m)
    b = dict(query_ids=[1, 6, 2, 5, 3], memory_ids=m[::-1])
    s, t = {}, {}
    opt = dict(depths=(5, 7), alternatives={"x": 4})
    with torch.inference_mode():
        clean = sw.predict(g, a, 0, s, None, **opt)
        sw.predict(g, b, 0, t, None, **opt)
        assert not torch.equal(s[5], t[5])
        for d in opt["depths"]:
            assert sw.predict(g, a, d, s, s[d], **opt) == clean

            # Cross-check independently at the INPUT of the following layer.
            def cross(mod, args, kw, d=d):
                h = args[0] if args else kw["hidden_states"]
                assert torch.equal(h[0, -1], s[d])
                z = h.clone()
                z[0, -1] = t[d]
                return ((z, *args[1:]), kw) if args else (args, kw | {"hidden_states": z})

            h = g.model.model.layers[d].register_forward_pre_hook(cross, with_kwargs=True)
            try:
                ref = g(**tensor_batch(a["query_ids"], m, "cpu")).logits[0, -1]
            finally:
                h.remove()
            result = sw.predict(g, a, d, s, t[d], **opt)
            assert result[1] == sw.digest(ref) and result != clean
        with pytest.raises(ValueError, match="pre-pulse"):
            sw.predict(g, a, 5, t, s[5], **opt)
        assert not g.model.model.embed_tokens._forward_hooks
        assert all(not layer._forward_hooks for layer in g.model.model.layers)
        assert sw.predict(g, a, 0, {}, None, **opt) == clean


def test_reverse_sign_and_same_endpoints():
    import read_v27_matched_swap as read

    def example(x):
        return {k: x for k in (*p.prior.MEASURES, "first_gold", "first", "text", "label")} | dict(
            stop_reason="eos", ties=1, label=str(x)
        )

    a, b = example(0), example(1)
    z = read.summarize([(a, b, b, a), (a, a, a, a)])
    assert z["metrics"]["binding"]["reverse_oriented"]["mean"] == 0.5
    assert z["metrics"]["binding"]["transfer"]["mean"] == 0.5
    assert z["matches"]["first"] == dict(different=2, to_donor=2, same=2, same_stable=2)


def test_complete_replay_rejects_missing_wrong_state_and_wrong_ref(monkeypatch):
    import read_v27_matched_swap as read

    class Tokenizer:
        def decode(self, ids, **kw):
            assert ids == [3528]
            return "red"

    dec = dict(
        argmax_id=3528,
        argmax_logit=1.0,
        native_dtype="torch.bfloat16",
        top_ties=1,
        vocab_size=32768,
        alternatives={k: float(k == "red") for k in p.panel.base.ALTERNATIVES},
    )
    ans = dict(token_ids=[3528, 2], stop_reason="eos", text="red", first_decision=dec)
    data = {r["id"]: r | ans for r in map(json.loads, p.panel.INLINE.read_bytes().splitlines())}
    raw = dict.fromkeys(p.ROUTES, data)

    def predict(graph, row, depth, states, donor):
        if depth == 0:
            states.update({d: torch.tensor([d, len(row["id"])]) for d in p.DEPTHS})
        return dec, "a" * 64

    def tail(graph, row, first, guard):
        guard(1)
        return [first, 2], "eos"

    monkeypatch.setattr(sw, "predict", predict)
    monkeypatch.setattr(sw, "continuation", tail)
    phases, obs = [], []
    for group in p.groups(raw):
        obs.extend(x | {"text": "red"} for x in sw.capture(None, group, len(obs), phases.append))
    tok = Tokenizer()
    replayed, result = read.analysis(raw, obs, tok)
    assert len(phases) == 4992 and replayed == phases and len(result["sections"]) == 20
    with pytest.raises(ValueError, match="census"):
        read.analysis(raw, obs[:-1], tok)
    for key, bad, label in [
        ("tail_ref", 2, "suffix"),
        ("inserted", "f" * 64, "lineage"),
        ("donor", "x", "ordered"),
        ("logits", "e" * 64, "self/parent"),
    ]:
        changed = obs.copy()
        changed[6] = obs[6] | {key: bad}
        with pytest.raises(ValueError, match=label):
            read.analysis(raw, changed, tok)
