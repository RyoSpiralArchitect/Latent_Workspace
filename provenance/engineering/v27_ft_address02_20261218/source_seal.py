"""Reuse the unmodified parent sealer and include the new plan and sealer."""

import argparse
import hashlib
import json
import runpy
from pathlib import Path

here = Path(__file__).resolve().parent
root = here.parents[2]
parent = here.parent / "v27_ft_bridge01_20261218" / "source_seal.py"
scope = runpy.run_path(str(parent))["scope"]
scope["SCOPE"].append(here.relative_to(root).as_posix())

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", type=Path, required=True)
    dest = ap.parse_args().write
    data = scope["seal"]()
    files = data["source_hashes"]
    needed = {
        "src/latent_workspace/binding_objective.py",
        "src/latent_workspace/native_owner.py",
        "scripts/v27_binding_bank.py",
        "scripts/v27_address_mirror.py",
        "scripts/v27_crossed_bank.py",
        "tests/test_v27_address_mirror.py",
        "tests/test_v27_crossed_bank.py",
        "tests/v27_literal_x_scratch.py",
        "src/latent_workspace/readout_cost.py",
        "src/latent_workspace/palette_cost.py",
        "tests/test_v27_palette_cost.py",
        *(
            str((here.parent / "v27_ft_bridge01_20261218" / n).relative_to(root))
            for n in ("DESIGN.md", "source_seal.py", "X.jsonl", "X_MANIFEST.json")
        ),
        "scripts/v27_ft_bridge.py",
        "tests/test_v27_binding_owner.py",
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
        *(
            str((here / n).relative_to(root))
            for n in ("DESIGN.md", "source_seal.py", "X.jsonl", "X_MANIFEST.json")
        ),
    }
    if not needed <= files.keys() or dest.is_symlink() or dest.resolve().is_relative_to(root):
        raise ValueError("execution scope or destination")
    raw = (json.dumps(data, sort_keys=True, indent=2) + "\n").encode()
    with dest.open("xb") as out:
        out.write(raw)
    print(data["source_commit"], len(files), hashlib.sha256(raw).hexdigest())
