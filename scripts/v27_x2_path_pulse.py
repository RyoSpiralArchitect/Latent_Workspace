"""Separate the effect through one downstream attention output from other paths.

All other prompt positions remain untouched. Never use edited vectors in continuation.
"""

from contextlib import ExitStack

import v27_write_pulse as native
import v27_x2_path_panel as p
from run_v27_binding_calibration import need
from v27_swap_pulse import continuation, digest


def same(a, b):
    import torch

    return (
        a.device == b.device
        and a.dtype == b.dtype
        and a.shape == b.shape
        and torch.equal(a.contiguous().view(torch.uint8), b.contiguous().view(torch.uint8))
    )


def last(out):
    return out[0] if isinstance(out, tuple) else out


def through(graph, row, site, d, own, donor, prefix, *, read, opts):
    """R: natural downstream read; K: same stream but clamp the read to clean.

    The earlier prefix is identified by its native vector hash at entry to the
    read block, not inferred from the final task labels or from the token IDs.
    """
    layer = graph.model.model.layers[read - 1]
    read_key = f"A{read}"
    z = {}
    size = len(row["query_ids"]) + len(row["memory_ids"])

    def incoming(mod, args, kwargs):
        h = args[0] if args else kwargs["hidden_states"]
        need(h.ndim == 3 and h.shape[:2] == (1, size) and not z, "one reader input")
        z["prefix"] = digest(h[0, :-1])
        z["input"] = h[0, -1].detach().clone()
        if site != "clean":
            need(prefix == z["prefix"], "earlier reader positions changed")
            if d + 1 == read:
                need(same(z["input"], donor[f"R{d}"]), "last reader input")

    def attention(mod, args, out):
        h = last(out)
        need("input" in z and "natural" not in z and h.shape[:2] == (1, size), "one read")
        z["natural"] = h[0, -1].detach().clone()
        z["used"] = own[read_key] if site == "K" else z["natural"]
        if site == "K":
            need(same_contract(h[0, -1], z["used"]), "reader clamp dtype and device")
            edited = h.clone()
            edited[0, -1].copy_(z["used"])
            return (edited, *out[1:]) if isinstance(out, tuple) else edited

    def mlp(mod, args, out):
        need("used" in z and "mlp" not in z, "one reader MLP")
        z["mlp"] = last(out)[0, -1].detach().clone()

    def output(mod, args, out):
        need("mlp" in z and "out" not in z, "one reader output")
        h = last(out)[0, -1]
        need(same(h, (z["input"] + z["used"]) + z["mlp"]), "native reader reconstruction")
        z["out"] = h.detach().clone()

    with ExitStack() as hooks:
        hooks.callback(layer.register_forward_pre_hook(incoming, with_kwargs=True).remove)
        for module, fn in ((layer.self_attn, attention), (layer.mlp, mlp), (layer, output)):
            hooks.callback(module.register_forward_hook(fn).remove)
        dec, logits, m = native.predict(
            graph, row, "clean" if not d else "R", d, own, donor, **opts
        )
    need(m is None and "out" in z, "full read")
    if not d or own is donor:
        need(
            all(
                same(z[k], own[key])
                for k, key in (
                    ("input", f"R{read - 1}"),
                    ("natural", read_key),
                    ("used", read_key),
                    ("mlp", f"M{read}"),
                    ("out", f"R{read}"),
                )
            ),
            "clean reader identity",
        )
    receipt = {k: t if k == "prefix" else digest(t) for k, t in z.items()}
    return dec, logits, receipt, z["natural"]


def same_contract(x, y):
    return x.shape == y.shape and x.dtype == y.dtype and x.device == y.device


def intervene(
    graph,
    row,
    op,
    states,
    hashes,
    streams,
    prefixes,
    *,
    read=p.READ,
    residuals=p.RESIDUALS,
    blocks=p.BLOCKS,
    alternatives=None,
):
    _, site, d, r, s = op
    opts = dict(residuals=residuals, blocks=blocks, alternatives=alternatives)
    own = states[r]
    donor = states[s] if d else None
    # Each readout starts from the unmodified prompt. R and K separately
    # recompute everything up to the downstream write, including the MLP.
    if site in ("clean", "R", "K"):
        dec, full, z, out = through(
            graph, row, site, d, own, donor, prefixes.get(r), read=read, opts=opts
        )
        if not d:
            hashes[r] = {key: digest(t) for key, t in own.items()}
            prefixes[r] = z["prefix"]
        elif site == "R":
            streams[d, r, s] = (z, out)
        else:
            before, actual = streams[d, r, s]
            need(same(out, actual) and z["input"] == before["input"], "natural reader replay")
        pulse = (
            native.receipt("R", d, r, s, hashes) if d else native.receipt("clean", 0, r, s, hashes)
        )
        return dec, full, None, pulse, z

    if site in ("I", "V"):
        # I: reader output induced by this replacement in the recipient prefix.
        # V: reverse R19 run, thus a recipient last state in the donor prefix.
        need(site == "I" or d + 1 == read, "V is a reader-input control")
        u, v = (s, r) if site == "V" else (r, s)
        ref, readout = streams[d, u, v]
        label = f"A{read}"
        need(digest(readout) == ref["natural"], "unaltered induced write")
        dec, full, mlp = native.predict(graph, row, "A", read, own, {label: readout}, **opts)
        pulse = dict(incoming=hashes[r][f"R{read - 1}"], attention=ref["natural"], mlp="recomputed")
        return dec, full, mlp, pulse, None

    dec, full, mlp = native.predict(graph, row, site, d, own, donor, **opts)
    return dec, full, mlp, native.receipt(site, d, r, s, hashes), None


def capture(graph, group, offset, guard):
    _, rs = group
    states = [{} for _ in rs]
    hashes, streams, prefixes, clean, tails, natural = {}, {}, {}, {}, {}, {}
    for num, op in enumerate(p.operations(), offset):
        name, site, d, r, s = op
        row = rs[r]

        def step(i, num=num):
            guard(f"generation:{num}:{i}")

        step(0)
        dec, full, mlp, pulse, reader = intervene(graph, row, op, states, hashes, streams, prefixes)
        first = dec["argmax_id"]
        if not d:
            clean[r] = full
        if r == s:
            need(dec == row["first_decision"] and clean[r] == full, "clean/self vocabulary")
        if mlp is not None:
            depth = p.READ if site in ("I", "V") else d
            if r == s or site == "M":
                need(mlp == hashes[r][f"M{depth}"], "clean MLP identity")
            need(natural.setdefault((depth, r, pulse["attention"]), mlp) == mlp, "MLP path")
        if (r, first) not in tails:
            tokens, stop = continuation(graph, row, first, step)
            tails[r, first] = num, tokens, stop
        ref, tokens, stop = tails[r, first]
        if r == s:
            need(tokens == row["token_ids"] and stop == row["stop_reason"], "prior suffix")
        yield dict(
            p.condition(group, op),
            index=num,
            logits=full,
            first_decision=dec,
            token_ids=tokens,
            stop_reason=stop,
            tail_ref=ref,
            natural_mlp=mlp,
            pulse=pulse,
            reader=reader,
        )
