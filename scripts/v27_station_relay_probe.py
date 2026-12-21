"""Reciprocal aligned state exchanges on the first decision of native Workspace."""

import math
from contextlib import ExitStack

from run_v27_binding_calibration import need, sha
from v27_swap_pulse import digest

DEPTHS = (4, 12, 16, 20, 24, 28)
IDS = {
    "tree": 5486,
    "Tree": 15421,
    "stone": 8021,
    "Stone": 12543,
    "fish": 8774,
    "Fish": 23552,
    "moon": 12143,
    "Moon": 15397,
    "The": 1183,
    "eos": 2,
    ".": 29491,
}
SITE = {
    "self": (0, 70),
    "memory": (0, 41),
    "query": (41, 70),
    "end": (69, 70),
    "ask_end": (69, 70),
    "ask_rest": (41, 69),
    "service": (0, 26),
    "facts": (26, 41),
}


def operations():
    for r in range(4):
        yield "clean", 0, r, r
    for d in DEPTHS:
        for name in SITE:
            if d != 4 and name in ("facts", "service"):
                continue
            for r in range(4):
                yield name, d, r, r if name == "self" else r ^ (1 if name.startswith("ask") else 2)


def scores(v):
    import numpy as np

    a = v.detach().float().cpu().numpy().astype("<f4", copy=False)
    need(a.shape == (32768,) and np.isfinite(a).all(), "unrestricted finite vocabulary")
    k = int(a.argmax())
    n = float(a[k])
    return dict(
        top=k,
        max=n,
        ties=int((a == a[k]).sum()),
        sha256=sha(a.tobytes()),
        z=n + math.log(float(np.exp(a.astype("f8") - n).sum())),
        logits={s: float(a[i]) for s, i in IDS.items()},
    )


def same(x, y):
    import torch

    return (
        x.shape == y.shape
        and x.dtype == y.dtype
        and x.device == y.device
        and torch.equal(x.contiguous().view(torch.uint8), y.contiguous().view(torch.uint8))
    )


def replace(h, clean, other, site):
    need(
        same(h, clean)
        and h.shape == other.shape
        and other.dtype == h.dtype
        and h.shape[:2] == (1, 70),
        "unchanged recipient",
    )
    i, j = SITE[site]
    y = h.clone()
    y[:, i:j].copy_(other[:, i:j])
    need(
        same(y[:, :i], h[:, :i]) and same(y[:, i:j], other[:, i:j]) and same(y[:, j:], h[:, j:]),
        "one interval",
    )
    return y


def state_ids(h):
    return {name: digest(h[:, i:j]) for name, (i, j) in SITE.items()}


def first(graph, row, d, site, own, other):
    import torch

    from latent_workspace.native_evaluation import tensor_batch

    q, m = row["query_ids"], row["memory_ids"]
    model = graph.model.model
    need(
        not graph.training
        and not torch.is_grad_enabled()
        and graph.cut == 4
        and len(model.layers) == 32
        and (len(q), len(m)) == (29, 41),
        "frozen native route",
    )
    seen, embeds, lens, trace = [], [], {}, {}

    def witness(mod, args, kw, out):
        embeds.append((args[0] if args else kw["input"])[0].tolist())
        if not d and len(embeds) == 1:
            lens[0] = out.detach().clone()

    def early(depth):
        def snapshot(mod, args, out):
            h = out[0] if isinstance(out, (tuple, list)) else out
            if len(embeds) == 1:
                lens[depth] = h.detach().clone()

        return snapshot

    def observe(depth):
        def hook(mod, args):
            need(len(args) == 1 and args[0].shape[:2] == (1, 70), "packed boundary")
            h = args[0]
            seen.append(depth)
            if d:
                out = replace(h, own[d], other[d], site)
                trace["after"] = digest(out)
                return (out,)
            if depth in DEPTHS:
                own[depth] = h.detach().clone()
            if depth == 4:
                need(same(lens[4], h[:, 41:]), "packed question")
            lens[depth] = h.detach().clone()

        return hook

    points = (d,) if d else tuple(range(4, 33))
    with ExitStack() as stack:
        stack.callback(model.embed_tokens.register_forward_hook(witness, with_kwargs=True).remove)
        if not d:
            for i in range(4):
                stack.callback(model.layers[i].register_forward_hook(early(i + 1)).remove)
        for dep in points:
            mod = model.norm if dep == 32 else model.layers[dep]
            stack.callback(mod.register_forward_pre_hook(observe(dep)).remove)
        vec = graph(**tensor_batch(q, m, next(graph.parameters()).device)).logits[0, -1].clone()
    need(embeds == [q, m] and seen == list(points), "actual token and hook path")
    result = scores(vec)
    if not d:
        need(
            not other and list(own) == list(DEPTHS) and list(lens) == list(range(33)),
            "complete passive coverage",
        )
        trace["states"] = {str(k): state_ids(v) for k, v in own.items()}
        trace["lens"] = []
        for layer in range(33):
            h = model.norm(lens.pop(layer))
            z = graph.host.head(h[:, -29:].contiguous())[0, -1]
            trace["lens"].append(scores(z))
            if layer == 32:
                need(same(z, vec), "exact final lens parity")
    return result, trace


