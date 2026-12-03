"""Bounded read-only V27 development assay; actual model loading is the sealed runner's job."""

from __future__ import annotations

from collections import Counter
from contextlib import ExitStack
from pathlib import Path
from statistics import mean

from latent_workspace import execution as ex
from latent_workspace import native_evaluation as ev

ROOT = Path(__file__).resolve().parents[1]
PLAN = "configs/v27/mech_01.json"
PHASE_A = "configs/v26/DEPTH_SWEEP_01.json"
LATENT = ("right_yes", "right_no", "wrong_yeslike", "wrong_nolike", "neutral", "empty")
PAIRS = (
    ("right_yes", "right_no"),
    ("right_no", "right_yes"),
    ("right_yes", "wrong_yeslike"),
    ("wrong_yeslike", "right_yes"),
    ("right_no", "wrong_nolike"),
    ("wrong_nolike", "right_no"),
)


def build_inputs(tok, family, plan, rendering):
    """Use native V26 instructions; no teacher, truncation or alternative answer tokens."""
    f = family
    target = f["b"] if f["test_b"] else f["a"]
    question = f"In record {f['record']}, is {target} assigned the {f['x']}?"
    passages = {}
    for rel, tag in ((True, "right"), (False, "wrong")):
        n = f["record"] if rel else f["other_record"]
        for truth in (True, False):
            x, y = (f["x"], f["y"]) if truth != f["test_b"] else (f["y"], f["x"])
            key = tag + ("_yes" if truth else "_no") + ("" if rel else "like")
            passages[key] = (
                f"Record {n}: {f['a']} is assigned the {x}; {f['b']} is assigned the {y}."
            )
    passages["neutral"] = plan["neutral_passage"]
    latent_q = ev.encode_chat(tok, rendering["boolq_latent"].format(question=question))
    conditions = {
        key: dict(
            prompt=latent_q,
            memory=list(
                tok.encode(rendering["memory"].format(passage=text), add_special_tokens=False)
            ),
        )
        for key, text in passages.items()
    }
    conditions["empty"] = dict(prompt=latent_q, memory=[])
    for yn in ("yes", "no"):
        prompt = ev.encode_chat(
            tok,
            rendering["boolq_inline"].format(question=question, passage=passages[f"right_{yn}"]),
        )
        conditions[f"inline_{yn}"] = dict(prompt=prompt, memory=[])
    ex.require(
        len({len(conditions[k]["memory"]) for k in LATENT[:4]}) == 1,
        "Matched packed lengths; never pad or truncate to repair",
    )
    ex.require(
        len({tuple(conditions[k]["memory"]) for k in LATENT[:4]}) == 4,
        "Four different factual/relevance token contexts",
    )
    ex.require(
        all(
            0 < len(r["prompt"]) <= plan["query_token_cap"]
            and len(r["memory"]) <= plan["memory_token_cap"]
            for r in conditions.values()
        ),
        "Input bounds",
    )
    ex.require(
        all(conditions[k]["prompt"] == latent_q for k in LATENT), "One identical tokenized question"
    )
    return dict(id=f["id"], question=question, passages=passages, conditions=conditions)


def layout(graph):
    # Deliberately local to this Mistral pilot; don't assume another host's normalizer/blocks.
    ex.require(
        graph.host.cuts.describe_boundary(graph.cut).binding_kind == "mistral",
        "Mistral residual adapter",
    )
    return graph.model.model.layers, graph.model.model.norm, graph.host.head


