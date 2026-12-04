"""Replay one *closed* original-body calibration role offline. Never dispatch or resume."""

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "provenance/engineering/v27_binding_evidence_audit_20261204"
sys.path.insert(0, str(AUDIT))
import failure_tags  # noqa: E402
import receipt_contract as rc  # noqa: E402
import scoring  # noqa: E402


def need(value, msg):
    if not value:
        raise ValueError(msg)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def git_tree(source):
    need(isinstance(source, str) and re.fullmatch("[0-9a-f]{40}", source), "full source commit")
    result = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "--verify", source + "^{tree}"], text=True
    ).strip()
    need(re.fullmatch("[0-9a-f]{40}", result), "unresolvable source tree")
    return result


def verified_terminal(folder, route, source, source_tree, cd_digest):
    """Require independent expected source and CD digest, and replay each closed file."""
    need(route in {"inline", "workspace"}, "unknown route")
    need(isinstance(cd_digest, str) and re.fullmatch("[0-9a-f]{64}", cd_digest), "CD digest")
    need(not folder.is_symlink() and folder.is_dir(), "invalid result directory")
    end = folder / "FINISHED.json"
    need(end.is_file() and not end.is_symlink(), "no closed FINISHED.json: no terminal judgement")
    need(not (folder / "FAILED.json").exists(), "failed receipt: do not infer a success")
    receipt = rc._json(end.read_bytes())
    expected = {
        "status": "V27_BINDING_CALIBRATION_COMPLETE",
        "source_commit": source,
        "source_tree": source_tree,
        "cd_seal_sha256": cd_digest,
        "route": route,
        "completed": 64,
        "updates": 0,
        "split_sha256": rc.SPLIT_SHA,
    }
    for name, value in expected.items():
        need(
            type(receipt.get(name)) is type(value) and receipt[name] == value,
            "terminal mismatch: " + name,
        )
    files = receipt.get("files")
    need(isinstance(files, dict), "terminal file table missing")
    paths = list(folder.rglob("*"))
    need(not any(p.is_symlink() for p in paths), "symlink in closed output")
    actual = {p.relative_to(folder).as_posix() for p in paths if p.is_file() and p != end}
    need(set(files) == actual, "closed file set differs from terminal")
    need({"STARTED.json", "MANIFEST.json", "ROWS.jsonl"} <= actual, "required files missing")
    for name, expected_file in files.items():
        raw = (folder / name).read_bytes()
        need(
            isinstance(expected_file, dict)
            and type(expected_file.get("bytes")) is int
            and expected_file["bytes"] == len(raw)
            and expected_file.get("sha256") == digest(raw),
            "closed file integrity: " + name,
        )
    for name, field in (("ROWS.jsonl", "raw_rows_sha256"), ("MANIFEST.json", "manifest_sha256")):
        need(files[name]["sha256"] == receipt.get(field), "terminal mismatch: " + field)
    return receipt


