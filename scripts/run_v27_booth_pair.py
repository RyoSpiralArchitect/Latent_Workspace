"""One-shot Booth-01 development readout of the two frozen X2-FT03 bodies.

Each role starts in a fresh process. Only opaque original prompts enter native
generation. Training histories are validated for identity, never replayed.
"""

import argparse
import gc
import hashlib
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
import run_v27_booth_original as booth  # noqa: E402
import run_v27_matched_swap as base  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha, write_new  # noqa: E402

NAME = "latent-v27-booth01-pair01-20261228"
CHECKOUT = base.FURNACE / "worktrees" / NAME
OUT = base.FURNACE / NAME
OP = base.FURNACE / (NAME + "-operator")
FT = base.FURNACE / "latent-v27-x2-ft03-20261227"
TRAINING = "f6e0b5a44167326ba56ab2e1bdad7c8953c5b5b4"
TERMINAL = "77511d77c6ee47e59091b5415ac3119c7b0404ddc327684ec6ab0f0bb83b609f"
RAW = "8aa2cd1ba8c03ed04e777f430d0057671d8ad962cdc037abd4adfd91b43933ad"
REFERENCE = "7dcf07de939895623e05f4c10ac64b71ef4eb194da9e2c1e984ec0572e8e2165"
NATIVE = {
    "I": "486f24fef8e32e2f343787d693868741eaa067f75045300629ff677f2858611a",
    "W": "1bcfd6e9ceacb2131f9939d064adabc6d2064021ea8287fb0b81f51fa223dcde",
}
BODIES = {
    "I": "cd5e161049110c359a9a85e6afd037da896cdbb49b7b8c3f05cba6e84b92d3b7",
    "W": "257ccc6115aa14e7893e7d457d03714df88498743c6c9e039c5b707d4ac3a50c",
}
STATUS = "V27_BOOTH01_PAIR01_ROLE_COMPLETE_NOT_A_VERDICT"
DONE = "V27_BOOTH01_PAIR01_BOTH_COMPLETE_NOT_A_VERDICT"
ROLES = ("I", "W")
CONFIG = ROOT / "configs/v27/DIAGNOSTIC_01.json"


def digest(path):
    need(path.resolve(strict=True) == path and path.is_file(), "ordinary file")
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def identity(arm):
    need(arm in ROLES, "registered body")
    return dict(
        **booth.lineage(),
        arm=arm,
        teaching=booth.ROUTES[ROLES.index(arm)],
        checkpoint=BODIES[arm],
        native=NATIVE[arm],
        training_source=TRAINING,
        training_terminal=TERMINAL,
        reference=REFERENCE,
        raw_training=RAW,
    )


def metadata(arm):
    spec = identity(arm)
    end = FT / "training/FINISHED.json"
    need(digest(end) == TERMINAL and digest(FT / "raw/FINISHED.json") == RAW, "training closure")
    finish = read(end)
    role = "arm_" + arm
    need(
        finish["native_weight_updates"] == 64 and finish["completed_roles"] == ["arm_I", "arm_W"],
        "trained pair",
    )
    folder = FT / "raw" / role

    def get(file):
        rec = finish["role_manifests"][role][file]
        path = folder / file
        need(
            path.stat().st_size == rec["bytes"] and digest(path) == rec["sha256"], "training record"
        )
        return read(path)

    name = role + "_step32.pt"
    rec = get(f"CHECKPOINT_{name}.json")
    ctx = get("CONTEXT.json")
    state = get(f"STATE_{name}.json")
    cursor = get(f"CURSORS_{name}.json")
    need(
        rec["path"] == name
        and rec["sha256"] == BODIES[arm]
        and rec["bytes"] == 29004701708
        and rec["completed_steps"] == state["completed_steps"] == cursor["steps"] == 32
        and state["native"] == NATIVE[arm]
        and ctx["cut"] == 4
        and ctx["contract"]["source_commit"] == TRAINING
        and ctx["contract"]["original_base_sha256"] == booth.ORIGINAL_SHA
        and ctx["contract"]["objective"]["binding"]["route"] == cursor["route"] == spec["teaching"]
        and cursor["counts"] == dict(C=20860, P=16763, D=5755, X=512)
        and ctx["parameter_elements"] == 7248023552,
        "step 32 binding",
    )
    return rec, ctx, state, cursor


