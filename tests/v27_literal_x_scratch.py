"""Scratch-only V27 continuity proof. Literal X rows, synthetic legacy prefixes.

This is an executable integration test. No pretrained model, device selection, corpus,
7B teacher, or production checkpoint API is exposed. No quality statistic is defined.
"""

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / n) for n in ("src", "scripts", "tests")]


def proof(root, tokenizer, out, *, material="x1"):
    import test_distillation_owner as base
    import torch
    import v27_ft_bridge as bridge
    from transformers import MistralConfig, MistralForCausalLM

    from latent_workspace import binding_objective as bo
    from latent_workspace.execution import require
    from latent_workspace.native_owner import NativeFullUpdateOwner, NativeOptimizerConfig
    from latent_workspace.optimizer_state import tree_hash

    torch.set_num_threads(2)
    torch.set_num_interop_threads(1)
    torch.use_deterministic_algorithms(True)
    torch.backends.mkldnn.enabled = False

    def host(layers, dtype):
        torch.manual_seed(47)
        cfg = MistralConfig(
            vocab_size=32768,
            hidden_size=16,
            intermediate_size=32,
            num_hidden_layers=layers,
            max_position_embeddings=128,
            num_attention_heads=4,
            num_key_value_heads=2,
            attention_dropout=0.0,
            pad_token_id=0,
            sliding_window=None,
            use_cache=False,
        )
        cfg._attn_implementation = "eager"
        return MistralForCausalLM(cfg).to(device="cpu", dtype=dtype).eval()

    groups = bridge.training_bank(material).verify(tokenizer)
    palette = bridge.PaletteBook(tokenizer, material)
    ids = bridge.alternatives(groups)
    prefixes = [base.declared((base.WINDOW, base.OTHER)[i % 2]) for i in range(32)]
    pair = bridge.bind(prefixes, groups)

    def fresh(route, saved=None):
        with patch.object(base, "host", host), patch.object(base, "VOCAB", 32768):
            stub = base.setup(root, layers=6, cut=4, dtype=torch.bfloat16)
        x = pair[route]
        contract = stub.contract | dict(objective=bo.objective(stub.contract["objective"], x))
        options = dict(
            config=NativeOptimizerConfig(), preservation=stub.P, distillation=stub.D, binding=x
        )
        if saved is None:
            return NativeFullUpdateOwner(stub.owner.graph, run_contract=contract, **options)
        payload, receipt = saved
        return NativeFullUpdateOwner.restore(
            stub.owner.graph,
            payload,
            expected_run_contract=contract,
            expected_state_sha256=receipt,
            **options,
        )

    def update(s, meter=True):
        book = []
        rows, step = bridge.step(
            s,
            base.ROWS,
            book.append,
            observe_ids=ids if meter else None,
            book=palette if meter else None,
        )
        require(
            len(book) == 2 * len(rows) + 3
            and step["binding_tokens_seen"] == s.completed_steps * 16,
            "All rows",
        )
        require(
            all(
                (r["ce_denominator"], r["preservation_denominator"], r["distillation_denominator"])
                == (6, 3, 9 if s.completed_steps % 2 else 7)
                for r in rows
            ),
            "Fixture denominators",
        )
        xs = rows[-8:]
        require(
            len(xs) == 8
            and all(
                r["role"] == "binding"
                and r["binding_route"] == s.binding.route
                and r["tokens"] == 2
                and ("word_cost" in r) == meter
                for r in xs
            ),
            "Complete X",
        )
        for r in xs:
            if meter:
                c = r["word_cost"]
                d = c["palette"]
                require(
                    len(d["logits"]) == 8
                    and abs(
                        r["word_nll"]
                        - sum(
                            d[k] for k in ("case", "choice", "rest_of_palette", "outside_palette")
                        )
                    )
                    < 1e-5,
                    "Eight-token fixture",
                )
                require(
                    abs(r["word_nll"] - sum(c[k] for k in ("case", "choice", "outside"))) < 1e-5,
                    "Word factorization",
                )
        core = [{k: v for k, v in r.items() if k != "word_cost"} for r in rows]
        return dict(
            step=s.completed_steps,
            steps_hash=tree_hash(step),
            rows_hash=tree_hash(core),
            cost_hash=tree_hash([r["word_cost"] for r in xs]) if meter else None,
            x=[r["key"] for r in xs],
            native=tree_hash(s.model.state_dict()),
            boundaries=len(book),
        )

    final = {}
    for route in bo.ROUTES:
        live = fresh(route)
        first = tree_hash(live.model.state_dict())
        steps = []
        with (out / f"{route}.jsonl").open("x") as stream:
            for i in range(32):
                if i == 16:
                    snapshot = live.payload()
                    saved = (snapshot, tree_hash(snapshot))
                event = update(live)
                if i == 16:
                    replay = fresh(route, saved)
                    other = update(replay, False)
                    require(
                        other == event | dict(cost_hash=None)
                        and tree_hash(replay.payload()) == tree_hash(live.payload()),
                        "Restart and meter-off at #17",
                    )
                stream.write(json.dumps(event, sort_keys=True) + "\n")
                stream.flush()
                steps.append(event)
        require(
            [k for e in steps for k in e["x"]] == list(ids)
            and (
                live.tokens_seen,
                live.preservation_tokens_seen,
                live.distillation_tokens_seen,
                live.binding_tokens_seen,
            )
            == (192, 96, 256, 512),
            "All literal X and fixture cursors",
        )
        final[route] = dict(
            initial=first,
            final=steps[-1]["native"],
            x=256,
            positions=512,
            updates=32,
            saved16=saved[1],
            redo17="exact_meter_off",
            fixture_old_rows=sum(map(len, prefixes)),
        )
    require(final["inline"]["initial"] == final["workspace"]["initial"], "Same initial body")
    return dict(
        status="TINY_LITERAL_X_PASSED",
        material=material,
        device="cpu",
        width=16,
        layers=6,
        cut=4,
        vocab_size=32768,
        base="random_fixture",
        legacy="synthetic",
        production_updates=0,
        arms=final,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--material", choices=("x1", "x2"), default="x1")
    a = ap.parse_args()
    if os.environ.get("CUDA_VISIBLE_DEVICES") != "" or os.environ.get("LTWS_TEST_DEVICE") != "cpu":
        raise ValueError("CPU qualification only")
    if not a.out.is_absolute() or a.out.resolve() != a.out or a.out.is_relative_to(ROOT):
        raise ValueError("Use an external, new output path")
    a.out.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory() as tmp:
        summary = proof(Path(tmp), a.tokenizer, a.out, material=a.material)
    with (a.out / "FINISHED.json").open("x") as f:
        json.dump(summary, f, sort_keys=True, indent=2)
        f.write("\n")
    print(json.dumps(summary))
