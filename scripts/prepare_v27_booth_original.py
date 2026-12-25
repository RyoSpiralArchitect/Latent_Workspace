"""Materialize the precommitted native inputs. Transfer prompts only; keep the keys offline."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_v27_booth_original as run  # noqa: E402
import v27_booth_panel as panel  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402


def files(path):
    plan = run.lineage()
    tasks, labels = panel.material(path)
    views = panel.audit(tasks, labels)
    dev = json.loads(run.LOCK.read_bytes())["development"]
    need(encoded(views) == encoded(dev["views"]), "frozen tasks, keys, controls and comparisons")
    data = {}
    for route in run.ROUTES:
        order = sorted((k for k in tasks if k[2] == route), key=lambda k: tasks[k]["key"])
        prompts = b"".join(encoded(tasks[k]) for k in order)
        offline = b"".join(encoded(labels[k]) for k in order)
        need(
            sha(prompts) == plan["prompts"][route]
            and sha(offline) == views[route]["labels_sha256"],
            "per-route task and answer seals",
        )
        data["prompts/" + route + ".jsonl"] = prompts
        data["offline/" + route + ".jsonl"] = offline
    return data


def export(path, out, *, verify_only=False):
    blobs = files(path)
    if not verify_only:
        out.mkdir(mode=0o700, exist_ok=False)
        for folder in ("prompts", "offline"):
            (out / folder).mkdir(mode=0o700)
        for name, data in blobs.items():
            with (out / name).open("xb") as stream:
                stream.write(data)
    need(all((out / name).read_bytes() == data for name, data in blobs.items()), "input drift")
    rows = run.parent(out / "prompts", panel.tokenizer(path))
    return dict(inputs=len(rows), lock=run.PIN, sha256={k: sha(v) for k, v in blobs.items()})


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    print(json.dumps(export(args.tokenizer, args.out, verify_only=args.verify_only)))