def check_payload(payload, meta):
    """Check all saved state, including route-specific objective and cursor history."""
    from latent_workspace.native_audit import tree_hash

    rec, ctx, state, cur = meta
    need(tree_hash(payload) == rec["state_sha256"], "payload digest")
    need(
        payload["format"] == "ltws-native-owner-binding-v4"
        and encoded(payload["run_contract"]) == encoded(ctx["contract"])
        and payload["config"] == ctx["optimizer"]
        and payload["execution"]["graph"] == ctx["graph"]
        and payload["completed_steps"] == state["completed_steps"] == 32
        and encoded(payload["history"]) == encoded(state["history"])
        and payload["tokens_seen"] == state["tokens_seen"] == cur["counts"]["C"]
        and payload["native_sha256"] == state["native"],
        "training contract",
    )
    for field, key in (("binding", "X"), ("preservation", "P"), ("distillation", "D")):
        need(
            payload[field + "_tokens_seen"] == cur["counts"][key]
            and encoded(payload[field + "_history"]) == encoded(cur[key]),
            "objective cursor",
        )
    for name in ("execution", "masters", "optimizer", "rng", "buffers"):
        need(tree_hash(payload[name]) == state[name], name + " fingerprint")


def load(arm, meta):
    import torch

    rec = meta[0]
    path = FT / "checkpoints" / rec["path"]
    st = path.stat()
    need(
        st.st_nlink == 1
        and st.st_size == rec["bytes"]
        and digest(path) == BODIES[arm] == rec["sha256"],
        "checkpoint digest",
    )
    data = torch.load(path, weights_only=True, map_location="cpu", mmap=True)
    check_payload(data, meta)
    new = path.stat()
    need(
        (st.st_ino, st.st_size, st.st_mtime_ns) == (new.st_ino, new.st_size, new.st_mtime_ns),
        "file changed",
    )
    return data


def apply_masters(graph, payload):
    """Cast CPU FP32 masters once. Never load optimizer state into an optimizer."""
    import torch

    from latent_workspace.native_audit import tree_hash

    model = graph.model
    named = dict(model.named_parameters())
    canonical = {id(v): k for k, v in named.items()}
    aliases = {k: canonical[id(v)] for k, v in model.named_parameters(remove_duplicate=False)}
    schema = {
        k: dict(shape=list(v.shape), stride=list(v.stride()), dtype=str(v.dtype))
        for k, v in named.items()
    }
    need(
        payload["aliases"] == aliases
        and payload["schema"] == schema
        and named.keys() == payload["masters"].keys()
        and tree_hash(dict(model.named_buffers(remove_duplicate=False)))
        == tree_hash(payload["buffers"])
        and payload["execution"]["graph"] == graph.contract()
        and not graph.training
        and not model.config.use_cache,
        "graph identity",
    )
    with torch.no_grad():
        for name, param in named.items():
            src = payload["masters"][name]
            need(
                src.device.type == "cpu"
                and src.dtype == torch.float32
                and src.shape == param.shape
                and param.dtype == torch.bfloat16
                and not param.requires_grad
                and param.grad is None,
                "master schema",
            )
            param.copy_(src.to(torch.bfloat16), non_blocking=False)
    native = tree_hash(model.state_dict())
    need(native == payload["native_sha256"], "restored native bytes")
    return native


def inputs():
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer

    snap = Path(snapshot_download(g.REPO, revision=g.REV, local_files_only=True))
    need(snap.name == g.REV, "snapshot")
    tok = booth.pilot.form.tokenizer(snap / "tokenizer.json")
    rows = booth.parent(OP, tok)
    hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
    booth.pilot.hf_check(rows, tok, hf)
    return snap, tok, rows


def runtime():
    import torch
    import transformers

    cfg = read(CONFIG)
    versions = dict(
        python=platform.python_version(),
        torch=str(torch.__version__),
        cuda=torch.version.cuda,
        transformers=transformers.__version__,
    )
    need(versions == cfg["expected_runtime"], "same runtime as original")
    limits = cfg["resources"]
    torch.set_num_threads(limits["cpu_threads"])
    torch.set_num_interop_threads(1)
    torch.set_float32_matmul_precision("highest")
    torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = False
    torch.backends.mkldnn.enabled = False
    return versions, limits


