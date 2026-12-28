"""Linux CPU-only matched waiting-parent microbenchmark. No admission or dispatch.

The short process performs plan validation and constructs, but never runs, the
canonical role argv vectors. The controller holds a representative JSON context
with the previous qualifier receipts and a teacher manifest. Source and live
qualification are deliberately not claimed for any subsequent FT attempt.
"""

import gzip
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PAST = ROOT / "provenance/engineering/v27_x2_ft02_20261226"
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src"), str(PAST)]
import profile_parent as baseline  # noqa: E402
import v27_x2_supervisor as lite  # noqa: E402


def readonly(argv):
    import run_v27_x2_ft as app

    plan = app.ex.read(ROOT / app.audit.PLAN)
    app.audit.validate(plan)
    args = lite.parse(argv)
    roles = list(app.ft.CHECKS)
    with gzip.open(PAST / "QUALIFY_RECEIPTS.json.gz", "rt") as f:
        proof = json.load(f)
    with gzip.open(PAST / "STOP_RECEIPTS.json.gz", "rt") as f:
        stop = json.load(f)
    if sys.modules["torch"].cuda.is_initialized():
        raise RuntimeError("Unexpected device access")
    return dict(
        roles=roles,
        commands=[app.RUN.role_command(args, r) for r in roles],
        seal=json.loads(proof["SEAL.json"]),
        plan=plan,
        qualified=app.ex.read(PAST / "QUALIFY_VERIFICATION.json")["qualification"],
        teacher_manifest=json.loads(stop["checks/FINISHED.json"])["role_manifests"]["teacher"],
    )


def one(mode, argv):
    here = Path(__file__).resolve()
    start = baseline.sample()
    if mode == "same":
        record = readonly(argv)
    elif mode == "separate":
        lite.cold()
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(here), "child"],
            check=True,
            capture_output=True,
            text=True,
        )
        record = json.loads(result.stdout)
        lite.cold()
    else:
        raise ValueError(mode)
    digest = hashlib.sha256(
        json.dumps(record, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()
    return dict(
        mode=mode,
        context_sha256=digest,
        start_kib=start,
        wait_kib=baseline.sample(),
        torch_loaded="torch" in sys.modules,
    )


if __name__ == "__main__":
    if not (
        sys.flags.isolated
        and sys.dont_write_bytecode
        and Path.cwd() == ROOT
        and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
        and os.environ.get("HF_HUB_OFFLINE") == "1"
    ):
        raise RuntimeError("Only CPU-masked isolated offline import profiling")
    plan = json.loads((ROOT / "configs/v27/X2_FT_02.json").read_bytes())
    out = Path(plan["output_root"])
    argv = [
        "dispatch-checks",
        "--seal",
        str(out / "SEAL.json"),
        "--output",
        str(out / "raw"),
        "--checkpoints",
        str(out / "checkpoints"),
        "--qualification",
        str(out / "qualification"),
    ]
    mode = sys.argv[1]
    print(json.dumps(readonly(argv) if mode == "child" else one(mode, argv), sort_keys=True))
