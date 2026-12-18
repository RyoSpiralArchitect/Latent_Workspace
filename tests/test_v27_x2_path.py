"""End-to-end path replay, independent tensor recomposition and fault injection."""

import json
from collections import Counter

import pytest
import read_v27_x2_path as read
import torch
import v27_x2_path_panel as p
import v27_x2_path_pulse as path
from transformers import MistralConfig, MistralForCausalLM

from latent_workspace.native_evaluation import tensor_batch
from latent_workspace.native_memory import NativeMemoryCausalLM


def raw_inputs():
    a = {x["id"]: x for x in map(json.loads, p.panel.INLINE.read_bytes().splitlines())}
    return dict(
        inline=a,
        workspace={
            x["id"]: a[x["id"]] | x for x in map(json.loads, p.panel.WS.read_bytes().splitlines())
        },
    )


def test_factorial():
    raw = raw_inputs()
    p.check(raw)
    ops = list(p.operations())
    assert len(set(ops)) == len(ops) == 2264 and len(ops) * 32 == 72448
    for sub, prev in zip(p.layouts(), p.old.layouts(), strict=True):
        assert sub[:6] + sub[18:] == prev
    for edge, a, b in p.pairs():
        assert (edge, b, a) in set(p.pairs())
    for corner in range(4):
        for key in ("gold", "neighbor", "owner", "other_slot", "card"):
            count = Counter(
                raw["inline"][layout[corner * 6 + sub]][key]
                for layout in p.layouts()
                for sub in (0, 3)
            )
            assert len(set(count.values())) == 1 and len(count) > 1
    raw["workspace"][next(p.layouts())[12]]["record"] = "bad"
    with pytest.raises(ValueError, match="slot only|owner only"):
        p.check(raw)


@pytest.mark.parametrize("mem", [[], [11, 8, 9]])
@pytest.mark.parametrize("dtype", [torch.float32, torch.bfloat16])
def test_last_only_reader(mem, dtype):
    torch.set_num_threads(1)
    torch.manual_seed(2731)
    cfg = MistralConfig(
        vocab_size=48,
        hidden_size=32,
        intermediate_size=64,
        num_hidden_layers=9,
        num_attention_heads=4,
        num_key_value_heads=2,
        max_position_embeddings=128,
    )
    cfg._attn_implementation = "eager"
    graph = (
        NativeMemoryCausalLM(MistralForCausalLM(cfg), cut=4).to(dtype).eval().requires_grad_(False)
    )
    layers = graph.model.model.layers
    rows = [
        dict(query_ids=[1, 5, 8, 4], memory_ids=mem),
        dict(query_ids=[1, 6, 10, 11, 4], memory_ids=mem[::-1]),
    ]
    states = [{}, {}]
    hashes, streams, prefixes = {}, {}, {}
    opts = dict(read=8, residuals=(5, 6, 7, 8), blocks=(6, 8), alternatives={"x": 5})

    def run(site, d, r=0, s=1):
        return path.intervene(
            graph, rows[r], ("unused", site, d, r, s), states, hashes, streams, prefixes, **opts
        )

    def explicit(ix, depth=None, other=None, forced=None):
        # Independent replacement at input, not output, of the next block.
        # For a forced A8 recompute the whole layer output from input + forced + MLP.
        from contextlib import ExitStack

        actual = {}

        def early(module, args, kw):
            arg = args[0] if args else kw["hidden_states"]
            h = arg.clone()
            h[0, -1] = states[other][f"R{depth}"]
            if args:
                return (h, *args[1:]), kw
            return args, dict(kw, hidden_states=h)

        def save(module, args, out):
            actual["attention"] = path.last(out)[0, -1].clone()

        def final(module, args, kwargs, out):
            if forced is None:
                return None
            h = (args[0] if args else kwargs["hidden_states"]).clone()
            h[0, -1] += forced
            y = out.clone()
            y[0, -1] = h[0, -1] + module.mlp(module.post_attention_layernorm(h))[0, -1]
            return y

        row = rows[ix]
        with ExitStack() as hooks:
            if depth:
                hooks.callback(
                    layers[depth].register_forward_pre_hook(early, with_kwargs=True).remove
                )
            hooks.callback(layers[7].self_attn.register_forward_hook(save).remove)
            hooks.callback(layers[7].register_forward_hook(final, with_kwargs=True).remove)
            logits = graph(**tensor_batch(row["query_ids"], row["memory_ids"], "cpu")).logits[0, -1]
            return path.digest(logits), actual["attention"]

    with torch.inference_mode():
        for i in range(2):
            clean = run("clean", 0, i, i)
            assert clean[1] == explicit(i)[0]
        for d in (6, 7):
            for r, s in ((0, 0), (0, 1), (1, 0)):
                got = run("R", d, r, s)
                ref, attn = explicit(r, d, s)
                assert got[1] == ref and got[4]["natural"] == path.digest(attn)
                assert run("K", d, r, s)[1] == explicit(r, d, s, states[r]["A8"])[0]
                assert run("I", d, r, s)[1] == explicit(r, forced=attn)[0]
        rev = explicit(1, 7, 0)[1]
        assert run("V", 7)[1] == explicit(0, forced=rev)[0]
        assert run("V", 7, 0, 0)[1] == explicit(0)[0]
        assert run("A", 8)[1] == explicit(0, forced=states[1]["A8"])[0]
        with pytest.raises(ValueError, match="reader-input control"):
            run("V", 6)
        prefixes[0] = "bad"
        with pytest.raises(ValueError, match="earlier reader positions"):
            run("R", 6)
        assert all(not m._forward_hooks and not m._forward_pre_hooks for m in graph.modules())
        assert explicit(0)[0] == run("A", 8, 0, 0)[1]


