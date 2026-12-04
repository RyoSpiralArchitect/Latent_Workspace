"""Select the never-entered suffix of one immutable failure; no user-selected cells."""

import argparse
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_card_slot_panel as parent  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

form, INSTRUCTION, CAP, POLICY = parent.form, parent.INSTRUCTION, parent.CAP, parent.POLICY
ORIGINAL = "0f00f2b14403612c432df2a3a81de4025084c2ea"
CLOSURE = "4ede33de92a6fbfe53dfc867b67a7eba11decb7d"
PARENT_TREE = "4779583a5f7a350df2736ee4698518a13544df59"
PARTIAL_SHA = "304f761b126126e40af4998d72c9fb6b98b136bffa67deffa666f8bb04428c76"
INTERRUPTED = "g2.l0p1c0.c1"
FIRST, LAST = "g2.l0p1c0.c2", "g4.l1p1c1.c2"
PLANNED = 85
FINISHED = "V27_CARD_SLOT_ORDER_NEVER_ENTERED_85_COMPLETE"
FOLDER = ROOT / "provenance/engineering/v27_card_slot_order_continuation01_20261204"
ROWS, PLAN = FOLDER / "SELECTED_INPUTS.jsonl", FOLDER / "SELECTION.json"


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def attest_parent():
    rel = parent.FOLDER.relative_to(ROOT).as_posix()
    for rev in (CLOSURE, "HEAD"):
        need(
            git("rev-parse", rev + ":" + rel).decode().strip() == PARENT_TREE,
            "wrong historical tree",
        )
    inventory = set()
    for line in git("ls-tree", "-rz", PARENT_TREE).rstrip(b"\0").split(b"\0"):
        meta, name = line.split(b"\t", 1)
        mode, kind, oid = meta.split()
        path = parent.FOLDER / name.decode()
        need(
            kind == b"blob"
            and mode in (b"100644", b"100755")
            and path.resolve(strict=True) == path
            and path.is_file(),
            "unexpected parent entry",
        )
        data = path.read_bytes()
        actual = hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data, usedforsecurity=False
        )
        need(actual.hexdigest().encode() == oid, "changed original: " + name.decode())
        inventory.add(path)
    need(
        inventory == {p for p in parent.FOLDER.rglob("*") if p.is_file()},
        "original evidence census",
    )


def historical(tok):
    attest_parent()
    source = parent.FOLDER / "recover_partial.py"
    need(
        sha(source.read_bytes())
        == "4ff15ee6e02a077f46fefdde297bb40bee16eefe07cd226b446f21a01034c1be",
        "parent replay",
    )
    spec = importlib.util.spec_from_file_location("original_closed_replay", source)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    report, rows, saved = mod.recover(tok)
    snapshot = (parent.FOLDER / "PARTIAL_REPORT.json").read_bytes()
    need(sha(snapshot) == PARTIAL_SHA and report == json.loads(snapshot), "changed original report")
    return report, rows, saved


def partition(rows, saved, report, raw):
    lines = raw.splitlines(keepends=True)
    ids = [r["id"] for r in rows]
    need(
        len(rows) == len(set(ids)) == len(lines) == 128
        and all(x.endswith(b"\n") for x in lines)
        and [json.loads(x) for x in lines] == rows,
        "128 literal input records",
    )
    need(
        len(saved) == 42
        and [r["id"] for r in saved] == report["completed_prefix_ids"] == ids[:42]
        and ids[42] == report["interrupted_no_saved_reply"] == INTERRUPTED
        and ids[43:] == report["never_entered_ids"]
        and len(ids[43:]) == PLANNED
        and (ids[43], ids[-1]) == (FIRST, LAST),
        "non-disjoint original failure partition",
    )
    selected = b"".join(lines[43:])
    seal = dict(
        schema="v27-card-slot-never-entered-continuation-01",
        original_source=ORIGINAL,
        original_closure=CLOSURE,
        original_bundle_git_tree=PARENT_TREE,
        original_partial_report_sha256=PARTIAL_SHA,
        original_inputs_sha256=sha(raw),
        original_input_seal_sha256=sha(parent.PLAN.read_bytes()),
        original_edges_sha256=sha(parent.EDGES.read_bytes()),
        policy=POLICY,
        original_closed=42,
        permanently_missing=[INTERRUPTED],
        planned=PLANNED,
        selected_sha256=sha(selected),
        selection_criterion="never reached cell guard in original",
        selected=[
            dict(
                parent_ordinal=i,
                id=ids[i - 1],
                original_line_sha256=sha(lines[i - 1]),
                query_sha256=rows[i - 1]["query_sha256"],
            )
            for i in range(44, 129)
        ],
    )
    return rows[43:], (selected, encoded(seal))


def material(tok):
    report, rows, saved = historical(tok)
    return partition(rows, saved, report, parent.ROWS.read_bytes())


def verified(tok):
    rows, buffers = material(tok)
    need(
        all(path.read_bytes() == raw for path, raw in zip((ROWS, PLAN), buffers, strict=True)),
        "changed continuation inputs",
    )
    return rows


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["freeze", "verify"])
    p.add_argument("--tokenizer", type=Path, required=True)
    a = p.parse_args()
    tok = form.tokenizer(a.tokenizer)
    if a.mode == "freeze":
        _, buffers = material(tok)
        need(not ROWS.exists() and not PLAN.exists(), "no overwrite")
        for path, buf in zip((ROWS, PLAN), buffers, strict=True):
            with path.open("xb") as f:
                f.write(buf)
    print(
        json.dumps(
            dict(
                selected=len(verified(tok)),
                excluded=INTERRUPTED,
                selection_sha256=sha(PLAN.read_bytes()),
            )
        )
    )