def describe(rows, predictions, raw_records, route):
    """Called only after integrity replay in the CLI; no scores for partial dispatched roles."""
    need(route in ("inline", "workspace"), "unknown route")
    keys = {scoring.key(row) for row in rows}
    raw = scoring.index_predictions(raw_records)
    need(
        len(keys) == len(rows) == 64 and keys == set(predictions) == set(raw),
        "not the complete planned 64-cell role: no terminal judgement",
    )
    score = scoring.score(rows, predictions)
    tags = failure_tags.describe_binary_bank(rows, predictions)
    gold_by_cell = {scoring.key(r): r for r in rows}
    seen, examples = set(), []
    for r in tags["cells"]:
        k = scoring.key(r)
        stratum = (r["family"], r["group_id"], r["tag"])
        if r["tag"] == "exact" or stratum in seen:
            continue
        seen.add(stratum)
        literal = raw[k]
        examples.append(
            {
                **r,
                "question": gold_by_cell[k]["question"],
                "text": literal["text"],
                "token_ids": literal["token_ids"],
                "stop_reason": literal["stop_reason"],
            }
        )
    groups = []
    for detail in score["group_details"]:
        passed = [label for label, item in detail["layouts"].items() if item["joint"]]
        groups.append({**detail, "passing_layouts": passed, "any_joint_layout": bool(passed)})
    need(
        set(score["families"]) == {"intersections", "revisions"}
        and all(v["groups"] == 2 for v in score["families"].values()),
        "unexpected group census",
    )
    passing = sum(g["any_joint_layout"] for g in groups)
    # Expose concentration, not a post-hoc threshold for choosing a favourable layout.
    family_layouts = {
        f: [k for k, v in family["layouts"].items() if v["joint"]]
        for f, family in score["families"].items()
    }
    actual_status = score["total"]["status_counts"]
    need(not actual_status["missing"] and not actual_status["invalid"], "invalid completed census")
    return {
        "observed_route": route,
        "rows": len(rows),
        "total": score["total"],
        "families": score["families"],
        "groups": groups,
        "contextual_counts": tags["tags"],
        "contextual_by_family_role": tags["by_family_role"],
        "illustrative_nonexact": examples,
        "example_policy": "First nonexact by sorted cell key for each family/group/context tag.",
        "stage_a_screen": {
            "applicable": route == "inline",
            "groups_with_at_least_one_joint_layout": passing,
            "groups_denominator": len(groups),
            "family_layouts_with_at_least_one_joint_group": family_layouts,
            "disposition": (
                "NOT_APPLICABLE_WORKSPACE_DESCRIPTION"
                if route != "inline"
                else "NUMERIC_SCREEN_MET_INSPECT_LAYOUT_AND_FORMAT_BEFORE_B"
                if passing == 4
                else "HOLD_B_INLINE_JOINT_NOT_OBSERVED_IN_EVERY_GROUP"
            ),
            "off_format": tags["tags"]["off_format"],
            "non_color_word": tags["tags"]["non_color_word"],
            "cap": tags["tags"]["cap"],
            "meaning": "All 4 groups must pass at least one layout; review layout concentration "
            "and recurring formatting separately. Not a launch decision or binding claim.",
        },
    }


