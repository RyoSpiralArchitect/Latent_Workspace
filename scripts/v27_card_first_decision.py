"""Passive read of the actual first generation forward; no hook writes or extra forward."""

import math

from run_v27_binding_calibration import need
from v27_card_name_content_panel import ALTERNATIVES, POLICY


def observe_generation(graph, row, generate, *, journal, guard):
    import torch

    need(row["memory_ids"] == [], "base observer accepts inline only")
    capture = {}
    calls = 0

    def hook(module, args, kwargs, result):
        nonlocal calls
        calls += 1
        if calls != 1:
            return
        need(
            not args
            and "memory_ids" not in kwargs
            and kwargs["input_ids"].tolist() == [row["query_ids"]],
            "first forward not the sealed inline query",
        )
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
    return answer, capture


def validate(decision, observation, vocab):
    alt = decision["alternatives"]
    i = decision["argmax_id"]
    best = decision["argmax_logit"]
    ties = decision["top_ties"]
    need(
        decision["vocab_size"] == vocab
        and type(i) is int
        and 0 <= i < vocab
        and observation["token_ids"][0] == i
        and type(ties) is int
        and 1 <= ties <= vocab
        and decision["native_dtype"] in ("torch.bfloat16", "torch.float32")
        and set(alt) == set(ALTERNATIVES)
        and all(type(x) in (int, float) and math.isfinite(x) for x in (best, *alt.values()))
        and all(v <= best for v in alt.values()),
        "invalid first decision",
    )
    equal = [ALTERNATIVES[k] for k, v in alt.items() if v == best]
    need(
        all(k >= i for k in equal)
        and ties >= len(set([i, *equal]))
        and all(j != i or alt[k] == best for k, j in ALTERNATIVES.items()),
        "full-vocabulary tie/argmax inconsistent",
    )
