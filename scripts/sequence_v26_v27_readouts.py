"""A single finite dependency chain, not a service. Never restart a prior stage.

Wait only for the existing identified primary; invoke each prepared stage
at most once. Resource contention or any failed/absent receipt is a STOP.
No training, checkpoint writes, API requests, deletion or release.
"""

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = Path("/home/ryospiralarchitect/spiralreality/SpiralReality")
WORK = BASE / "worktrees/latent-v26-preservation-readout01-20261203"
PRIMARY = BASE / "latent-v26-passage-readout01-20261203"
PRES = BASE / "latent-v26-preservation-readout01-20261203"
DIAG = BASE / "latent-v27-diagnostic01-20261203"
CHAIN = BASE / "latent-v27-sequence01-20261203"
PY = BASE / "worktrees/aether-cuda-pretrain-20260822/.venv/bin/python"
SESSION = "ltws-v26-passage01-20261203"
ENTRY = "scripts/run_v27_diagnostic.py"
SOURCE = "861c8eac2bb78ef25c626c27afbe2006860ee94b"


def must(ok, message):
    if not ok:
        raise ValueError(message)


def read(p):
    return json.loads(p.read_bytes())


def write(folder, name, **fields):
    with (folder / name).open("x") as f:
        json.dump(
            dict(timestamp_utc=time.strftime("%FT%TZ", time.gmtime()), **fields),
            f,
            indent=2,
            sort_keys=True,
        )
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())


def clean(sha):
    must(
        re.fullmatch("[0-9a-f]{40}", sha) and ROOT == WORK and Path.cwd().resolve() == WORK,
        "expected production source",
    )

    def git(*args):
        return subprocess.check_output(["git", *args], text=True, cwd=ROOT).strip()

    must(
        git("rev-parse", "HEAD") == sha
        and not git("status", "--porcelain", "--untracked-files=all"),
        "dirty/wrong revision",
    )


def original_complete(folder):
    data = read(folder / "raw/FINISHED.json")
    must(
        data["status"] == "V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT"
        and data["completed_roles"] == ["base_sentinel", "arm_A", "arm_B"]
        and data["new_sequences"] == 14064
        and data["summary"]["sentinel_match"] is True,
        "original primary failed or incomplete",
    )
    s = read(folder / "raw/base_sentinel/SENTINEL.json")
    must(
        s["match"] is True
        and all(
            s["tasks"][task]["matched"] == n == s["tasks"][task]["cells"]
            for task, n in (("boolq", 256), ("squad", 64))
        ),
        "original baseline mismatch",
    )


def resources(r):
    free = os.statvfs(WORK)
    must(free.f_frsize * free.f_bavail >= r["disk_free_gib"] * 2**30, "disk below floor")
    host = (
        int(
            next(
                v.split()[1]
                for v in Path("/proc/meminfo").read_text().splitlines()
                if v.startswith("MemAvailable:")
            )
        )
        * 1024
    )
    must(host >= r["host_admission_available_gib"] * 2**30, "host RAM")

    def smi(query):
        return subprocess.check_output(
            ["nvidia-smi", query, "--format=csv,noheader,nounits"], text=True
        ).strip()

    gpu = smi("--query-gpu=memory.free").splitlines()
    must(
        not smi("--query-compute-apps=pid")
        and len(gpu) == 1
        and int(gpu[0]) >= r["admission_free_gib"] * 1024,
        "GPU not available",
    )


def runlog(folder, name, command, env):
    with (folder / name).open("x") as f:
        subprocess.run(command, cwd=WORK, env=env, stdout=f, stderr=subprocess.STDOUT, check=True)


