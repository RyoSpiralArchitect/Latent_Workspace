"""Last prompt position only, native residual adds. Never edit a memory or earlier token."""

from contextlib import ExitStack

import v27_write_panel as p
from run_v27_binding_calibration import need
from v27_crossover_lens import metrics
from v27_swap_pulse import continuation, digest


def predict(
    graph, row, site, d, clean, donor, *, residuals=p.RESIDUALS, blocks=p.BLOCKS, alternatives=None
):
    import torch

    from latent_workspace.native_evaluation import tensor_batch

    model = graph.model.model
    q, m = row["query_ids"], row["memory_ids"]
    need(not graph.training and not torch.is_grad_enabled() and graph.cut == 4, "native frozen cut")
    need(
        all(4 < i <= len(model.layers) for i in residuals)
        and all(i - 1 in residuals and i in residuals for i in blocks)
        and (
            (site == "clean" and d == 0 and not clean and donor is None)
            or (
                donor is not None
                and ((site == "R" and d in residuals) or (site in p.WRITES and d in blocks))
            )
        ),
        "write site",
    )
    seen, ids, live = [], [], {}
    incoming_m = None

    def witness(module, args, kw, out):
        ids.append((args[0] if args else kw["input"]).tolist()[0])

    def same(x, y):
        return (
            x.shape == y.shape
            and x.dtype == y.dtype
            and x.device == y.device
            and torch.equal(x.contiguous().view(torch.uint8), y.contiguous().view(torch.uint8))
        )

    def intercept(key):
        def hook(module, args, output):
            nonlocal incoming_m
            role, i = key[0], int(key[1:])
            h = output[0] if isinstance(output, tuple) else output
            need(
                h.ndim == 3 and h.shape[:2] == (1, len(q) + len(m)), "packed final prompt position"
            )
            seen.append(key)
            v = h[0, -1]
            if site == "clean":
                clean[key] = v.detach().clone()
                return None
            if site == "R" or role == "A" or (role == "M" and site == "M"):
                need(same(v, clean[key]), "pre-pulse vector")
            if site != "R" and role == "R":
                want = (clean[f"R{i - 1}"] + live["A"]) + live["M"]
                need(same(v, want), "native write composition")
                return None
            if role == "M":
                incoming_m = digest(v)
            source = (
                donor
                if site == "R"
                or (role == "A" and site != "M")
                or (role == "M" and site in ("M", "AM"))
                else clean
                if role == "M" and site == "AC"
                else None
            )
            if source is None:
                live[role] = v.detach().clone()
                return None
            w = source[key]
            need(
                w.shape == v.shape and w.device == v.device and w.dtype == v.dtype, "donor contract"
            )
            y = h.clone()
            y[0, -1].copy_(w)
            live[role] = w
            return (y, *output[1:]) if isinstance(output, tuple) else y

        return hook

    targets = {}
    for i in residuals if not d else [d]:
        layer = model.layers[i - 1]
        if i in blocks and site != "R":
            targets[f"A{i}"] = layer.self_attn
            targets[f"M{i}"] = layer.mlp
        targets[f"R{i}"] = layer
    with ExitStack() as stack:
        stack.callback(model.embed_tokens.register_forward_hook(witness, with_kwargs=True).remove)
        for key, sub in targets.items():
            stack.callback(sub.register_forward_hook(intercept(key)).remove)
        logits = graph(**tensor_batch(q, m, next(graph.parameters()).device)).logits[0, -1].clone()
    need(seen == list(targets) and ids == ([q, m] if m else [q]), "observed pulse path")
    if not d:
        for i in blocks:
            need(
                same(clean[f"R{i}"], (clean[f"R{i - 1}"] + clean[f"A{i}"]) + clean[f"M{i}"]),
                "native clean composition",
            )
    return metrics(logits, alternatives or p.panel.base.ALTERNATIVES), digest(logits), incoming_m


def receipt(site, d, r, s, states):
    """For A, the recipient MLP is recomputed; AC clamps that MLP back to clean."""
    if not d:
        return dict(states=states[r])
    if site == "R":
        return dict(before=states[r][f"R{d}"], inserted=states[s][f"R{d}"])
    return dict(
        incoming=states[r][f"R{d - 1}"],
        attention=states[r if site == "M" else s][f"A{d}"],
        mlp="recomputed" if site == "A" else states[r if site == "AC" else s][f"M{d}"],
    )


def capture(graph, group, offset, guard):
    _, rows = group
    states = [{} for row in rows]
    hashes, clean, tails, natural = {}, {}, {}, {}
    for num, op in enumerate(p.operations(), offset):
        name, site, d, r, s = op
        row = rows[r]

        def step(i, num=num):
            guard(f"generation:{num}:{i}")

        step(0)
        dec, full, mlp = predict(graph, row, site, d, states[r], states[s] if d else None)
        first = dec["argmax_id"]
        if not d:
            hashes[r] = {k: digest(t) for k, t in states[r].items()}
            need(dec == row["first_decision"], "prior first decision")
            clean[r] = full
        if site in p.WRITES:
            if r == s or site == "M":
                need(mlp == hashes[r][f"M{d}"], "recipient MLP drift")
            if site != "M":
                need(natural.setdefault((d, r, s), mlp) == mlp, "non-repeated MLP input path")
        if name == "self":
            need(full == clean[r] and dec == row["first_decision"], "self full vocabulary")
        if (r, first) not in tails:
            tokens, stop = continuation(graph, row, first, step)
            tails[r, first] = (num, tokens, stop)
        ref, tokens, stop = tails[r, first]
        if r == s:
            need(tokens == row["token_ids"] and stop == row["stop_reason"], "prior answer")
        yield dict(
            p.condition(group, op),
            index=num,
            logits=full,
            first_decision=dec,
            token_ids=tokens,
            stop_reason=stop,
            tail_ref=ref,
            natural_mlp=mlp,
            pulse=receipt(site, d, r, s, hashes),
        )