def preflight(source):
    need(os.environ.get("CUDA_VISIBLE_DEVICES") == "", "masked preflight")
    versions, _ = runtime()
    _, _, rows = inputs()
    for arm in ROLES:
        meta = metadata(arm)
        payload = load(arm, meta)
        del payload
        gc.collect()
        print(f"{arm} verified FP32 checkpoint payload", flush=True)
    import torch

    need(not torch.cuda.is_initialized(), "no device")
    write_new(
        OP / "PREFLIGHT.json",
        dict(
            source=source,
            bodies=BODIES,
            runtime=versions,
            native=NATIVE,
            hf_round_trips=len(rows),
            policy=booth.pilot.POLICY,
            reference=REFERENCE,
            forwards=0,
        ),
    )


def body(arm, snap, guard, out):
    import torch
    from transformers import AutoModelForCausalLM

    from latent_workspace.native_memory import NativeMemoryCausalLM
    from latent_workspace.optimizer_state import tree_hash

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
    original = dict(sha256=tree_hash(model.state_dict()), graph=graph.contract())
    need(
        original["sha256"] == booth.ORIGINAL_SHA and sha(encoded(original)) == base.p.panel.BODY,
        "original graph",
    )
    write_new(out / "ORIGINAL.json", original)
    info = metadata(arm)
    guard("before_restore")
    payload = load(arm, info)
    native = apply_masters(graph, payload)
    del payload
    gc.collect()
    need(native == NATIVE[arm], "FT03 native")
    guard("after_restore")
    write_new(
        out / "BODY_BEFORE.json", dict(sha256=native, graph=graph.contract(), receipt=info[0])
    )
    return graph


def acquire(source, arm):
    import torch
    from v23_generation_cache import GenerationBoundaryGuard

    from latent_workspace.optimizer_state import tree_hash

    tree = base.source(source, CHECKOUT)
    snap, tok, rows = inputs()
    versions, limits = runtime()
    need(
        read(OP / "PREFLIGHT.json")
        == dict(
            source=source,
            bodies=BODIES,
            runtime=versions,
            native=NATIVE,
            hf_round_trips=booth.COUNT,
            policy=booth.pilot.POLICY,
            reference=REFERENCE,
            forwards=0,
        ),
        "preflight",
    )
    win = OP / f"admit_{arm}.json"
    out = OUT / arm
    need(
        read(OUT / "STARTED.json") == pair_start(source)
        and not os.path.lexists(out)
        and out.resolve() == out
        and not (OUT / "FAILED.json").exists(),
        "unstarted body",
    )
    if arm == "W":
        closed(source, "I")
    else:
        need(not (OUT / "W").exists(), "I first")
    subprocess.run([sys.executable, "-I", "-B", str(base.WINDOW), "admit", str(win)], check=True)
    out.mkdir(mode=0o700)
    completed = 0
    clock = time.monotonic()
    try:
        write_new(
            out / "STARTED.json",
            dict(
                pid=os.getpid(),
                source=source,
                tree=tree,
                window=digest(win),
                cut=4,
                policy=booth.pilot.POLICY,
                no_retry=True,
                **identity(arm),
            ),
        )
        with (out / "RESOURCES.jsonl").open("xb") as journal:
            first = g.resource_sample(out)
            write_new(
                out / "ADMISSION.json",
                dict(
                    resources=first,
                    runtime=versions,
                    limits=limits,
                    snapshot=g.REV,
                    repository=g.REPO,
                ),
            )
            need(not first["clients"], "idle GPU")
            g.check_floors(first, limits, first["uuid"], time.monotonic() - clock, admission=True)

            def guard(phase):
                res = g.resource_sample(out)
                elapsed = time.monotonic() - clock
                journal.write(encoded(dict(phase=phase, elapsed=elapsed, **res)))
                journal.flush()
                g.check_floors(res, limits, first["uuid"], elapsed)
                if phase == "before_restore":
                    need(res["available"] >= 56 * g.GIB, "snapshot floor")

            need(torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported(), "one BF16 GPU")
            torch.cuda.set_per_process_memory_fraction(
                limits["allocator_cap_gib"]
                * g.GIB
                / torch.cuda.get_device_properties(0).total_memory
            )
            graph = body(arm, snap, guard, out)
            with (
                (out / "PULSES.jsonl").open("xb") as fp,
                (out / "ALLOCATOR.jsonl").open("x") as alloc,
                torch.inference_mode(),
            ):
                step = GenerationBoundaryGuard(guard, next(graph.parameters()).device, alloc)
                for group in booth.groups(rows):
                    for row in booth.capture(graph, group, completed, step):
                        need(
                            row["index"] == completed
                            and row["first"]["native_dtype"] == "torch.bfloat16",
                            "native order and dtype",
                        )
                        row.update(g.output_tokens(tok, row, booth.pilot.POLICY["cap"]))
                        fp.write(encoded(row))
                        fp.flush()
                        os.fsync(fp.fileno())
                        completed += 1
                    if completed % 32 == 0:
                        print(
                            arm,
                            completed,
                            booth.COUNT,
                            round(time.monotonic() - clock, 2),
                            flush=True,
                        )
            guard("after_pulses")
            after = tree_hash(graph.model.state_dict())
            need(NATIVE[arm] == after and completed == booth.COUNT, "immutable body and census")
            guard("complete")
        write_new(out / "BODY.json", dict(before=NATIVE[arm], after=after, equal=True))
        need(base.source(source, CHECKOUT) == tree, "end source")
        write_new(out / "FINISHED.json", end_record(out, arm, source, tree))
    except BaseException as e:
        write_new(
            out / "FAILED.json",
            dict(completed=completed, exception=type(e).__name__, traceback=traceback.format_exc()),
        )
        raise


