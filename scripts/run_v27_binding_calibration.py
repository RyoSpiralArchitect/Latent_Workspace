"""Exclusive, offline original-Mistral generation for ONE closed A/B calibration role.

Never runs either prospective C/D split, loads an FT body, trains, retries, or resumes.
CPU-side token/input/source checks precede admission of the first model cell.
"""

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CD = ROOT / "provenance/engineering/v27_binding_cd_seal_20261204"
BANK = ROOT / "provenance/engineering/v27_binding_dev_bank_20261204"
AUDIT = ROOT / "provenance/engineering/v27_binding_evidence_audit_20261204"
REPO = "mistralai/Mistral-7B-Instruct-v0.3"
REV = "c170c708c41dac9275d15a8fff4eca08d52bab71"
COMPLETE = "V27_BINDING_CALIBRATION_COMPLETE"
CD_SHA = "0cfd6cb0ab48697eb18ae76611c96919097918d46b21f1c30209c0e61d602453"
GIB = 2**30


def need(ok, label):
    if not ok:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def encoded(value):
    return (
        json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
    ).encode()


def write_new(path, obj):
    with path.open("xb") as fp:
        fp.write(encoded(obj))
        fp.flush()
        os.fsync(fp.fileno())


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args], timeout=120).decode().strip()


def source(commit, seal, expected):
    need(Path.cwd().resolve() == ROOT == Path(git("rev-parse", "--show-toplevel")), "checkout")
    need(re.fullmatch("[a-f0-9]{40}", commit) and git("rev-parse", "HEAD") == commit, "source SHA")
    need(not git("status", "--porcelain", "--untracked-files=all"), "source checkout not clean")
    need(
        seal.resolve() == CD / "SEAL.json" and not seal.is_symlink(), "C/D seal in committed folder"
    )
    rel = seal.resolve().relative_to(ROOT).as_posix()
    need(
        git("ls-files", "--error-unmatch", rel) == rel
        and sha(seal.read_bytes()) == expected == CD_SHA,
        "unbound C/D seal",
    )
    named = json.loads(seal.read_bytes())
    need(
        set(named["data_sha256"]) == {"C.jsonl", "D.jsonl", "C_EDGES.json", "D_EDGES.json"}
        and named["status"] == "PRE_ACQUISITION_INPUT_ONLY",
        "unknown prospective cohorts",
    )
    for fname, digest in (named["data_sha256"] | {"seal.py": named["recipe_sha256"]}).items():
        p = CD / fname
        rel = p.relative_to(ROOT).as_posix()
        need(
            git("ls-files", "--error-unmatch", rel) == rel
            and not p.is_symlink()
            and sha(p.read_bytes()) == digest,
            "C/D bytes: " + fname,
        )
    return git("rev-parse", "HEAD^{tree}")


def modules():
    sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts"), str(AUDIT), str(BANK)]
    import receipt_contract as rc

    return rc


def prepare_cells(tok, hf, route, rc):
    from prepare_v27_selectivity_inputs import canonical, render

    need(sha((BANK / "CALIBRATION.jsonl").read_bytes()) == rc.SPLIT_SHA, "frozen split")
    need(
        sha(hf.get_chat_template().encode()) == rc.form.TEMPLATE_HASH and hf.eos_token_id == 2,
        "pinned chat/EOS",
    )
    cells = []
    for r in rc._rows((BANK / "CALIBRATION.jsonl").read_bytes()):
        instr = "Use only the record. Answer with the code word alone."
        text = render(instr, r["question"], r["record"] if route == "inline" else None)
        q = tok.encode(text, add_special_tokens=False).ids
        content = instr + ("\n\nRecord: " + r["record"] if route == "inline" else "")
        content += "\n\nQuestion: " + r["question"]
        actual = hf.apply_chat_template(
            [{"role": "user", "content": content}],
            tokenize=True,
            add_generation_prompt=True,
            return_dict=False,
        )
        m = (
            list(hf.encode("Record: " + r["record"], add_special_tokens=False))
            if (route == "workspace")
            else []
        )
        h = r["input_ids_sha256"]
        need(list(actual) == q and sha(canonical(q)) == h[f"{route}_query"], "query ID mismatch")
        need(
            not m if route == "inline" else sha(canonical(m)) == h["workspace_memory"],
            "memory ID mismatch",
        )
        need(len(m) <= 128 and len(q) + len(m) + rc.CAP <= 256, "untruncated bounds")
        cells.append(
            dict(
                **{k: r[k] for k in rc.scoring.FIELDS},
                route=route,
                cut=4 if route == "workspace" else None,
                query_ids=q,
                memory_ids=m,
            )
        )
    need(len(cells) == len(set(rc.scoring.key(r) for r in cells)) == 64, "full unique plan")
    return cells


def manifest(folder):
    paths = sorted(folder.iterdir())
    need(all(p.is_file() and not p.is_symlink() for p in paths), "ordinary receipt files only")
    return {
        p.name: {"bytes": p.stat().st_size, "sha256": sha(p.read_bytes())}
        for p in paths
        if p.name != "FINISHED.json"
    }


