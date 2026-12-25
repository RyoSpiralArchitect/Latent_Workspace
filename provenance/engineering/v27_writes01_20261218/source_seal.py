"""Reuse the unmodified parent sealer and include the new plan and sealer."""

import argparse
import hashlib
import json
import runpy
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
parent = here.parent / "v27_card_overlap01_20261217" / "source_seal.py"
scope = runpy.run_path(str(parent))
scope["SCOPE"].extend(
    ["provenance/engineering/v27_matched_swap01_20261217", here.relative_to(root).as_posix()]
)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", type=Path, required=True)
    dest = ap.parse_args().write
    data = scope["seal"]()
    files = data["source_hashes"]
    needed = {
        "scripts/v27_write_panel.py",
        "scripts/run_v27_writes.py",
        "scripts/read_v27_writes.py",
        "scripts/v27_write_pulse.py",
        "tests/test_v27_writes.py",
        "scripts/v27_swap_panel.py",
        "scripts/v27_swap_pulse.py",
        "scripts/run_v27_matched_swap.py",
        "tests/test_v27_matched_swap.py",
        "scripts/read_v27_matched_swap.py",
        *(str((here / n).relative_to(root)) for n in ("PLAN.md", "source_seal.py")),
    }
    if not needed <= files.keys() or dest.is_symlink() or dest.resolve().is_relative_to(root):
        raise ValueError("execution scope or destination")
    raw = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    with dest.open("xb") as out:
        out.write(raw)
    print(data["source_commit"], len(files), hashlib.sha256(raw).hexdigest())
