"""Read-only, masked Linux import profile. No dispatcher, CUDA, data preparation or role."""

import json
import os
import sys
from pathlib import Path


def sample():
    with open("/proc/self/smaps_rollup") as stream:
        return {
            line.split(":")[0]: int(line.split()[1])
            for line in stream
            if line.startswith(("Pss_Anon:", "Pss_File:", "Pss_Shmem:", "Rss:", "Swap:"))
        }


def profile():
    if not (
        sys.flags.isolated
        and sys.dont_write_bytecode
        and os.environ.get("CUDA_VISIBLE_DEVICES") == ""
        and os.environ.get("HF_HUB_OFFLINE") == "1"
    ):
        raise RuntimeError("Use isolated, offline CPU-only Python")
    entry = Path("scripts/run_v27_x2_ft.py").resolve(strict=True)
    sys.path[:0] = [str(entry.parents[1] / "src"), str(entry.parent)]
    paths = []
    report = {"start_kib": sample()}

    def observe(name, args):
        if name == "import" and args[0] == "torch" and not paths:
            frame = sys._getframe(1)
            while frame is not None:
                module = frame.f_globals.get("__name__", "")
                if module and not module.startswith("importlib"):
                    paths.append(module)
                frame = frame.f_back
            report["before_torch_kib"] = sample()

    sys.addaudithook(observe)
    import run_v27_x2_ft as main

    if Path(main.__file__).resolve() != entry:
        raise RuntimeError("Different entry")
    report["after_import_kib"] = sample()
    plan = main.ex.read(main.ROOT / main.audit.PLAN)
    main.audit.validate(plan)
    report["validated_kib"] = sample()
    report["first_torch_import_stack"] = paths
    report["torch_loaded"] = "torch" in sys.modules
    report["cuda_initialized"] = (
        report["torch_loaded"] and sys.modules["torch"].cuda.is_initialized()
    )
    if report["cuda_initialized"]:
        raise RuntimeError("Unexpected CUDA initialization")
    return report


if __name__ == "__main__":
    print(json.dumps(profile(), sort_keys=True, indent=2))