def launch_diagnostic(env):
    folder = DIAG
    must(not os.path.lexists(folder), "diagnostic already exists")
    folder.mkdir()
    q = folder / "qualification"
    q.mkdir()
    seal = str(folder / "SOURCE_SEAL.json")
    runlog(folder, "prepare.log", [PY, "-I", "-B", ENTRY, "prepare-seal", "--output", seal], env)
    prefix = [PY, "-I", "scripts/run_source_sealed.py", "--seal", seal, "--entry", ENTRY, "--"]
    for device in ("cpu", "cuda"):
        runlog(
            folder,
            "qualify_" + device + ".log",
            [*prefix, "qualify", "--device", device, "--seal", seal, "--output", q / device],
            {**env, **({"CUDA_VISIBLE_DEVICES": ""} if device == "cpu" else {})},
        )
    runlog(
        folder,
        "dispatch.log",
        [
            *prefix,
            "dispatch",
            "--seal",
            seal,
            "--output",
            folder / "raw",
            "--qualification",
            q,
            "--checkpoints",
            folder / "no-checkpoint-writes",
        ],
        env,
    )


def main(sha):
    clean(sha)
    must(PY.is_file(), "pinned interpreter")
    start = read(PRIMARY / "raw/STARTED.json")
    must(
        start["seal"]["source_commit"] == SOURCE
        and start["plan"]["roles"] == ["base_sentinel", "arm_A", "arm_B"],
        "other primary",
    )
    must(
        all(not os.path.lexists(p) for p in (PRES, DIAG, CHAIN)),
        "fresh one-shot sequence and outputs",
    )
    CHAIN.mkdir()
    stage = "waiting_original"
    write(
        CHAIN,
        "STARTED.json",
        status="WAITING_FOR_EXISTING_PRIMARY",
        source=sha,
        original_source=SOURCE,
        primary_pid=start["pid"],
        existing_session=SESSION,
        roles=["preservation", "diagnostic"],
        pid=os.getpid(),
    )
    try:
        start_clock = time.monotonic()
        while not (PRIMARY / "raw/FINISHED.json").is_file():
            must(time.monotonic() - start_clock < 4 * 3600, "primary wait expired")
            must(
                subprocess.run(
                    ["tmux", "has-session", "-t", "=" + SESSION], capture_output=True
                ).returncode
                == 0
                and Path(f"/proc/{start['pid']}").is_dir(),
                "original dispatcher missing before terminal",
            )
            time.sleep(12)
        original_complete(PRIMARY)
        env = {
            **os.environ,
            "CUBLAS_WORKSPACE_CONFIG": ":4096:8",
            "LTWS_CPU_SDPA_BACKEND": "math",
            "TOKENIZERS_PARALLELISM": "false",
            "HF_HUB_OFFLINE": "1",
            "HF_DATASETS_OFFLINE": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
        }
        r = read(ROOT / "configs/v26/PRESERVATION_EVAL_01.json")["resources"]
        stage = "preservation"
        clean(sha)
        resources(r)
        write(CHAIN, "PRESERVATION_START.json", stage=stage)
        runlog(
            CHAIN,
            "preservation.log",
            ["bash", "scripts/launch_v26_preservation_stage.sh", sha],
            env,
        )
        p = read(PRES / "raw/FINISHED.json")
        must(
            p["status"] == "V26_PRESERVATION_COMPLETE_NOT_VERDICT" and p["new_sequences"] == 488,
            "preservation failed",
        )
        stage = "diagnostic"
        clean(sha)
        resources(r)
        write(CHAIN, "DIAGNOSTIC_START.json", stage=stage)
        launch_diagnostic(env)
        d = read(DIAG / "raw/FINISHED.json")
        must(
            d["status"] == "V27_DIAGNOSTIC_COMPLETE_NOT_TRAINING_OR_VERDICT"
            and d["new_sequences"] == 824,
            "diagnostic incomplete",
        )
        write(
            CHAIN,
            "FINISHED.json",
            status="COMPLETE_DIAGNOSTICS_ONLY",
            source=sha,
            new_preservation_sequences=488,
            new_diagnostic_sequences=824,
        )
        return 0
    except Exception as e:
        write(
            CHAIN,
            "FINISHED.json",
            status="STOP_NO_RETRY",
            stage=stage,
            reason=f"{type(e).__name__}: {e}",
        )
        return 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    sys.exit(main(parser.parse_args().source))
