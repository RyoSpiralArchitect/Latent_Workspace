"""Exclusive cut-4 Workspace inference on the same original body; no inline dispatch."""

import argparse
import json
import os
import platform
import re
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_binding_calibration as guardrails  # noqa: E402
import v27_card_workspace_pair as default_panel  # noqa: E402
from read_v27_single_inline import ORIGINAL_SHA  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha, write_new  # noqa: E402
from v27_card_workspace_observer import observe_generation  # noqa: E402

FURNACE = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
SCIENTIFIC = FURNACE / "latent-v27-card-name-content-ws01-20261204"
CHECKOUT = FURNACE / "worktrees/latent-v27-card-name-content-ws01-20261204"


def source(commit, checkout=CHECKOUT):
    git = guardrails.git
    need(
        ROOT == checkout == Path.cwd().resolve() == Path(git("rev-parse", "--show-toplevel")),
        "isolated checkout",
    )
    need(
        re.fullmatch("[0-9a-f]{40}", commit)
        and git("rev-parse", "HEAD") == commit
        and not git("status", "--porcelain", "--untracked-files=all"),
        "expected clean immutable commit",
    )
    return git("rev-parse", "HEAD^{tree}")


def tokenizer_check(panel=default_panel):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snap = Path(snapshot_download(guardrails.REPO, revision=guardrails.REV, local_files_only=True))
    need(snap.name == guardrails.REV, "wrong snapshot")
    tok = panel.form.tokenizer(snap / "tokenizer.json")
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    need(
        sha(hf.get_chat_template().encode()) == panel.form.TEMPLATE_HASH and hf.eos_token_id == 2,
        "template and EOS",
    )
    rows = panel.verified(tok)
    for r in rows:
        q = f"{panel.INSTRUCTION}\n\nQuestion: {r['question']}"
        actual = hf.apply_chat_template(
            [{"role": "user", "content": q}],
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False,
        )
        memory = hf.encode("Record: " + r["record"], add_special_tokens=False)
        need(
            list(actual) == r["query_ids"]
            and list(memory) == r["memory_ids"]
            and len(memory) > 0
            and "Record:" not in q,
            "nonempty memory, question-only tokenizer attestation",
        )
    return snap, tok, rows