def end_record(folder, arm, source, tree):
    files = g.manifest(folder)
    need(
        set(files)
        == {
            "STARTED.json",
            "ORIGINAL.json",
            "BODY_BEFORE.json",
            "ADMISSION.json",
            "RESOURCES.jsonl",
            "ALLOCATOR.jsonl",
            "PULSES.jsonl",
            "BODY.json",
        },
        "exact manifest",
    )
    return dict(
        status=STATUS,
        source=source,
        tree=tree,
        completed=booth.COUNT,
        updates=0,
        files=files,
        **identity(arm),
    )


def closed(source, arm):
    path = OUT / arm
    tree = base.source(source, CHECKOUT)
    end = path / "FINISHED.json"
    need(
        read(end) == end_record(path, arm, source, tree)
        and read(path / "BODY.json") == dict(before=NATIVE[arm], after=NATIVE[arm], equal=True),
        "role closure",
    )
    return digest(end)


def pair_start(source):
    return dict(
        source=source,
        order=list(ROLES),
        planned=2 * booth.COUNT,
        no_retry=True,
        reference=REFERENCE,
        preflight=digest(OP / "PREFLIGHT.json"),
        seal=digest(OP / "PREIMPORT.json"),
    )


def pair_end(start, ends):
    return start | dict(
        status=DONE,
        completed=2 * booth.COUNT,
        terminals=ends,
        updates=0,
        weight_deletions=0,
        judge_calls=0,
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


def launch(source):
    start = pair_start(source)
    need(
        OUT.resolve() == OUT
        and not os.path.lexists(OUT)
        and OP.resolve() == OP
        and os.environ.get("CUDA_VISIBLE_DEVICES") is None,
        "fresh output and device",
    )
    OUT.mkdir(mode=0o700)
    write_new(OUT / "STARTED.json", start)
    ends = {}
    try:
        for arm in ROLES:
            print("window", arm, time.time(), flush=True)
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    str(base.WINDOW),
                    "capture",
                    str(OP / f"admit_{arm}.json"),
                ],
                check=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    "-I",
                    "-B",
                    "scripts/run_source_sealed.py",
                    "--seal",
                    str(OP / "PREIMPORT.json"),
                    "--entry",
                    "scripts/run_v27_booth_pair.py",
                    "--",
                    arm,
                    "--source-commit",
                    source,
                ],
                check=True,
            )
            ends[arm] = closed(source, arm)
            print("closed", arm, ends[arm], time.time(), flush=True)
        write_new(OUT / "FINISHED.json", pair_end(start, ends))
    except BaseException as e:
        write_new(
            OUT / "FAILED.json",
            dict(closed=ends, exception=type(e).__name__, traceback=traceback.format_exc()),
        )
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preflight", "pair-once", *ROLES))
    parser.add_argument("--source-commit", required=True)
    a = parser.parse_args()
    need(sys.flags.isolated and sys.dont_write_bytecode, "isolated invocation")
    base.source(a.source_commit, CHECKOUT)
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
        CUBLAS_WORKSPACE_CONFIG=":4096:8",
    )
    if a.mode == "preflight":
        preflight(a.source_commit)
    elif a.mode == "pair-once":
        launch(a.source_commit)
    else:
        acquire(a.source_commit, a.mode)


if __name__ == "__main__":
    main()
