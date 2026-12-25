"""One bounded first-forward layer readback, never a completion generator or training entry."""

import argparse
import json
import os
import platform
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import run_v27_binding_calibration as g  # noqa: E402
import v27_card_name_content_panel as p  # noqa: E402
from read_v27_single_inline import ORIGINAL_SHA  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha, write_new  # noqa: E402
from run_v27_card_workspace import source  # noqa: E402
from v27_crossover_lens import trace  # noqa: E402

HERE = ROOT / "provenance/engineering/v27_card_crossover_layers01_20261204"
BANK = "04ee2610b94160999297b540f2b82f9fe9cf25288ad8ed9c04a7b6335e2d8b16"
BEFORE = "2fc18fdc85987d587e1d818d488c0b392834a577ad9ab58a96c9b4f0480ef593"
FURNACE = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
CHECKOUT = FURNACE / "worktrees/latent-v27-card-crossover-layers01-20261204"
OUT = FURNACE / "latent-v27-card-crossover-layers01-20261204"
STATUS = "V27_CROSSOVER_LAYERS_28_FIRST_FORWARDS_COMPLETE"
ROUTES = ("inline", "workspace")


def bank():
    data = (HERE / "BANK.jsonl").read_bytes()
    need(sha(data) == BANK, "locked outcome-selected projection")
    rows = list(map(json.loads, data.splitlines()))
    need(
        len(rows) == len({r["id"] for r in rows}) == 14
        and [(r["pair"], r["card"]) for r in rows]
        == [(i, k) for i in range(1, 8) for k in ("permit", "current pass")],
        "ordered pairs",
    )
    return rows


def attest():
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    tok = p.form.tokenizer(snap / "tokenizer.json")
    need(
        snap.name == g.REV
        and sha(hf.get_chat_template().encode()) == p.form.TEMPLATE_HASH
        and hf.eos_token_id == 2,
        "snapshot/template",
    )
    rows = bank()
    for r in rows:
        for route in ROUTES:
            content = (
                p.INSTRUCTION
                + "\n\n"
                + ("Record: " + r["record"] + "\n\n" if route == "inline" else "")
                + "Question: "
                + r["question"]
            )
            ids = hf.apply_chat_template(
                [dict(role="user", content=content)],
                tokenize=True,
                add_generation_prompt=True,
                return_dict=False,
            )
            mem = (
                []
                if route == "inline"
                else hf.encode("Record: " + r["record"], add_special_tokens=False)
            )
            need(
                list(ids) == r[route]["query_ids"]
                and list(mem) == r[route]["memory_ids"]
                and all(
                    tok.encode(k, add_special_tokens=False).ids == [v]
                    for k, v in p.ALTERNATIVES.items()
                ),
                "native token streams",
            )
    return snap, rows


def run(commit, mode):
    need(sys.flags.isolated and sys.dont_write_bytecode, "isolated source-sealed execution")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
        CUBLAS_WORKSPACE_CONFIG=":4096:8",
    )
    tree = source(commit, CHECKOUT)
    if mode == "tokenizer-only":
        need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "preflight hides GPU")
        _, rows = attest()
        print(
            json.dumps(dict(status="TOKENIZER_ONLY_NO_MODEL", routes=2 * len(rows), source=commit)),
            flush=True,
        )
        return
    need(OUT.resolve() == OUT and OUT.parent.is_dir(), "external path")
    OUT.mkdir(mode=0o700, exist_ok=False)
    completed = 0
    cell = None
    clock = time.monotonic()
    try:
        write_new(
            OUT / "STARTED.json",
            dict(
                pid=os.getpid(),
                source=commit,
                tree=tree,
                bank=BANK,
                cut=4,
                rows=14,
                routes=28,
                depths=33,
                no_retry=True,
                first_step_only=True,
            ),
        )
        import torch
        import transformers
        from transformers import AutoModelForCausalLM

        from latent_workspace.native_memory import NativeMemoryCausalLM
        from latent_workspace.optimizer_state import tree_hash

        snap, rows = attest()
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
        with (OUT / "RESOURCES.jsonl").open("xb") as journal:
            first = g.resource_sample(OUT)
            write_new(
                OUT / "ADMISSION.json",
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
                res = g.resource_sample(OUT)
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
                before == ORIGINAL_SHA and sha(encoded(desc)) == BEFORE, "historical body and graph"
            )
            write_new(OUT / "BODY_BEFORE.json", desc)
            with (OUT / "TRACES.jsonl").open("xb") as fp, torch.inference_mode():
                for r in rows:
                    for route in ROUTES:
                        cell = r["id"] + "/" + route
                        body = r[route]
                        x = trace(
                            graph,
                            body["query_ids"],
                            body["memory_ids"],
                            p.ALTERNATIVES,
                            body["endpoint"],
                            guard=lambda phase: guard(cell + "/" + phase),
                        )
                        fp.write(
                            encoded(
                                dict(
                                    id=r["id"],
                                    pair=r["pair"],
                                    route=route,
                                    join_sha256=r["join_sha256"],
                                    **x,
                                )
                            )
                        )
                        fp.flush()
                        os.fsync(fp.fileno())
                        completed += 1
                        print(f"{completed}/28 verified first forwards", flush=True)
            guard("after_traces")
            after = tree_hash(model.state_dict())
            need(after == before and completed == 28, "whole paired census, immutable tensors")
            guard("complete")
        write_new(OUT / "BODY.json", dict(before=before, after=after, equal=True))
        need(source(commit, CHECKOUT) == tree, "end source")
        write_new(
            OUT / "FINISHED.json",
            dict(
                status=STATUS,
                source=commit,
                tree=tree,
                bank=BANK,
                forwards=completed,
                observations=completed * 33,
                updates=0,
                new_continuations=0,
                files=g.manifest(OUT),
            ),
        )
    except BaseException as exc:
        write_new(
            OUT / "FAILED.json",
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
