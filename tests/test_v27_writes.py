"""Actual split Mistral, controlled recomposition and complete offline audit fixtures."""

import json
from collections import Counter

import pytest
import read_v27_writes as read
import torch
import v27_write_panel as p
import v27_write_pulse as w
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


def test_isolated_reader_imports():
    import subprocess
    import sys
    from pathlib import Path

    reader = Path(__file__).resolve().parents[1] / "scripts/read_v27_writes.py"
    subprocess.run([sys.executable, "-I", "-B", str(reader), "--help"], check=True)


def test_paired_census():
    inline = {x["id"]: x for x in map(json.loads, p.panel.INLINE.read_bytes().splitlines())}
    raw = dict(
        inline=inline,
        workspace={
            v["id"]: inline[v["id"]] | v
            for v in map(json.loads, p.panel.WS.read_bytes().splitlines())
        },
    )
    p.check(raw)
    assert [x[:6] for x in p.layouts()] == list(p.prior.layouts())
    assert len(set(p.SITES)) == 43 and len(list(p.operations())) == 1904
    assert len(set(p.operations())) == 1904 and p.COUNT == 60928
    for at in [0, 6]:
        part = [raw["inline"][r[at]] for r in p.layouts()]
        for k in ("gold", "neighbor", "owner"):
            assert sorted(Counter(x[k] for x in part).values()) == [4] * 4
    for role in ("R", "A", "M", "AM", "AC"):
        ops = [x for x in p.operations() if x[1] == role and x[2] == 21]
        assert Counter(x[0] for x in ops) == {
            "self": 12,
            "layout": 12,
            **dict.fromkeys(p.prior.EDGES, 4),
        }
        assert all((name, role, 21, s, r) in ops for name, _, _, r, s in ops)


@pytest.mark.parametrize("mem", [[], [11, 8, 9]])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_write_vs_explicit_recomposition(mem, dtype):
    torch.set_num_threads(1)
    torch.manual_seed(117)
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
    graph = (
        NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4).to(dtype).eval().requires_grad_(False)
    )
    q = [1, 5, 8, 4]
    a = dict(query_ids=q, memory_ids=mem)
    b = dict(query_ids=[1, 6, 10, 11, 4], memory_ids=mem[::-1])
    s, t = {}, {}
    opts = dict(residuals=(5, 6, 7, 8), blocks=(6, 8), alternatives={"x": 5})
    with torch.inference_mode():
        native = w.predict(graph, a, "clean", 0, s, None, **opts)
        w.predict(graph, b, "clean", 0, t, None, **opts)
        for d in opts["blocks"]:
            layer = graph.model.model.layers[d - 1]
            for site in ("R", *p.WRITES):
                assert w.predict(graph, a, site, d, s, s, **opts)[:2] == native[:2]
                result = w.predict(graph, a, site, d, s, t, **opts)
                if site == "R" and d == 8:
                    # The donor query has a different length (and GEMM shape).
                    # Test exact parity against the donor vector at recipient shape.
                    h = t["R8"].expand(1, len(q), -1).contiguous()
                    direct = graph.host.head(graph.model.model.norm(h))[0, -1]
                    assert result[1] == w.digest(direct)

                # Reconstruct a replacement *whole block output* without component hooks.
                def recompute(mod, args, kw, out, role=site, depth=d):
                    h = args[0] if args else kw["hidden_states"]
                    y = out.clone()
                    if role == "R":
                        y[0, -1] = t[f"R{depth}"]
                    else:
                        h = h.clone()
                        h[0, -1] += (s if role == "M" else t)[f"A{depth}"]
                        m = (
                            mod.mlp(mod.post_attention_layernorm(h))[0, -1]
                            if role == "A"
                            else (s if role == "AC" else t)[f"M{depth}"]
                        )
                        y[0, -1] = h[0, -1] + m
                    return y

                handle = layer.register_forward_hook(recompute, with_kwargs=True)
                try:
                    z = graph(**tensor_batch(q, mem, "cpu")).logits[0, -1]
                finally:
                    handle.remove()
                assert result[1] == w.digest(z)
        with pytest.raises(ValueError, match="pre-pulse"):
            w.predict(graph, a, "AC", 6, t, s, **opts)
        for c in graph.model.model.layers:
            assert not any(j._forward_hooks for j in (c, c.mlp, c.self_attn))
        assert not graph.model.model.embed_tokens._forward_hooks
        assert w.predict(graph, a, "clean", 0, {}, None, **opts) == native


def test_full_audit(monkeypatch):
    class Tok:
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
    raw = dict.fromkeys(p.prior.ROUTES, data)

    def fake(graph, row, site, d, clean, donor):
        if not d:
            for k, j in p.SITES:
                if len(k) == 1:
                    clean[f"{k}{j}"] = torch.tensor([ord(k), j, len(row["id"])])
        if site in p.WRITES:
            z = clean if site == "M" else donor
            return dec, "b" * 64, w.digest(z[f"M{d}"])
        return dec, "b" * 64, None

    def tail(graph, row, first, guard):
        guard(1)
        return [first, 2], "eos"

    monkeypatch.setattr(w, "predict", fake)
    monkeypatch.setattr(w, "continuation", tail)
    obs, phases = [], []
    for group in p.groups(raw):
        obs.extend(x | {"text": "red"} for x in w.capture(None, group, len(obs), phases.append))
    replay, result = read.analysis(raw, obs, Tok())
    assert replay == phases and len(replay) == p.COUNT + 384
    assert result["kinds"] == {
        "clean": 384,
        "self": 16512,
        "layout": 16512,
        **dict.fromkeys(p.prior.EDGES, 5504),
    }
    sections = read.summarize(result["records"])
    assert len(sections) == 88
    assert (
        sections["other/inline/line2/name"]["AC21"]["metrics"]["binding"]["transfer"]["mean"] == 0
    )
    with pytest.raises(ValueError, match="census"):
        read.analysis(raw, obs[:-1], Tok())
    i = next(k for k, x in enumerate(obs) if x["site"] == "AC" and x["kind"] == "pass.gold")
    for index, key, val, match in [
        (12, "logits", "a" * 64, "self"),
        (23, "tail_ref", 5, "suffix"),
        (17, "site", "M", "ordered"),
        (i, "pulse", obs[i]["pulse"] | {"mlp": "recomputed"}, "lineage"),
        (i, "natural_mlp", "a" * 64, "natural MLP"),
    ]:
        t = obs.copy()
        t[index] = t[index] | {key: val}
        with pytest.raises(ValueError, match=match):
            read.analysis(raw, t, Tok())
