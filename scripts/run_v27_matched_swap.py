"""One matched residual-pulse acquisition on the sealed original graph."""

import argparse
import json
import os
import platform
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_binding_calibration as g  # noqa: E402
import v27_swap_panel as p  # noqa: E402
from read_v27_single_inline import ORIGINAL_SHA  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha, write_new  # noqa: E402
from run_v27_card_name_content import FURNACE, source, tokenizer_check  # noqa: E402

CHECKOUT = FURNACE / "latent-v27-matched-swap01-20261217-source"
OP = FURNACE / "latent-v27-matched-swap01-operator-20261217"
OUT = FURNACE / "latent-v27-matched-swap01-20261217"
PREVIOUS = FURNACE / "latent-v27-card-overlap01-20261217"
WINDOW = ROOT / "provenance/engineering/v27_card_name_content_workspace01_20261204/window.py"


def attest(protocol=p):
    snap, tok, _ = tokenizer_check(protocol.panel.role(False))
    return snap, tok, protocol.parent(PREVIOUS, tok)


def run(commit, mode):
    from v27_swap_pulse import capture

    execute(commit, mode, p, CHECKOUT, OP, OUT, capture)


def execute(commit, mode, protocol, checkout, operator, out, capture, *, verify_inputs=attest):
    """Share the immutable original graph and safety checks across frozen designs."""
    need(sys.flags.isolated and sys.dont_write_bytecode, "isolated source-sealed execution")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
        CUBLAS_WORKSPACE_CONFIG=":4096:8",
    )
    tree = source(commit, checkout)

    snap, tok, raw = verify_inputs(protocol)
    if mode == "tokenizer-only":
        need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "preflight hides GPU")
        print(
            json.dumps(
                dict(
                    status="TOKENIZER_PARENT_ONLY_NO_MODEL",
                    groups=len(list(protocol.groups(raw))),
                    source=commit,
                    **protocol.lineage(),
                )
            )
        )
        return
    win = operator / "admit.json"
    need(
        mode == "acquire-once"
        and win.resolve(strict=True) == win
        and not os.path.lexists(out)
        and out.resolve() == out,
        "unstarted role",
    )
    subprocess.run([sys.executable, "-I", "-B", str(WINDOW), "admit", str(win)], check=True)
    out.mkdir(mode=0o700, exist_ok=False)
    completed = 0
    cell = None
    clock = time.monotonic()
    try:
        write_new(
            out / "STARTED.json",
            dict(
                pid=os.getpid(),
                source=commit,
                tree=tree,
                window=sha(win.read_bytes()),
                cut=4,
                policy=p.panel.base.POLICY,
                no_retry=True,
                **protocol.lineage(),
            ),
        )
        import torch
        import transformers
        from transformers import AutoModelForCausalLM
        from v23_generation_cache import GenerationBoundaryGuard

        from latent_workspace.native_memory import NativeMemoryCausalLM
        from latent_workspace.optimizer_state import tree_hash

        cfg = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
        limits = cfg["resources"]
        runtime = dict(
            python=platform.python_version(),
            torch=str(torch.__version__),
            cuda=torch.version.cuda,
            transformers=transformers.__version__,
        )
        need(runtime == cfg["expected_runtime"], "qualified runtime")
        torch.set_num_threads(limits["cpu_threads"])
        torch.set_num_interop_threads(1)
        torch.set_float32_matmul_precision("highest")
        torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = False
        torch.backends.mkldnn.enabled = False
        with (out / "RESOURCES.jsonl").open("xb") as journal:
            first = g.resource_sample(out)
            write_new(
                out / "ADMISSION.json",
                dict(
                    resources=first,
                    runtime=runtime,
                    limits=limits,
                    snapshot=g.REV,
                    repository=g.REPO,
                ),
            )
            need(not first["clients"], "initially idle GPU")
            g.check_floors(first, limits, first["uuid"], time.monotonic() - clock, admission=True)

            def guard(phase):
                res = g.resource_sample(out)
                elapsed = time.monotonic() - clock
                journal.write(encoded(dict(phase=phase, elapsed=elapsed, **res)))
                journal.flush()
                g.check_floors(res, limits, first["uuid"], elapsed)

            need(torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported(), "one BF16 GPU")
            torch.cuda.set_per_process_memory_fraction(
                limits["allocator_cap_gib"]
                * g.GIB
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
            graph = NativeMemoryCausalLM(model, cut=4).eval().requires_grad_(False)
            need(
                len(model.model.layers) == 32
                and model.config._attn_implementation == "eager"
                and not model.training
                and all(
                    not v.requires_grad and v.dtype == torch.bfloat16 and v.device.type == "cuda"
                    for v in graph.parameters()
                ),
                "body policy",
            )
            guard("before_body_hash")
            before = tree_hash(model.state_dict())
            desc = dict(sha256=before, graph=graph.contract())
            need(
                before == ORIGINAL_SHA and sha(encoded(desc)) == p.panel.BODY,
                "historical body and graph",
            )

            write_new(out / "BODY_BEFORE.json", desc)
            with (
                (out / "PULSES.jsonl").open("xb") as fp,
                (out / "ALLOCATOR.jsonl").open("x") as alloc,
                torch.inference_mode(),
            ):
                step = GenerationBoundaryGuard(guard, next(graph.parameters()).device, alloc)
                for group in protocol.groups(raw):
                    cell = (group[0], group[1][0]["id"])
                    for row in capture(graph, group, completed, step):
                        need(row["index"] == completed, "ordered")
                        row.update(g.output_tokens(tok, row, p.panel.base.CAP))
                        fp.write(encoded(row))
                        fp.flush()
                        os.fsync(fp.fileno())
                        completed += 1
                    print(f"{completed}/{protocol.COUNT} verified observations", flush=True)
            guard("after_pulses")
            after = tree_hash(model.state_dict())
            need(before == after and completed == protocol.COUNT, "whole census and body")
            guard("complete")
        write_new(out / "BODY.json", dict(before=before, after=after, equal=True))
        need(source(commit, checkout) == tree, "end source")
        write_new(
            out / "FINISHED.json",
            dict(
                status=protocol.STATUS,
                source=commit,
                tree=tree,
                completed=completed,
                updates=0,
                files=g.manifest(out),
                **protocol.lineage(),
            ),
        )
    except BaseException as exc:
        write_new(
            out / "FAILED.json",
            dict(
                completed=completed,
                cell=cell,
                exception=type(exc).__name__,
                message=str(exc),
                traceback=traceback.format_exc(),
            ),
        )
        raise


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("tokenizer-only", "acquire-once"))
    ap.add_argument("--source-commit", required=True)
    a = ap.parse_args()
    run(a.source_commit, a.mode)
