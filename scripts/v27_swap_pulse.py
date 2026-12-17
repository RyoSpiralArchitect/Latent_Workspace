"""One last-position pulse on the native full-prefix path; no persistent hook or KV."""

from contextlib import ExitStack

from run_v27_binding_calibration import need, sha
from v27_crossover_lens import metrics
from v27_swap_panel import DEPTHS, condition, operations, panel


def digest(tensor):
    import torch

    return sha(tensor.detach().contiguous().view(torch.uint8).cpu().numpy().tobytes())


def predict(graph, row, depth, states, donor, *, depths=DEPTHS, alternatives=None):
    """depth zero is capture-only. Exact self is run through the same intervention path."""
    import torch

    from latent_workspace.native_evaluation import tensor_batch

    q, m = row["query_ids"], row["memory_ids"]
    model = graph.model.model
    need(not graph.training and not torch.is_grad_enabled() and graph.cut == 4, "frozen native cut")
    need(
        all(graph.cut < d < len(model.layers) for d in depths)
        and (
            (depth == 0 and not states and donor is None) or (depth in depths and donor is not None)
        ),
        "probe depth",
    )
    expected = [q, m] if m else [q]
    ids, seen = [], []

    def witness(module, args, kw, out):
        actual = args[0] if args else kw["input"]
        ids.append(actual.tolist()[0])

    def patch(d):
        def call(module, args, output):
            h = output[0] if isinstance(output, tuple) else output
            need(h.ndim == 3 and h.shape[:2] == (1, len(q) + len(m)), "packed question index")
            seen.append(d)
            if not depth:
                states[d] = h[0, -1].detach().clone()
                return None
            need(
                donor.shape == h[0, -1].shape
                and donor.device == h.device
                and donor.dtype == h.dtype
                and torch.equal(h[0, -1].view(torch.uint8), states[d].view(torch.uint8)),
                "pre-pulse state",
            )
            y = h.clone()
            y[0, -1].copy_(donor)
            return (y, *output[1:]) if isinstance(output, tuple) else y

        return call

    targets = (depth,) if depth else depths
    with ExitStack() as stack:
        stack.callback(model.embed_tokens.register_forward_hook(witness, with_kwargs=True).remove)
        for d in targets:
            stack.callback(model.layers[d - 1].register_forward_hook(patch(d)).remove)
        logits = graph(**tensor_batch(q, m, next(graph.parameters()).device)).logits[0, -1].clone()
    need(seen == list(targets) and ids == expected, "observed tokens/depths")
    return metrics(logits, alternatives or panel.base.ALTERNATIVES), digest(logits)


def continuation(graph, row, first, guard):
    from latent_workspace.native_evaluation import generate

    policy = panel.base.POLICY
    if first == policy["eos"]:
        return [first], "eos"
    ans = generate(
        graph,
        row["query_ids"] + [first],
        row["memory_ids"],
        guard=lambda phase: guard(1 + int(phase.split(":")[1])),
        **(policy | {"cap": policy["cap"] - 1}),
    )
    return [first, *ans["token_ids"]], ans["stop_reason"]


def capture(graph, group, offset, guard):
    _, rows = group
    states = [{} for r in rows]
    tails = {}
    hashes = {}
    clean = {}
    for num, op in enumerate(operations(), offset):
        name, d, r, s = op
        row = rows[r]

        def step(i, num=num):
            guard(f"generation:{num}:{i}")

        step(0)
        dec, full = predict(graph, row, d, states[r], states[s][d] if d else None)
        first = dec["argmax_id"]
        if not d:
            hashes[r] = {str(k): digest(t) for k, t in states[r].items()}
            need(dec == row["first_decision"], "prior first decision")
            clean[r] = full
        if name == "self":
            need(full == clean[r] and dec == row["first_decision"], "self full vocabulary")
        if (r, first) not in tails:
            tokens, stop = continuation(graph, row, first, step)
            tails[r, first] = (num, tokens, stop)
        ref, tokens, stop = tails[r, first]

        if name in ("clean", "self"):
            need(tokens == row["token_ids"] and stop == row["stop_reason"], "prior answer")
        lineage = (
            {"states": hashes[r]}
            if not d
            else {"before": hashes[r][str(d)], "inserted": hashes[s][str(d)]}
        )
        yield dict(
            condition(group, op),
            index=num,
            logits=full,
            first_decision=dec,
            token_ids=tokens,
            stop_reason=stop,
            tail_ref=ref,
            **lineage,
        )