def check_execution_journals(folder, terminal, records):
    def obj(name):
        return rc._json((folder / name).read_bytes())

    needed = {
        "BODY_BEFORE.json",
        "BODY.json",
        "ADMISSION.json",
        "RESOURCES.jsonl",
        "ALLOCATOR.jsonl",
    }
    need(needed <= terminal["files"].keys(), "execution journals missing")
    start, before, body, admit = (
        obj(n) for n in ("STARTED.json", "BODY_BEFORE.json", "BODY.json", "ADMISSION.json")
    )
    plan = rc._json((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    need(
        all(
            start[k] == terminal[k]
            for k in ("route", "source_commit", "source_tree", "split_sha256", "cd_seal_sha256")
        )
        and start["cut"] == (4 if terminal["route"] == "workspace" else None)
        and start["planned"] == 64
        and start["no_retry"] is True,
        "STARTED lineage",
    )
    need(
        before["sha256"] == body["before"] == body["after"] == rc.BASE_SHA
        and body["equal"] is True
        and before["graph"]["cache"] == "disabled",
        "body journals",
    )
    limits = plan["resources"]
    need(
        admit["runtime"] == plan["expected_runtime"]
        and admit["limits"] == limits
        and admit["repository"] == "mistralai/Mistral-7B-Instruct-v0.3"
        and admit["snapshot"] == "c170c708c41dac9275d15a8fff4eca08d52bab71",
        "runtime admission",
    )
    samples = rc._rows((folder / "RESOURCES.jsonl").read_bytes())
    allocator = rc._rows((folder / "ALLOCATOR.jsonl").read_bytes())
    phases = ["before_body_hash"]
    for i, r in enumerate(records):
        phases.append(f"cell:{i}")
        phases.extend(f"generation:{step}" for step in range(len(r["token_ids"])))
    phases.extend(("after_generation", "complete"))
    need([s["phase"] for s in samples] == phases, "resource journal coverage")
    need(
        [a["phase"] for a in allocator] == [p for p in phases if p.startswith("generation:")]
        and all(a["allocated_before"] == a["allocated_after"] for a in allocator),
        "allocator journal coverage or live allocation changed",
    )
    admission = admit["resources"]
    for i, s in enumerate([admission, *samples]):
        initial = i == 0
        need(
            s["uuid"] == admission["uuid"]
            and set(s["clients"]) <= {start["pid"]}
            and s["free"] >= 2**30 * limits["admission_free_gib" if initial else "abort_free_gib"]
            and s["available"]
            >= 2**30
            * limits["host_admission_available_gib" if initial else "host_abort_available_gib"]
            and s["disk"] >= 2**30 * limits["disk_free_gib"],
            "resource floor/foreign client",
        )
    elapsed = [s["elapsed"] for s in samples]
    need(
        elapsed == sorted(elapsed)
        and 0 <= elapsed[0] <= elapsed[-1] <= limits["max_elapsed_seconds"],
        "elapsed resource limit",
    )
    return {
        "sampled_generation_steps": len(allocator),
        "elapsed_to_final_guard_s": elapsed[-1],
        "minimum_gpu_free_bytes": min(s["free"] for s in samples),
        "minimum_host_available_bytes": min(s["available"] for s in samples),
        "minimum_disk_free_bytes": min(s["disk"] for s in samples),
        "base_before_after_sha256": body["before"],
    }


def replay(folder, route, tokenizer, source, cd_seal):
    seal = cd_seal.read_bytes()
    cd_digest = digest(seal)
    terminal = verified_terminal(folder, route, source, git_tree(source), cd_digest)
    manifest = (folder / "MANIFEST.json").read_bytes()
    raw = (folder / "ROWS.jsonl").read_bytes()
    # Re-hash the same byte strings given to adapt, even if files were replaced during reading.
    need(
        digest(raw) == terminal["raw_rows_sha256"]
        and digest(manifest) == terminal["manifest_sha256"],
        "closed bytes changed during replay",
    )
    rows, predictions = rc.adapt(tokenizer, route=route, manifest_bytes=manifest, raw_rows=raw)
    records = rc._rows(raw)
    journal = check_execution_journals(folder, terminal, records)
    result = describe(rows, predictions, records, route)
    return {
        "schema": "v27_binding_closed_calibration_read_v1",
        "source_commit": source,
        "cd_seal_sha256": cd_digest,
        "terminal_sha256": digest((folder / "FINISHED.json").read_bytes()),
        "manifest_sha256": digest(manifest),
        "rows_sha256": digest(raw),
        "report": result,
        "execution_journals": journal,
        "claim_ceiling": "Verification is of receipts, not independent observation of the physical "
        "forward. Old bank cannot establish required evidence use.",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bundle", type=Path, required=True)
    p.add_argument("--route", choices=("inline", "workspace"), required=True)
    p.add_argument("--source-commit", required=True)
    p.add_argument("--cd-seal", type=Path, required=True)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument(
        "--write", type=Path, help="Optional, exclusive output outside the closed bundle"
    )
    args = p.parse_args()
    if args.write:
        need(
            not args.write.resolve().is_relative_to(args.bundle.resolve()),
            "never write analysis into the closed bundle",
        )
    result = replay(args.bundle, args.route, args.tokenizer, args.source_commit, args.cd_seal)
    raw = json.dumps(result, indent=2, sort_keys=True, allow_nan=False, ensure_ascii=False) + "\n"
    if args.write:
        with args.write.open("x", encoding="utf-8", newline="\n") as f:
            f.write(raw)
    else:
        print(raw, end="")


if __name__ == "__main__":
    main()