def patch_boundaries(cut, count):
    """1-based count of completed blocks, all post-join, including terminal positive control."""
    return sorted({cut + 1, (cut + count + 1) // 2, count - 1, count} - {cut})


def block_hidden(out):
    return out[0] if isinstance(out, (tuple, list)) else out


def replace_last(out, donor):
    h = block_hidden(out)
    ex.require(
        h.ndim == 3
        and h.shape[0] == 1
        and h[0, -1].shape == donor.shape
        and donor.device == h.device
        and donor.dtype == h.dtype,
        "One native compatible residual",
    )
    patched = h.clone()
    patched[0, -1] = donor
    if isinstance(out, tuple):
        return (patched, *out[1:])
    if isinstance(out, list):
        return [patched, *out[1:]]
    return patched


def native(graph, condition, *, trace=False, patch=None):
    """Interchange the last question token only; all earlier hidden states stay native."""
    import torch

    ex.require(not graph.training and not torch.is_grad_enabled(), "Read-only eval/no-grad")
    ex.require(not (trace and patch is not None), "Separate capture and intervention")
    layers, _, _ = layout(graph)
    collected = {}
    with ExitStack() as stack:

        def bind(hook):
            stack.callback(hook.remove)

        def save(site, h):
            ex.require(
                site not in collected and h.ndim == 3 and h.shape[0] == 1,
                "One invocation per post-join layer",
            )
            collected[site] = h[0, -1].detach().clone()

        if trace:
            bind(
                layers[graph.cut].register_forward_pre_hook(
                    lambda _, args, kw: save(graph.cut, args[0] if args else kw["hidden_states"]),
                    with_kwargs=True,
                )
            )
            for j in range(graph.cut, len(layers)):
                bind(
                    layers[j].register_forward_hook(
                        lambda _, __, out, s=j + 1: save(s, block_hidden(out))
                    )
                )
        if patch is not None:
            j, donor = patch
            ex.require(graph.cut < j <= len(layers), "Post-join patch")
            bind(layers[j - 1].register_forward_hook(lambda _, __, out: replace_last(out, donor)))
        batch = ev.tensor_batch(
            condition["prompt"], condition["memory"], graph.host.head.weight.device
        )
        logits = graph(**batch).logits[0, -1].detach().clone()
    if trace:
        ex.require(
            set(collected) == set(range(graph.cut, len(layers) + 1)), "Complete residual trace"
        )
    ex.require(bool(torch.isfinite(logits).all()), "Finite native endpoint")
    return logits, collected


def score(logits, candidates):
    no, yes = (float(logits[candidates[k]].float()) for k in ("no", "yes"))
    return {"yes": yes, "no": no, "margin": yes - no, "predicted_yes": yes > no}


def measure(graph, row, candidates, guard):
    import torch

    from latent_workspace.native_causality import tensor_digest

    cells = row["conditions"]
    logits, states, observed = {}, {}, {}
    layers, norm, head = layout(graph)
    boundaries = patch_boundaries(graph.cut, len(layers))
    for k in LATENT + ("inline_yes", "inline_no"):
        guard(f"v27_mech:{row['id']}:{k}")
        raw, _ = native(graph, cells[k])
        logits[k] = raw
        observed[k] = {**score(raw, candidates), "logits_sha256": tensor_digest(raw)}
        if k not in LATENT:
            continue
        again, states[k] = native(graph, cells[k], trace=True)
        ex.require(torch.equal(raw, again), "Read-only trace changes native logits")
        # A descriptive logit lens: same final norm/head, different GEMM shape than native decode.
        z = torch.stack(list(states[k].values()))
        projected = head(norm(z))[:, [candidates["no"], candidates["yes"]]].float().cpu()
        ex.require(torch.isfinite(projected).all().item(), "Finite lens")
        observed[k]["lens"] = {
            str(j): float(yes - no) for j, (no, yes) in zip(states[k], projected, strict=True)
        }
        observed[k]["terminal_lens_minus_native_margin"] = (
            observed[k]["lens"][str(len(layers))] - observed[k]["margin"]
        )
    # All nonempty latent queries are encoded independently until the join.
    for k in LATENT[:5]:
        ex.require(
            torch.equal(states[k][graph.cut], states["right_yes"][graph.cut]),
            "Common pre-reader query at cut",
        )
    pairs = []
    self_count = 0
    for j in boundaries:
        guard(f"v27_mech:{row['id']}:patch:{j}")
        for k in LATENT[:4]:
            unchanged, _ = native(graph, cells[k], patch=(j, states[k][j]))
            ex.require(torch.equal(unchanged, logits[k]), "Self-patch altered full logits")
            self_count += 1
        for donor, recipient in PAIRS:
            a, b = cells[donor], cells[recipient]
            ex.require(
                a["prompt"] == b["prompt"] and len(a["memory"]) == len(b["memory"]),
                "Equal actual token prefix and packed positions",
            )
            changed, _ = native(graph, b, patch=(j, states[donor][j]))
            if j == len(layers):
                ex.require(
                    torch.equal(changed, logits[donor]),
                    "Terminal positive control must recover full donor logits exactly",
                )
            s = score(changed, candidates)
            pairs.append(
                dict(
                    boundary=j,
                    donor=donor,
                    recipient=recipient,
                    patched_logits_sha256=tensor_digest(changed),
                    margin=s["margin"],
                    shift=s["margin"] - observed[recipient]["margin"],
                    donor_minus_recipient=observed[donor]["margin"] - observed[recipient]["margin"],
                )
            )
    return dict(
        id=row["id"],
        cut=graph.cut,
        observed=observed,
        patches=pairs,
        exact_self_patches=self_count,
        exact_terminal_patches=len(PAIRS),
        exact_trace_identities=len(LATENT),
        prejoin_nonempty_query_exact=True,
        native_forwards=len(LATENT) + len(cells) + self_count + len(pairs),
    )


def summarize(rows):
    """Count families as units; routes and layers are not independent replicates."""
    stats = {}
    for cut in sorted({r["cut"] for r in rows}):
        group = [r for r in rows if r["cut"] == cut]
        independent_ids = {r["id"] for r in group}
        ex.require(len(group) == len(independent_ids) > 0, "Distinct families within cut")

        def take(a, b):
            return mean(r["observed"][a]["margin"] - r["observed"][b]["margin"] for r in group)

        def tracks(yes, no):
            return sum(
                r["observed"][yes]["predicted_yes"] and not r["observed"][no]["predicted_yes"]
                for r in group
            )

        jset = sorted({p["boundary"] for r in group for p in r["patches"]})
        effects = {}
        for j in jset:

            def shift(row, pair):
                matches = [
                    p["shift"]
                    for p in row["patches"]
                    if (p["donor"], p["recipient"]) == pair and p["boundary"] == j
                ]
                ex.require(len(matches) == 1, "Exact family patch panel")
                return matches[0]

            effects[str(j)] = {
                "signed_fact_transfer_mean": mean(
                    (shift(r, PAIRS[0]) - shift(r, PAIRS[1])) / 2 for r in group
                ),
                "yeslike_relevance_transfer_mean": mean(shift(r, PAIRS[2]) for r in group),
                "nolike_relevance_transfer_mean": mean(shift(r, PAIRS[4]) for r in group),
            }
        stats[str(cut)] = dict(
            families=len(group),
            paired_fact_correct=tracks("right_yes", "right_no"),
            paired_inline_correct=tracks("inline_yes", "inline_no"),
            factual_margin_separation=take("right_yes", "right_no"),
            wrong_record_margin_separation=take("wrong_yeslike", "wrong_nolike"),
            neutral_minus_empty_margin=take("neutral", "empty"),
            patches=effects,
        )
    return stats


def paired(raw):
    """Offline after the enclosing dispatcher verifies its three complete role manifests."""
    plan = ex.read(ROOT / PLAN)
    ids = [r["id"] for r in plan["families"]]
    roots = {k: Path(raw) / k / "mech" for k in plan["roles"]}
    sums = {k: ex.read(v / "MECHANISM.json") for k, v in roots.items()}
    ex.require(
        len(
            {ex.digest(p / "INPUTS.json") for p in roots.values()}
            | {s["input_sha256"] for s in sums.values()}
        )
        == 1,
        "One identical complete input bank",
    )
    loaded = {}
    for role, r in roots.items():
        loaded[role] = {}
        s = sums[role]
        ex.require(s["role"] == role and s["cuts"] == plan["roles"][role], "Matched role")
        for c in s["cuts"]:
            for f in ids:
                u = ex.read(r / f"cut{c}_{f}.json")
                ex.require(
                    u["cut"] == c
                    and u["id"] == f
                    and u["exact_self_patches"] == 16
                    and u["exact_terminal_patches"] == 6
                    and u["exact_trace_identities"] == 6
                    and u["prejoin_nonempty_query_exact"],
                    "Verified matched interventions",
                )
                loaded[role][c, f] = u
        ex.require(
            summarize(list(loaded[role].values())) == s["descriptive_by_cut"],
            "Replay measured role",
        )
    result = {}
    for arm in ("arm_A", "arm_B"):
        c = plan["roles"][arm][0]
        by_family = {}
        for f in ids:
            a, b = (loaded[k][c, f] for k in ("base", arm))

            def features(row):
                v = row["observed"]
                ds = {}
                for k1, k2, key in [
                    ("right_yes", "right_no", "fact"),
                    ("wrong_yeslike", "wrong_nolike", "lure"),
                ]:
                    ds[key + "_native"] = v[k1]["margin"] - v[k2]["margin"]
                    for j in range(c, 33):
                        ds[f"{key}_lens_L{j}"] = v[k1]["lens"][str(j)] - v[k2]["lens"][str(j)]
                ds["inline_fact_native"] = v["inline_yes"]["margin"] - v["inline_no"]["margin"]
                ds["neutral_minus_empty_native"] = v["neutral"]["margin"] - v["empty"]["margin"]
                for patch in row["patches"]:
                    ds[f"patch_L{patch['boundary']}_{patch['donor']}_to_{patch['recipient']}"] = (
                        patch["shift"]
                    )
                return ds

            oa, tb = features(a), features(b)
            by_family[f] = {k: tb[k] - x for k, x in oa.items()}
        result[arm] = dict(
            own_cut=c,
            families=len(ids),
            paired_FT_minus_base=by_family,
            mean_paired_FT_minus_base={
                k: mean(by_family[f][k] for f in ids) for k in by_family[ids[0]]
            },
        )
    return {"scope": "paired synthetic development; no winner or new gate", "arms": result}


def run(graph, tokenizer, guard, output: Path, role: str):
    import torch

    from latent_workspace.native_memory import NativeMemoryCausalLM

    plan = ex.read(ROOT / PLAN)
    ex.require(
        role in plan["roles"] and not graph.training and not torch.is_grad_enabled(),
        "Read-only matched role",
    )
    cuts = plan["roles"][role]
    ex.require(
        cuts == {"base": [4, 8], "arm_A": [4], "arm_B": [8]}[role]
        and (role == "base" or graph.cut == cuts[0]),
        "Restored native cut identity",
    )
    ex.require(len(list(output.iterdir())) == 0, "New exclusive mech output")
    render = ex.read(ROOT / PHASE_A)["rendering"]
    candidates = plan["candidate_tokens"]
    for k in ["no", "yes"]:
        ex.require(
            tokenizer.encode(" " + k, add_special_tokens=False) == [candidates[k]],
            "Native answer token",
        )
    families = plan["families"]
    ex.require(
        len(families) == len({r["id"] for r in families}) == 8
        and sum(f["test_b"] for f in families) == 4,
        "Fixed balanced families",
    )
    rows = [build_inputs(tokenizer, f, plan, render) for f in families]
    ex.write_new(output / "INPUTS.json", rows)
    result = []
    for c in cuts:
        # Newly constructed wrapper defaults to train mode; use eval without modifying parameters.
        g = graph if graph.cut == c else NativeMemoryCausalLM(graph.model, cut=c).eval()
        ex.require(
            g.model is graph.model and g.host.layer_count == 32, "Shared 32-block native host"
        )
        for row in rows:
            obs = measure(g, row, candidates, guard)
            ex.write_new(output / f"cut{c}_{row['id']}.json", obs)
            result.append(obs)
    totals = Counter()
    for row in result:
        totals.update(
            {
                k: row[k]
                for k in (
                    "native_forwards",
                    "exact_self_patches",
                    "exact_terminal_patches",
                    "exact_trace_identities",
                )
            }
        )
    ex.require(totals["native_forwards"] == 54 * 8 * len(cuts), "Finite forward census")
    out = dict(
        role=role,
        input_sha256=ex.digest(output / "INPUTS.json"),
        families=len(rows),
        cuts=cuts,
        new_sequences=0,
        native_weight_updates=0,
        **totals,
        descriptive_by_cut=summarize(result),
    )
    ex.write_new(output / "MECHANISM.json", out)
    return out