def check_a(a, tok, commit, tree, cd_hash, rc):
    end = rc._json((a / "FINISHED.json").read_bytes())
    need(
        (
            end["status"],
            end["route"],
            end["source_commit"],
            end["source_tree"],
            end["cd_seal_sha256"],
            end["completed"],
            end["updates"],
        )
        == (COMPLETE, "inline", commit, tree, cd_hash, 64, 0),
        "A lineage or terminal",
    )
    need(end["files"] == manifest(a) and not (a / "FAILED.json").exists(), "A file manifest")
    m, raw = [(a / n).read_bytes() for n in ("MANIFEST.json", "ROWS.jsonl")]
    need((sha(m), sha(raw)) == (end["manifest_sha256"], end["raw_rows_sha256"]), "A bytes")
    rows, preds = rc._adapt(tok, "inline", m, raw)
    scores = rc.scoring.score(rows, preds)
    need(
        len(preds) == 64
        and len(scores["group_details"]) == 4
        and all(
            any(layout["joint"] for layout in group["layouts"].values())
            for group in scores["group_details"]
        ),
        "A screen failed; do not run B",
    )


def nvidia(args):
    return (
        subprocess.check_output(
            ["nvidia-smi", args, "--format=csv,noheader,nounits"], text=True, timeout=15
        )
        .strip()
        .splitlines()
    )


def resource_sample(folder):
    gpu = nvidia("--query-gpu=uuid,memory.free,memory.total")
    need(len(gpu) == 1, "requires one physical GPU")
    uuid, free, total = (s.strip() for s in gpu[0].split(","))
    mem = re.search(r"^MemAvailable:\s+(\d+) kB$", Path("/proc/meminfo").read_text(), re.M)
    need(mem is not None, "MemAvailable missing")
    return dict(
        uuid=uuid,
        free=int(free) * 2**20,
        total=int(total) * 2**20,
        clients=[int(v) for v in nvidia("--query-compute-apps=pid")],
        available=int(mem[1]) * 1024,
        disk=shutil.disk_usage(folder).free,
    )


def check_floors(r, limits, expected_uuid, elapsed, admission=False):
    need(r["uuid"] == expected_uuid and set(r["clients"]) <= {os.getpid()}, "foreign GPU/UUID")
    need(
        r["free"] >= limits["admission_free_gib" if admission else "abort_free_gib"] * GIB,
        "GPU safety floor",
    )
    need(
        r["available"]
        >= limits["host_admission_available_gib" if admission else "host_abort_available_gib"]
        * GIB,
        "host safety floor",
    )
    need(r["disk"] >= limits["disk_free_gib"] * GIB, "disk safety floor")
    need(elapsed <= limits["max_elapsed_seconds"], "elapsed safety limit")


def output_tokens(tok, answer, cap):
    ids, stop = answer["token_ids"], answer["stop_reason"]
    need(
        0 < len(ids) <= cap
        and 2 not in ids[:-1]
        and (
            (ids[-1] == 2 and stop == "eos")
            or (ids[-1] != 2 and len(ids) == cap and stop == "length")
        ),
        "invalid stop/IDs",
    )
    return dict(
        token_ids=ids,
        stop_reason=stop,
        text=tok.decode(ids[:-1] if stop == "eos" else ids, skip_special_tokens=False),
    )