def test_full_path_ledger(monkeypatch):
    """No real labels: all first outputs use the same word; vectors have distinct IDs."""
    from functools import lru_cache
    from hashlib import sha256

    class Tok:
        def decode(self, ids, **kw):
            assert ids == [3528]
            return "red"

    @lru_cache(None)
    def ident(*parts):
        return sha256(str(parts).encode()).hexdigest()

    dec = dict(
        argmax_id=3528,
        argmax_logit=1.0,
        native_dtype="torch.bfloat16",
        top_ties=1,
        vocab_size=32768,
        alternatives={c: float(c == "red") for c in p.panel.base.ALTERNATIVES},
    )
    answer = dict(first_decision=dec, text="red", stop_reason="eos", token_ids=[3528, 2])
    source = raw_inputs()
    for rows in source.values():
        for row in rows.values():
            row.update(answer)

    def fake(graph, row, site, d, clean, donor, **kwargs):
        used = (clean if site == "M" else donor)[f"A{d}"]
        m = clean[f"M{d}"] if used == clean[f"A{d}"] else ident(row["id"], d, used)
        return dec, ident(row["id"]), m

    def through(graph, row, site, d, own, donor, prefix, **kwargs):
        rid = row["id"]
        if not d:
            for i in p.RESIDUALS:
                for t in "RAM" if i in p.BLOCKS else "R":
                    own[f"{t}{i}"] = ident(rid, t, i)
        if not d or own is donor:
            x, a, m, y = (own[t] for t in ("R19", "A20", "M20", "R20"))
        else:
            x = donor["R19"] if d == 19 else ident(rid, "early", d, donor[f"R{d}"])
            a = ident(x, rid)
            m = ident(site, a)
            y = ident("out", m)
        z = dict(
            prefix=ident("prefix", rid),
            input=x,
            natural=a,
            used=own["A20"] if site == "K" else a,
            mlp=m,
            out=y,
        )
        return dec, ident(rid), z, a

    def continuation(graph, row, first, guard):
        guard(1)
        return [first, 2], "eos"

    monkeypatch.setattr(path, "through", through)
    monkeypatch.setattr(path.native, "predict", fake)
    monkeypatch.setattr(path, "digest", lambda x: x)
    monkeypatch.setattr(path, "same", lambda x, y: x == y)
    monkeypatch.setattr(path, "continuation", continuation)
    rows, steps = [], []
    for group in p.groups(source):
        rows.extend(z | {"text": "red"} for z in path.capture(None, group, len(rows), steps.append))
    phases, report = read.analysis(source, rows, Tok())
    assert len(rows) == 72448 and phases == steps and len(phases) == 73216
    assert len(report["records"]) == p.COUNT
    with pytest.raises(ValueError, match="whole census"):
        read.analysis(source, rows[:-1], Tok())

    def selected(site, d):
        return next(
            i
            for i, r in enumerate(rows)
            if r["kind"] == "name" and r["site"] == site and r["depth"] == d
        )

    i = selected("I", 19)
    v = selected("V", 19)
    k = selected("K", 17)
    h = selected("R", 19)
    assert rows[i]["pulse"]["attention"] != rows[v]["pulse"]["attention"]
    for idx, field, value, msg in [
        (i, "pulse", rows[v]["pulse"], "write lineage"),
        (v, "pulse", rows[i]["pulse"], "write lineage"),
        (k, "reader", rows[k]["reader"] | dict(used=ident("other")), "clamp"),
        (h, "reader", rows[h]["reader"] | dict(input=ident("wrong")), "last input"),
        (h, "reader", rows[h]["reader"] | dict(prefix=ident("spill")), "prefix"),
        (24, "logits", ident("bad"), "self or parent"),
        (i, "tail_ref", 0, "suffix"),
        (k, "depth", 16, "ordered"),
    ]:
        broken = rows.copy()
        broken[idx] = broken[idx] | {field: value}
        with pytest.raises(ValueError, match=msg):
            read.analysis(source, broken, Tok())
