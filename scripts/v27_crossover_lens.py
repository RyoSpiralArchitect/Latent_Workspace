"""Passive captures on the actual native graph; logit lenses run only after removing hooks."""

import hashlib

from run_v27_binding_calibration import need


def metrics(v, alternatives):
    import torch

    a = v.detach().to(device="cpu", dtype=torch.float32)
    need(a.ndim == 1 and bool(torch.isfinite(a).all()), "finite full vocabulary")
    i = int(a.argmax())
    return dict(
        argmax_id=i,
        argmax_logit=float(a[i]),
        top_ties=int((a == a[i]).sum()),
        vocab_size=a.numel(),
        native_dtype=str(v.dtype),
        alternatives={name: float(a[j]) for name, j in alternatives.items()},
    )


def trace(graph, query, memory, alternatives, expected, *, guard=lambda phase: None):
    import torch

    from latent_workspace.native_evaluation import tensor_batch

    dec = graph.model.model
    count = len(dec.layers)
    cut = graph.cut
    n, m = len(query), len(memory)
    need(n > 0 and 0 < cut < count and not graph.training, "inference native cut")

    def seq(branch, depths):
        return [
            (d, branch, {"query": n, "memory": m, "packed": n + m, "inline": n}[branch])
            for d in depths
        ]

    events = (
        seq("query", range(cut + 1))
        + seq("memory", range(cut + 1))
        + seq("packed", range(cut + 1, count + 1))
        if m
        else seq("inline", range(count + 1))
    )
    seen = []
    captured = {}

    def hook(depth):
        def capture(module, args, kwargs, result):
            need(len(seen) < len(events), "unexpected extra hook")
            want, branch, length = events[len(seen)]
            h = result[0] if isinstance(result, (tuple, list)) else result
            need(
                want == depth and h.ndim == 3 and list(h.shape[:2]) == [1, length],
                "wrong block, branch or length",
            )
            if depth == 0:
                ids = args[0] if args else kwargs["input"]
                need(
                    ids.tolist() == [memory if branch == "memory" else query],
                    "actual embedding input",
                )
            if branch != "memory":
                need(depth not in captured, "duplicate query depth")
                captured[depth] = h.detach().clone()
            seen.append((depth, branch, length))

        return capture

    handles = []
    try:
        for d, mod in enumerate([dec.embed_tokens, *dec.layers]):
            handles.append(mod.register_forward_hook(hook(d), with_kwargs=True))
        guard("native")
        out = graph(**tensor_batch(query, memory, next(graph.parameters()).device))
    finally:
        for handle in handles:
            handle.remove()
    actual = out.logits[0, -1].detach().clone()
    del out
    need(
        seen == events and list(captured) == list(range(count + 1)),
        "complete query-only depth trace",
    )
    native = metrics(actual, alternatives)
    need(native == expected, "actual first decision differs from the historical endpoint")
    # Keep the original query-length head shape rather than replacing the GEMM with an
    # eight-row head or single-vector dot product. The final full-vocabulary parity is exact.
    curve = []
    for depth in range(count + 1):
        if depth in (0, cut, cut + 1, count):
            guard("lens:" + str(depth))
        states = dec.norm(captured.pop(depth))
        logits = graph.host.head(states[:, -n:, :].contiguous())[0, -1].detach()
        curve.append(dict(depth=depth, **metrics(logits, alternatives)))
        if depth == count:
            need(
                logits.dtype == actual.dtype
                and torch.equal(logits.view(torch.uint8), actual.view(torch.uint8)),
                "final full vocabulary differs from native",
            )
        del states, logits
    digest = hashlib.sha256(
        actual.contiguous().view(torch.uint8).cpu().numpy().tobytes()
    ).hexdigest()
    return dict(
        curve=curve,
        endpoint=native,
        final_native_bytes_sha256=digest,
        final_lens_equal_native=True,
        historical_endpoint_equal=True,
        native_forwards=1,
        events=[list(x) for x in seen],
    )
