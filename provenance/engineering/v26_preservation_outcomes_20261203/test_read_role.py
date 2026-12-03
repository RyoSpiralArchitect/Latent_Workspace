"""Mac-only no-model fixtures: preserve IDs, exact literals, and exclusive terminal custody."""

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_role as r


@pytest.mark.parametrize("panel", ("comparison", "mmlu_pro"))
def test_historical_self_control(panel):
    baseline = r.stage.pre.BASE[panel]
    end = json.loads(r.bound.checked_file(baseline / "FINISHED.json", r.stage.BASE_ENDS[panel]))
    groups = []
    for name, spec in r.PANELS[panel].items():
        rows = r.bound.rows(r.bound.bound(baseline, end, name))
        summary, literals = r.paired_artifact(rows, list(reversed(rows)), name, spec)
        assert summary["paired"]["net_loss"] == 0 and summary["paired"]["gained"] == 0
        if literals:
            assert (
                summary["literals"]["same_token_ids"]
                == summary["literals"]["same_text"]
                == len(rows)
            )
            assert all(x["base"]["text"] == x["trained"]["text"] for x in literals)
        groups.extend(literals)
    assert len(groups) == {"comparison": 216, "mmlu_pro": 28}[panel]


def test_changed_seed_or_prompt_fails():
    baseline = r.stage.pre.BASE["comparison"]
    rows = r.bound.rows((baseline / "free.jsonl").read_bytes())
    for field in ("seed", "prompt"):
        edited = copy.deepcopy(rows)
        edited[0][field] = 0 if field == "seed" else "a different question"
        with pytest.raises(ValueError):
            r.paired_artifact(rows, edited, "free.jsonl", r.PANELS["comparison"]["free.jsonl"])


def test_role_rejects_unfinished_or_changed_terminal(tmp_path):
    f = tmp_path / "comparison_A"
    f.mkdir()
    with pytest.raises(FileNotFoundError):
        r.report(f, "comparison_A", "a" * 64, "b" * 64)
    (f / "FINISHED.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="Hash mismatch"):
        r.report(f, "comparison_A", "a" * 64, "b" * 64)


def test_local_fixture_end_to_end_and_target_tamper(tmp_path):
    """Invented role receipts in pytest's temp directory; base-vs-self by design."""
    role = "mmlu_pro_A"
    out = tmp_path / role
    out.mkdir()
    base = r.stage.pre.BASE["mmlu_pro"]
    write = r.stage.ex.write_new
    for name in ("direct.jsonl", "reasoning.jsonl", "INPUT_MANIFEST.json"):
        (out / name).write_bytes((base / name).read_bytes())
    write(
        out / "WEIGHT_IDENTITY.json",
        dict(before=r.stage.pre.NATIVE["A"], after=r.stage.pre.NATIVE["A"], equal=True),
    )
    write(
        out / "RESTORE.json",
        dict(
            exact=True,
            arm="arm_A",
            cut=4,
            checkpoint=dict(completed_steps=32, sha256=r.bound.WEIGHTS["A"]),
        ),
    )
    write(
        out / "PRIMARY_CHAIN.json",
        dict(
            primary_terminal_sha256="b" * 64,
            primary_source_commit=r.stage.PRIMARY_SOURCE,
            primary_plan_sha256=r.stage.PRIMARY_PLAN,
            primary_seal_sha256=r.stage.PRIMARY_SEAL,
            training_raw_terminal_sha256=r.stage.primary.HASHES["raw/FINISHED.json"],
            training_terminal_sha256=r.bound.TRAIN,
        ),
    )
    write(
        out / "STARTED.json",
        dict(
            role=role, seal={"source_commit": r.SOURCE}, plan=r.stage.ex.read(r.ROOT / r.stage.PLAN)
        ),
    )
    write(
        out / "FINISHED.json",
        dict(
            files=r.stage.ex.manifest(out),
            role=role,
            status=r.stage.STATUS[role],
            new_sequences=28,
            native_weight_updates=0,
        ),
    )
    pin = r.stage.ex.digest(out / "FINISHED.json")
    obs, pairs = r.report(out, role, pin, "b" * 64)
    groups = obs["matched_28_direct_vs_reasoning"]
    assert len(pairs) == 28 and all(x["base"] == x["trained"] for x in pairs)
    assert (
        groups["base"] == groups["trained"]
        and sum(groups["base"][k] for k in ("both_correct", "direct_only")) == 12
    )
    assert groups["base"]["unparsed"] == 9
    (out / "reasoning.jsonl").write_bytes(b"{}")
    with pytest.raises(ValueError, match="Hash mismatch"):
        r.report(out, role, pin, "b" * 64)