def run(args):
    need(sys.flags.isolated and sys.dont_write_bytecode, "requires python -I -B")
    os.environ.update(
        HF_HUB_OFFLINE="1",
        HF_DATASETS_OFFLINE="1",
        TRANSFORMERS_OFFLINE="1",
        TOKENIZERS_PARALLELISM="false",
        CUBLAS_WORKSPACE_CONFIG=":4096:8",
    )
    tree = source(args.source_commit, args.cd_seal, args.cd_seal_sha256)
    out = args.output
    need(
        out.is_absolute() and out.resolve() == out and not out.is_relative_to(ROOT),
        "new absolute, external, non-symlink output",
    )
    need((args.route == "workspace") == (args.stage_a is not None), "B requires an A terminal")
    rc = modules()
    plan = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    started = time.monotonic()
    out.mkdir(exist_ok=False)
    completed = 0
    try:
        write_new(
            out / "STARTED.json",
            dict(
                pid=os.getpid(),
                route=args.route,
                cut=4 if args.route == "workspace" else None,
                source_commit=args.source_commit,
                source_tree=tree,
                split_sha256=rc.SPLIT_SHA,
                cd_seal_sha256=args.cd_seal_sha256,
                no_retry=True,
                planned=64,
                stage_a_terminal_sha256=sha((args.stage_a / "FINISHED.json").read_bytes())
                if args.stage_a is not None
                else None,
            ),
        )
        import torch
        import transformers
        import v23_generation_cache as cache
        from huggingface_hub import snapshot_download
        from transformers import AutoModelForCausalLM, AutoTokenizer

        from latent_workspace.native_memory import NativeMemoryCausalLM
        from latent_workspace.optimizer_state import tree_hash

        runtime = dict(
            python=platform.python_version(),
            torch=str(torch.__version__),
            cuda=torch.version.cuda,
            transformers=transformers.__version__,
        )
        need(runtime == plan["expected_runtime"], "unqualified runtime: " + str(runtime))
        snap = Path(snapshot_download(REPO, revision=REV, local_files_only=True))
        need(snap.name == REV, "not pinned original snapshot")
        tok = rc.form.tokenizer(snap / "tokenizer.json")
        hf = AutoTokenizer.from_pretrained(snap, local_files_only=True, trust_remote_code=False)
        cells = prepare_cells(tok, hf, args.route, rc)
        if args.stage_a is not None:
            check_a(args.stage_a, tok, args.source_commit, tree, args.cd_seal_sha256, rc)
        limits = plan["resources"]
        torch.set_num_threads(limits["cpu_threads"])
        torch.set_num_interop_threads(1)
        torch.set_float32_matmul_precision("highest")
        torch.backends.cuda.matmul.allow_tf32 = torch.backends.cudnn.allow_tf32 = False
        torch.backends.mkldnn.enabled = False
        with (out / "RESOURCES.jsonl").open("xb") as res:
            first = resource_sample(out)
            write_new(
                out / "ADMISSION.json",
                dict(
                    resources=first, limits=limits, runtime=runtime, snapshot=REV, repository=REPO
                ),
            )
            check_floors(first, limits, first["uuid"], time.monotonic() - started, admission=True)

            def guard(phase):
                r = resource_sample(out)
                elapsed = time.monotonic() - started
                res.write(encoded(dict(phase=phase, elapsed=elapsed, **r)))
                res.flush()
                check_floors(r, limits, first["uuid"], elapsed)

            need(
                torch.cuda.device_count() == 1 and torch.cuda.is_bf16_supported(), "on one BF16 GPU"
            )
            torch.cuda.set_per_process_memory_fraction(
                limits["allocator_cap_gib"] * GIB / torch.cuda.get_device_properties(0).total_memory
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
                not model.training
                and not any(p.requires_grad for p in graph.parameters())
                and model.config._attn_implementation == "eager"
                and all(
                    p.dtype == torch.bfloat16 and p.device.type == "cuda"
                    for p in graph.parameters()
                ),
                "frozen BF16 eager enrollment",
            )
            guard("before_body_hash")
            before = tree_hash(model.state_dict())
            need(before == rc.BASE_SHA, "original body mismatch")
            write_new(out / "BODY_BEFORE.json", dict(sha256=before, graph=graph.contract()))
            with (
                (out / "ROWS.jsonl").open("xb") as fp,
                (out / "ALLOCATOR.jsonl").open("x") as journal,
                torch.inference_mode(),
            ):
                for i, cell in enumerate(cells):
                    guard(f"cell:{i}")
                    answer = cache.generate(
                        graph,
                        cell["query_ids"],
                        cell["memory_ids"],
                        seed=47,
                        temperature=0,
                        top_p=1,
                        cap=rc.CAP,
                        eos=2,
                        guard=guard,
                        journal=journal,
                    )
                    fp.write(encoded(cell | output_tokens(tok, answer, rc.CAP)))
                    fp.flush()
                    os.fsync(fp.fileno())
                    completed += 1
                    print(f"{args.route}: {completed}/64", flush=True)
            guard("after_generation")
            after = tree_hash(model.state_dict())
            need(before == after and completed == 64, "body changed or incomplete")
            guard("complete")
        write_new(out / "BODY.json", dict(before=before, after=after, equal=True))
        raw = (out / "ROWS.jsonl").read_bytes()
        m = rc._expected(args.route) | dict(raw_rows_sha256=sha(raw), recorded_rows=completed)
        rc._adapt(tok, args.route, encoded(m), raw)
        write_new(out / "MANIFEST.json", m)
        need(source(args.source_commit, args.cd_seal, args.cd_seal_sha256) == tree, "end source")
        write_new(
            out / "FINISHED.json",
            dict(
                status=COMPLETE,
                route=args.route,
                source_commit=args.source_commit,
                source_tree=tree,
                cd_seal_sha256=args.cd_seal_sha256,
                split_sha256=rc.SPLIT_SHA,
                completed=completed,
                raw_rows_sha256=sha(raw),
                manifest_sha256=sha(encoded(m)),
                files=manifest(out),
                updates=0,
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
    p.add_argument("--route", choices=("inline", "workspace"), required=True)
    p.add_argument("--stage-a", type=Path)
    p.add_argument("--cd-seal", required=True, type=Path)
    p.add_argument("--cd-seal-sha256", required=True)
    p.add_argument("--output", required=True, type=Path)
    run(p.parse_args())