def execute(
    commit,
    preflight,
    *,
    panel=default_panel,
    checkout=CHECKOUT,
    output=SCIENTIFIC,
    planned=default_panel.PLANNED,
    terminal=default_panel.FINISHED,
):
    """Role entry points bind these constants in committed source; none are CLI overrides."""
    need(sys.flags.isolated and sys.dont_write_bytecode, "must use isolated launcher")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
        CUBLAS_WORKSPACE_CONFIG=":4096:8",
    )
    tree = source(commit, checkout)
    if preflight:
        need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "preflight must hide GPU")
        _, _, rows = tokenizer_check(panel)
        need(len(rows) == planned, "whole fixed panel required")
        print(
            json.dumps(
                dict(
                    status="TOKENIZER_ONLY_NO_MODEL",
                    workspace_token_pairs_verified=len(rows),
                    workspace_model_calls=0,
                    verified=len(rows),
                    source=commit,
                    seal_sha256=sha(panel.PLAN.read_bytes()),
                ),
                sort_keys=True,
            ),
            flush=True,
        )
        return
    out = output
    need(out.resolve() == out and out.parent.is_dir(), "exact external output")
    out.mkdir(mode=0o700, exist_ok=False)
    clock = time.monotonic()
    completed = 0
    try:
        seal = sha(panel.PLAN.read_bytes())
        write_new(
            out / "STARTED.json",
            dict(
                pid=os.getpid(),
                source_commit=commit,
                source_tree=tree,
                route=panel.ROUTE,
                cut=panel.CUT,
                inline_terminal_sha256=panel.TERM,
                workspace_inputs_sha256=panel.WORKSPACE_INPUTS,
                policy=panel.POLICY,
                input_seal_sha256=seal,
                planned=planned,
                no_retry=True,
            ),
        )
        import torch
        import transformers
        import v23_generation_cache as cache
        from transformers import AutoModelForCausalLM

        from latent_workspace.native_memory import NativeMemoryCausalLM
        from latent_workspace.optimizer_state import tree_hash

        snap, tok, rows = tokenizer_check(panel)
        need(len(rows) == planned, "whole fixed panel required")
        cfg = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
        limits = cfg["resources"]
        runtime = dict(
            python=platform.python_version(),
            torch=str(torch.__version__),
            cuda=torch.version.cuda,
            transformers=transformers.__version__,
        )
        need(runtime == cfg["expected_runtime"], "unqualified runtime")
        torch.set_num_threads(limits["cpu_threads"])
        torch.set_num_interop_threads(1)
        torch.set_float32_matmul_precision("highest")
        torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = False
        torch.backends.mkldnn.enabled = False
        with (out / "RESOURCES.jsonl").open("xb") as journal:
            first = guardrails.resource_sample(out)
            write_new(
                out / "ADMISSION.json",
                dict(
                    resources=first,
                    runtime=runtime,
                    limits=limits,
                    snapshot=guardrails.REV,
                    repository=guardrails.REPO,
                ),
            )
            need(not first["clients"], "GPU must initially have no compute clients")
            guardrails.check_floors(
                first, limits, first["uuid"], time.monotonic() - clock, admission=True
            )

            def guard(phase):
                r = guardrails.resource_sample(out)
                elapsed = time.monotonic() - clock
                journal.write(encoded(dict(phase=phase, elapsed=elapsed, **r)))
                journal.flush()
                guardrails.check_floors(r, limits, first["uuid"], elapsed)

            need(torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported(), "one BF16 GPU")
            torch.cuda.set_per_process_memory_fraction(
                limits["allocator_cap_gib"]
                * guardrails.GIB
                / torch.cuda.get_device_properties(0).total_memory
            )
            model = AutoModelForCausalLM.from_pretrained(
                snap,
                local_files_only=True,
                trust_remote_code=False,
                use_safetensors=True,
                dtype=torch.bfloat16,
                attn_implementation="eager",
            ).to("cuda")
            model.config.use_cache = False
            graph = NativeMemoryCausalLM(model, cut=panel.CUT).eval().requires_grad_(False)
            baseline_graph = json.loads((panel.FORMER / "furnace/BODY_BEFORE.json").read_bytes())[
                "graph"
            ]
            need(
                graph.contract() == baseline_graph
                and graph.contract()["boundary"]["boundary_layer"] == 4,
                "architecture, cut and graph must equal inline before body",
            )
            need(
                not model.training
                and model.config._attn_implementation == "eager"
                and all(
                    not p.requires_grad and p.dtype == torch.bfloat16 and p.device.type == "cuda"
                    for p in graph.parameters()
                ),
                "frozen original BF16 eager",
            )
            guard("before_body_hash")
            before = tree_hash(model.state_dict())
            need(before == ORIGINAL_SHA, "not the original body")
            write_new(out / "BODY_BEFORE.json", dict(sha256=before, graph=graph.contract()))
            with (
                (out / "ROWS.jsonl").open("xb") as fp,
                (out / "ALLOCATOR.jsonl").open("x") as alloc,
                torch.inference_mode(),
            ):
                for i, r in enumerate(rows):
                    guard(f"cell:{i}")
                    answer, decision, witness = observe_generation(
                        graph, r, cache.generate, journal=alloc, guard=guard
                    )
                    reply = (
                        {k: r[k] for k in ("id", "query_ids", "memory_ids")}
                        | guardrails.output_tokens(tok, answer, panel.CAP)
                        | {
                            "first_decision": decision,
                            "route_witness": witness,
                            "join_sha256": r["join_sha256"],
                        }
                    )
                    fp.write(encoded(reply))
                    fp.flush()
                    os.fsync(fp.fileno())
                    completed += 1
                    print(f"name/content workspace: {completed}/{len(rows)}", flush=True)
            guard("after_generation")
            after = tree_hash(model.state_dict())
            need(
                before == after and completed == len(rows) == planned, "body or row census changed"
            )
            guard("complete")
        write_new(out / "BODY.json", dict(before=before, after=after, equal=True))
        need(source(commit, checkout) == tree, "end source")
        write_new(
            out / "FINISHED.json",
            dict(
                status=terminal,
                source_commit=commit,
                source_tree=tree,
                route=panel.ROUTE,
                cut=panel.CUT,
                inline_terminal_sha256=panel.TERM,
                workspace_inputs_sha256=panel.WORKSPACE_INPUTS,
                input_seal_sha256=seal,
                completed=completed,
                updates=0,
                files=guardrails.manifest(out),
            ),
        )
    except BaseException as exc:
        write_new(
            out / "FAILED.json",
            dict(
                completed=completed,
                exception=type(exc).__name__,
                message=str(exc),
                traceback=traceback.format_exc(),
            ),
        )
        raise


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source-commit", required=True)
    p.add_argument("mode", choices=["tokenizer-only", "acquire-once"])
    a = p.parse_args()
    execute(a.source_commit, a.mode == "tokenizer-only")
