"""No model. Synthetic closures exercise both a green and a misleading aggregate screen."""

import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_binding_calibration as read  # noqa: E402

SOURCE = "a" * 40
TREE = "b" * 40
CD = "c" * 64


def bank():
    return read.rc._rows((read.rc.DEV / "CALIBRATION.jsonl").read_bytes())


def example_records(rows, policy):
    predictions, records = {}, []
    for r in rows:
        text = policy(r)
        k = read.scoring.key(r)
        ids = r["target_ids"] if text == r["gold"] else [1, 2]
        pred = {"text": text, "stop": "eos"}
        record = {
            **dict(zip(read.scoring.FIELDS, k, strict=True)),
            "text": text,
            "token_ids": ids,
            "stop_reason": "eos",
        }
        predictions[k] = pred
        records.append(record)
    return predictions, records


def test_oracle_and_route_specific_decision():
    rows = bank()
    pred, records = example_records(rows, lambda r: r["gold"])
    result = read.describe(rows, pred, records, "inline")
    screen = result["stage_a_screen"]
    assert screen["groups_with_at_least_one_joint_layout"] == 4
    assert screen["disposition"].startswith("NUMERIC_SCREEN_MET")
    assert result["total"]["status_counts"]["exact_eos"] == 64
    assert not result["illustrative_nonexact"]
    assert not read.describe(rows, pred, records, "workspace")["stage_a_screen"]["applicable"]


def test_no_cross_group_pooling_and_literal_not_trimmed():
    rows = bank()

    # 60/64 exact: exactly one failure in each layout of ONE group.
    def policy(r):
        miss = (
            r["group_id"] == rows[0]["group_id"]
            and r["question_role"] == "changed"
            and not r["side"]
        )
        return r["gold"] + " " if miss else r["gold"]

    pred, records = example_records(rows, policy)
    report = read.describe(rows, pred, records, "inline")
    assert report["total"]["status_counts"]["exact_eos"] == 60
    screen = report["stage_a_screen"]
    assert screen["groups_with_at_least_one_joint_layout"] == 3
    assert screen["disposition"].startswith("HOLD_B")
    assert screen["off_format"] == 4
    ex = report["illustrative_nonexact"]
    assert len(ex) == 1 and ex[0]["text"].endswith(" ") and ex[0]["stop_reason"] == "eos"
    assert ex[0]["token_ids"] == [1, 2]


def test_necessary_screen_does_not_conceal_position_concentration():
    rows = bank()
    pred, records = example_records(
        rows, lambda r: "unknown" if r["subject_order"] or r["value_order"] else r["gold"]
    )
    result = read.describe(rows, pred, records, "inline")
    assert (
        result["stage_a_screen"]["disposition"]
        == "NUMERIC_SCREEN_MET_INSPECT_LAYOUT_AND_FORMAT_BEFORE_B"
    )
    assert all(g["passing_layouts"] == ["s0_v0"] for g in result["groups"])
    assert result["contextual_counts"]["non_color_word"] == 48


def test_incomplete_not_a_completed_failure_or_success():
    rows = bank()
    pred, records = example_records(rows, lambda r: r["gold"])
    with pytest.raises(ValueError, match="complete planned"):
        read.describe(rows, pred, records[1:], "inline")
    with pytest.raises(ValueError, match="duplicate"):
        read.describe(rows, pred, records + [records[0]], "inline")


def fake_close(d, *, raw=b"raw\n", manifest=b"{}\n"):
    artifacts = {"STARTED.json": b"{}\n", "ROWS.jsonl": raw, "MANIFEST.json": manifest}
    for name, data in artifacts.items():
        (d / name).write_bytes(data)
    t = dict(
        status="V27_BINDING_CALIBRATION_COMPLETE",
        source_commit=SOURCE,
        source_tree=TREE,
        cd_seal_sha256=CD,
        route="inline",
        completed=64,
        updates=0,
        split_sha256=read.rc.SPLIT_SHA,
        raw_rows_sha256=read.digest(raw),
        manifest_sha256=read.digest(manifest),
        files={k: {"bytes": len(v), "sha256": read.digest(v)} for k, v in artifacts.items()},
    )
    (d / "FINISHED.json").write_text(json.dumps(t))
    return t


@pytest.mark.parametrize(
    "poison",
    [
        "truncated",
        "index",
        "extra",
        "failed",
        "source",
        "cd",
        "route",
        "false_zero",
        "symlink",
        "duplicate_json",
        "ledger_drift",
        "premature",
    ],
)
def test_terminal_or_file_integrity_is_not_an_outcome(tmp_path, poison):
    terminal = fake_close(tmp_path)
    assert read.verified_terminal(tmp_path, "inline", SOURCE, TREE, CD) == terminal
    if poison == "truncated":
        (tmp_path / "ROWS.jsonl").write_bytes(b"ra")
    if poison == "extra":
        (tmp_path / "late.log").write_bytes(b"x")
    if poison == "failed":
        (tmp_path / "FAILED.json").write_bytes(b"{}")
    if poison == "symlink":
        (tmp_path / "row_alias").symlink_to(tmp_path / "ROWS.jsonl")
    end = tmp_path / "FINISHED.json"
    if poison in {"index", "source", "cd", "route", "false_zero", "ledger_drift", "premature"}:
        if poison == "index":
            terminal["manifest_sha256"] = "e" * 64
        elif poison == "source":
            terminal["source_tree"] = "d" * 40
        elif poison == "cd":
            terminal["cd_seal_sha256"] = "d" * 64
        elif poison == "route":
            terminal["route"] = "workspace"
        elif poison == "false_zero":
            terminal["updates"] = False
        elif poison == "premature":
            terminal["completed"] = 63
        else:
            del terminal["files"]["STARTED.json"]
        end.write_text(json.dumps(terminal))
    if poison == "duplicate_json":
        end.write_text('{"status":"oops",' + json.dumps(terminal)[1:])
    with pytest.raises(ValueError):
        read.verified_terminal(tmp_path, "inline", SOURCE, TREE, CD)