def suffix(graph, row, initial, step):
    from v27_swap_pulse import continuation

    observed = []

    def hook(mod, args, kw, out):
        q = row["query_ids"] + [initial] + [x["top"] for x in observed]
        need(
            not args
            and kw["input_ids"].tolist() == [q]
            and kw["memory_ids"].tolist() == [row["memory_ids"]],
            "clean continuation",
        )
        observed.append(scores(out.logits[0, -1]))

    h = graph.register_forward_hook(hook, with_kwargs=True)
    try:
        ids, stop = continuation(graph, row, initial, step)
    finally:
        h.remove()
    need(ids == [initial] + [x["top"] for x in observed], "every tail decision")
    return ids, stop, observed


def parity(name, d, r, meta, clean, paired):
    """Complementary slices produce the same packed hidden state in the reverse arm."""
    after, vec = meta["after"], meta["decision"]

    def check(a, b):
        need(after == a and vec == b, "exact complementary hybrid")

    if name == "self" or (d == 4 and name in ("query", "end")):
        check(clean[r]["states"][str(d)]["self"], clean[r]["decision"])
    if d == 4 and name == "memory":
        check(clean[r ^ 2]["states"][str(d)]["self"], clean[r ^ 2]["decision"])
    if name in ("query", "ask_rest", "facts"):
        prev = {"query": "memory", "ask_rest": "ask_end", "facts": "service"}[name]
        check(*paired[prev, d, r ^ (1 if name == "ask_rest" else 2)])
    paired[name, d, r] = after, vec


def capture(graph, group, offset, guard):
    route, rows = group
    need(route == "workspace" and len(rows) == 4, "route and square")
    states = [{} for _ in rows]
    tails, clean, paired = {}, {}, {}
    for n, (name, d, r, j) in enumerate(operations(), offset):

        def step(i, n=n):
            guard(f"generation:{n}:{i}")

        step(0)
        x = rows[r]
        result, trace = first(graph, x, d, name, states[r], states[j] if d else None)
        rec = dict(
            index=n,
            kind=name,
            depth=d,
            recipient=x["key"],
            donor=rows[j]["key"],
            route=route,
            decision=result,
            **trace,
        )
        if d:
            parity(name, d, r, rec, clean, paired)
        else:
            need(result["sha256"] == x["expected"], "prior vector")
            clean[r] = rec
            if r % 2:
                for k in DEPTHS:
                    need(
                        same(states[r][k][:, :41], states[r ^ 1][k][:, :41]),
                        "question-independent memory",
                    )
            if r >= 2:
                need(
                    same(states[r][4][:, 41:], states[r ^ 2][4][:, 41:]), "independent cut question"
                )

        k = (r, result["top"])
        if k not in tails:
            tokens, stop, continuation = suffix(graph, x, k[1], step)
            tails[k] = (n, tokens, stop)
            rec["tail"] = continuation
        ref, seq, stop = tails[k]
        if not d:
            need(seq == x["token_ids"] and stop == x["stop_reason"], "prior reply")
        yield dict(rec, tail_ref=ref, token_ids=seq, stop_reason=stop)
