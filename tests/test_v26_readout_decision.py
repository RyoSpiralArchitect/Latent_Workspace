"""Offline passage rows/contrasts to V26's frozen decision, never a partial winner."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v26_readout_decision as rd  # noqa: E402


def items(prefix, n=4):
    return [{"id": f"{prefix}:{i}", "group": f"{prefix}-component-{i // 2}"} for i in range(n)]


def records(task, rows, routes):
    out = []
    for i, row in enumerate(rows):
        for route, cut in routes:
            # Same item fixed across every cell; odd questions have positive labels.
            correct = bool(i % 2) if route == "wrong" else route == "right" or i == 0
            metrics = (
                dict(label=i % 2, predicted=i % 2 if correct else 1 - i % 2, correct=correct)
                if task == "boolq"
                else dict(
                    f1=float(correct),
                    exact=float(correct),
                    contains=float(correct),
                    answer=f"word{i}",
                    answer_words=1,
                )
            )
            out.append(dict(id=row["id"], route=route, cut=cut, **metrics))
    return out


def test_counts_distinguish_right_repairs_from_wrong_degradation():
    rows = items("q")
    rec = records("boolq", rows, rd.schema("boolq", 4))
    out = rd.diag(rec, [r["id"] for r in rows], "boolq", 4)
    block = out["metrics"]["accuracy"]
    assert block["right_minus"]["wrong"] == 0.5
    assert block["right_vs_other_counts"]["wrong"] == dict(
        right_only=2, other_only=0, both=2, neither=0
    )
    assert out["outputs"]["right_yes"] == 2


def test_compiles_aligned_main_and_disjoint_replication_without_reading_golds_from_reserve():
    main_items = {t: items(t) for t in rd.TASKS}
    panel_items = {t: items(f"{t}-train") for t in rd.TASKS}
    frozen = {t: records(t, main_items[t], rd.schema("boolq", 4)) for t in rd.TASKS}
    main = {
        x: {t: records(t, main_items[t], rd.schema(t, c)) for t in rd.TASKS}
        for x, c in rd.CUT.items()
    }
    panel = {
        x: {t: records(t, panel_items[t], rd.schema(t, c, True)) for t in rd.TASKS}
        for x, c in rd.CUT.items()
    }
    args = dict(
        main_items=main_items, panel_items=panel_items, frozen=frozen, main=main, panel=panel
    )
    out = rd.compile_cells(**args)
    assert out["clusters"]["squad"] == [x["group"] for x in main_items["squad"]]
    assert out["replication"]["boolq"]["clusters"] == [x["group"] for x in panel_items["boolq"]]
    assert out["arms"]["B"]["outputs"]["boolq"]["values"] == [0, 1, 0, 1]
    assert "complete" not in out["arms"]["A"]
    # An otherwise-unused cross-cut cell missing is G0-relevant.
    main["A"]["boolq"].pop()
    with pytest.raises(ValueError, match="missing or extra"):
        rd.compile_cells(**args)


def test_duplicate_extra_inconsistent_or_invalid_cell_refused():
    rows = items("q")
    ids = [r["id"] for r in rows]
    good = records("boolq", rows, rd.schema("boolq", 8))
    with pytest.raises(ValueError, match="Duplicate cell"):
        rd.check_matrix(good + [good[-1]], ids, "boolq", 8)
    with pytest.raises(ValueError, match="missing or extra"):
        rd.check_matrix([*good, {**good[-1], "cut": 6}], ids, "boolq", 8)
    good[-1]["correct"] = not good[-1]["correct"]
    with pytest.raises(ValueError, match="disagree"):
        rd.check_matrix(good, ids, "boolq", 8)
    with pytest.raises(ValueError, match="f1 score"):
        rd.score({"f1": float("nan")}, "f1")


def sentinel(bad=0):
    return dict(
        schema="v26-phase-a-replay-sentinel-1",
        phase_a_finished_sha256=rd.TERMINAL_SHA,
        match=not bad,
        tasks={
            "boolq": dict(cells=256, matched=256 - bad, mismatched=bad),
            "squad": dict(cells=64, matched=64, mismatched=0),
        },
    )


def test_missing_preservation_never_means_pass_or_scientific_neither():
    out = rd.frozen_rule_after_g0(
        {}, verified_training={}, verified_preservation={}, sentinel=sentinel()
    )
    assert out == dict(
        status="INCOMPLETE_READOUT", winner=None, missing=["A_preservation", "B_preservation"]
    )
    assert rd.sentinel_match(sentinel(1)) is False
    partial = sentinel()
    partial["tasks"]["squad"].update(cells=63, matched=63)
    with pytest.raises(ValueError, match="census"):
        rd.sentinel_match(partial)


def test_reference_matches_fixed_records_not_ft():
    r = rd.reference_report()
    assert r["scope"] == "FROZEN_HOST_DESCRIPTIVE_NOT_TRAINED_READOUT"
    assert r["winner"] is None and not r["trained"] and r["missing_trained_arms"] == ["A", "B"]
    assert r["own_cut_reference"]["A"]["boolq"]["metrics"]["accuracy"]["right_vs_other_counts"][
        "wrong"
    ] == dict(right_only=944, other_only=165, both=1771, neither=390)
    assert r["own_cut_reference"]["B"]["squad"]["metrics"]["f1"]["means"]["right"] == pytest.approx(
        0.3587751462
    )


def test_phase_a_terminal_forgery_rejected(tmp_path):
    (tmp_path / "FINISHED.json").write_text(json.dumps({"status": "PASS"}))
    with pytest.raises(ValueError, match="Phase A terminal"):
        rd.load_phase_a(tmp_path)


def test_four_bound_passage_streams_required_even_for_descriptive_read(tmp_path, monkeypatch):
    import hashlib

    monkeypatch.setattr(rd, "MAIN", {t: 4 for t in rd.TASKS})
    monkeypatch.setattr(rd, "PANEL", {t: 4 for t in rd.TASKS})
    receipt = dict(
        status="PASSAGE_CELLS_COMPLETE_NOT_G0_OR_QUALITY",
        schema="v26-passage-readout-1",
        arm="A",
        own_cut=4,
        files={},
    )
    ordered = {}
    for task in rd.TASKS:
        for split in ("main", "replication"):
            stem = split + "_" + task
            rows = items(task if split == "main" else task + "-train")
            if split == "main":
                ordered[task] = [i["id"] for i in rows]
            cells = records(task, rows, rd.schema(task, 4, split == "replication"))
            data = b"".join((json.dumps(q) + "\n").encode() for q in cells)
            filename = stem + ".jsonl"
            (tmp_path / filename).write_bytes(data)
            receipt["files"][stem] = dict(
                file=filename,
                items=4,
                cells=len(cells),
                bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
            )
    (tmp_path / "PASSAGE.json").write_text(json.dumps(receipt))
    result, _ = rd.load_arm(tmp_path, "A", ordered)
    assert len(result["squad"]) == 4 * 5
    with (tmp_path / "replication_squad.jsonl").open("ab") as f:
        f.write(b" ")
    with pytest.raises(ValueError, match="stream hash"):
        rd.load_arm(tmp_path, "A", ordered)


def test_decision_passes_real_arm_share_keys_and_measured_sentinel_disagreement(monkeypatch):
    from latent_workspace import depth_decision as dd

    # Test the G0-to-rule handoff independently of the rule's tested statistics.
    meta = json.loads((rd.ROOT / "configs/v26/phase_b_rows_20261202/MANIFEST.json").read_bytes())
    a = meta["audit"]["panel"]
    blocks = dict(
        arms={x: {} for x in rd.CUT},
        replication={
            t: dict(
                ids=list(range(a[t]["items"])),
                clusters=[i % a[t]["groups"] for i in range(a[t]["items"])],
            )
            for t in rd.TASKS
        },
    )
    training = dict(
        status="V26_PHASE_B_ARMS_32_EACH_COMPLETE_NOT_QUALITY",
        completed_roles=["arm_A", "arm_B"],
        native_weight_updates=64,
        summary={"world_gradient_share": {"A": 0.2, "B": 0.35}},
    )
    p = {
        x: {
            "completed_panels": list(rd.REQUIRED_PANELS),
            "numbers": dict.fromkeys(dd.PRESERVATION_KEYS, 1),
        }
        for x in rd.CUT
    }
    monkeypatch.setattr(
        dd, "phase_b_decision", lambda data, criterion, b: (data, criterion["schema"], b)
    )
    out, schema, b = rd.frozen_rule_after_g0(
        blocks, verified_training=training, verified_preservation=p, sentinel=sentinel(1)
    )
    assert out["arms"]["B"]["world_gradient_share"] == 0.35 and out["sentinel_match"] is False
    assert schema == dd.SCHEMA and b == 8
