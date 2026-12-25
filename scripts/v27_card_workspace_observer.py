"""Passive read of the actual first generation forward; no hook writes or extra forward."""

from run_v27_binding_calibration import need
from v27_card_name_content_panel import ALTERNATIVES, POLICY, token_hash


def observe_generation(graph, row, generate, *, journal, guard):
    import torch

    need(
        bool(row["memory_ids"]) and bool(row["query_ids"]) and graph.cut == 4,
        "cut 4 with nonempty frozen streams required",
    )
    suffix = []
    capture = {}
    calls = 0

    def hook(module, args, kwargs, result):
        nonlocal calls
        calls += 1
        need(
            not args
            and set(kwargs) == {"input_ids", "attention_mask", "memory_ids", "memory_mask"},
            "only query/memory and masks",
        )
        q = kwargs["input_ids"].tolist()
        m = kwargs["memory_ids"].tolist()
        n = len(row["query_ids"])
        need(
            len(q) == 1
            and len(q[0]) == n + calls - 1
            and q[0][:n] == row["query_ids"]
            and m == [row["memory_ids"]]
            and kwargs["attention_mask"].tolist() == [[1] * len(q[0])]
            and kwargs["memory_mask"].tolist() == [[1] * len(m[0])],
            "actual query, nonempty memory or masks differ",
        )
        if calls > 1:
            need(q[0][n:-1] == suffix, "generated prefix changed")
            suffix.append(q[0][-1])
            return
        v = result.logits[0, -1, :].detach().to(device="cpu", dtype=torch.float32)
        need(v.ndim == 1 and bool(torch.isfinite(v).all()), "finite first vocabulary vector")
        i = int(v.argmax())
        value = float(v[i])
        capture.update(
            argmax_id=i,
            argmax_logit=value,
            top_ties=int((v == value).sum()),
            vocab_size=v.numel(),
            native_dtype=str(result.logits.dtype),
            alternatives={k: float(v[j]) for k, j in ALTERNATIVES.items()},
        )
        # Returning None preserves the exact original result object.

    handle = graph.register_forward_hook(hook, with_kwargs=True)
    try:
        answer = generate(
            graph, row["query_ids"], row["memory_ids"], journal=journal, guard=guard, **POLICY
        )
    finally:
        handle.remove()
    need(
        calls == len(answer["token_ids"]) and capture["argmax_id"] == answer["token_ids"][0],
        "one forward per emitted token, independent first argmax",
    )
    need(suffix == answer["token_ids"][:-1], "prefix lineage")
    return (
        answer,
        capture,
        dict(
            cut=4,
            nonempty_memory_forwards=calls,
            first_query_sha256=token_hash(row["query_ids"]),
            memory_sha256=token_hash(row["memory_ids"]),
            query_tokens=len(row["query_ids"]),
            memory_tokens=len(row["memory_ids"]),
        ),
    )