def journals(d, end, recs):
    plan = read.rc._json((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    start = {
        k: end[k]
        for k in ("route", "source_commit", "source_tree", "split_sha256", "cd_seal_sha256")
    }
    sample = dict(
        clients=[], uuid="synthetic", free=32 * 2**30, available=160 * 2**30, disk=60 * 2**30
    )
    data = {
        "STARTED.json": start | dict(planned=64, pid=5, cut=None, no_retry=True),
        "BODY_BEFORE.json": dict(sha256=read.rc.BASE_SHA, graph={"cache": "disabled"}),
        "BODY.json": dict(before=read.rc.BASE_SHA, after=read.rc.BASE_SHA, equal=True),
        "ADMISSION.json": dict(
            limits=plan["resources"],
            runtime=plan["expected_runtime"],
            resources=sample,
            repository="mistralai/Mistral-7B-Instruct-v0.3",
            snapshot="c170c708c41dac9275d15a8fff4eca08d52bab71",
        ),
    }
    artifacts = {k: read.rc.form.canonical(v) for k, v in data.items()}
    phases = ["before_body_hash"]
    for i, r in enumerate(recs):
        phases.append(f"cell:{i}")
        phases.extend(f"generation:{s}" for s in range(len(r["token_ids"])))
    phases.extend(("after_generation", "complete"))
    artifacts["RESOURCES.jsonl"] = b"".join(
        read.rc.form.canonical(sample | dict(phase=p, elapsed=i)) + b"\n"
        for i, p in enumerate(phases)
    )
    artifacts["ALLOCATOR.jsonl"] = b"".join(
        read.rc.form.canonical(dict(phase=p, allocated_before=1, allocated_after=1)) + b"\n"
        for p in phases
        if p.startswith("generation:")
    )
    for name, raw in artifacts.items():
        (d / name).write_bytes(raw)
        end["files"][name] = {"bytes": len(raw), "sha256": read.digest(raw)}
    return end


@pytest.mark.parametrize("fault", ["floor", "missing_step", "body", "foreign", "runtime"])
def test_journals_reject_internally_inconsistent_bytes(tmp_path, fault):
    recs = [{"token_ids": [3, 2]} for _ in range(64)]
    end = journals(tmp_path, fake_close(tmp_path), recs)
    assert read.check_execution_journals(tmp_path, end, recs)["sampled_generation_steps"] == 128
    name = {
        "floor": "RESOURCES.jsonl",
        "missing_step": "ALLOCATOR.jsonl",
        "body": "BODY.json",
        "foreign": "RESOURCES.jsonl",
        "runtime": "ADMISSION.json",
    }[fault]
    path = tmp_path / name
    entries = read.rc._rows(path.read_bytes())
    if fault == "floor":
        entries[0]["free"] = 0
    elif fault == "missing_step":
        entries.pop()
    elif fault == "body":
        entries[0]["after"] = "stale"
    elif fault == "foreign":
        entries[1]["clients"] = [6]
    else:
        entries[0]["runtime"] = {}
    path.write_bytes(b"".join(read.rc.form.canonical(v) + b"\n" for v in entries))
    with pytest.raises(ValueError):
        read.check_execution_journals(tmp_path, end, recs)


@pytest.mark.skipif(not os.getenv("V27_TOKENIZER"), reason="pinned tokenizer not supplied")
def test_end_to_end_synthetic_inline_64(tmp_path, monkeypatch):
    tokpath = Path(os.environ["V27_TOKENIZER"])
    tok = read.rc.form.tokenizer(tokpath)
    rows = bank()
    receipts = []
    for r in rows:
        prompt = read.rc.form.render(
            "Use only the record. Answer with the code word alone.", r["question"], r["record"]
        )
        receipts.append(
            {
                **{f: r[f] for f in read.scoring.FIELDS},
                "memory_ids": [],
                "query_ids": tok.encode(prompt, add_special_tokens=False).ids,
                "token_ids": r["target_ids"],
                "stop_reason": "eos",
                "text": r["gold"],
                "route": "inline",
                "cut": None,
            }
        )
    raw = b"".join(read.rc.form.canonical(r) + b"\n" for r in receipts)
    manifest = read.rc.form.canonical(
        read.rc._expected("inline") | {"recorded_rows": 64, "raw_rows_sha256": read.digest(raw)}
    )
    bundle = tmp_path / "closed"
    bundle.mkdir()
    terminal = fake_close(bundle, raw=raw, manifest=manifest)
    seal = tmp_path / "test-seal"
    seal.write_bytes(b"synthetic C and D")
    terminal["cd_seal_sha256"] = read.digest(seal.read_bytes())
    journals(bundle, terminal, receipts)
    (bundle / "FINISHED.json").write_text(json.dumps(terminal))
    monkeypatch.setattr(read, "git_tree", lambda _: TREE)
    out = read.replay(bundle, "inline", tokpath, SOURCE, seal)
    assert out["report"]["stage_a_screen"]["groups_with_at_least_one_joint_layout"] == 4
