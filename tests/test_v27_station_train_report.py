"""Full literal replay from evidence; no model or private vectors in these tests."""

import json
import os
from pathlib import Path

import pytest
import report_v27_station_train as report


def test_literal_replay_and_cohort():
    data = report.checked(Path(os.environ["V27_TOKENIZER"]), report.HERE)
    for name, blob in data.items():
        assert (report.HERE / name).read_bytes() == blob
    out = json.loads(data["LITERALS.json"])
    assert out["answers"] == 2560
    assert out["robust"]["direct/lines"]["n"] == out["robust"]["composed/lines"]["n"] == 64
    assert out["train"]["direct/all"]["bare"]["paired"] == 256
    table = json.loads(data["SURFACE.json"])
    assert len(table["pilot_losses"]) == 22
    assert all(set(row["workspace"]) == set("ABCD") for row in table["pilot_losses"])
    assert data["READING.md"].count(b"| workspace |") == 320


def test_surface_direction_and_extra_not_only_case():
    u = dict(
        kind="direct",
        outer_before=True,
        upper_before=True,
        slot=0,
        train_first_before=False,
        entity=0,
        id_set=0,
        pilot="log",
        inline=list("ABCD"),
        workspace=list("abcd"),
    )
    assert [report.site(u, i) for i in range(4)] == ["00", "10", "00", "10"]
    obs = {
        k: dict(
            key=k,
            first=True,
            bare=True,
            literal=True,
            cap=False,
            text="word",
            desired="word",
            token_ids=[9, 2],
            first_id=9,
        )
        for k in "abcdABCD"
    }
    obs["c"].update(bare=False, literal=False, text="word more", token_ids=[9, 10, 2])
    obs["d"].update(literal=False, text="Word", token_ids=[8, 2], first_id=8)
    out, loss = report.surface([u], obs)
    assert not loss
    pair = out["train_only"]["direct/workspace/all"]
    assert pair["first_status_change"] == 0 and pair["first_id_change"] == 1
    assert (
        pair["changed_reply"] == 2
        and pair["same_first_changed_reply"] == pair["case_only_reply_change"] == 1
    )
    assert out["correct_starts_with_extra"][0]["train_position"] == "first"
    assert out["cells"]["direct/workspace/00"]["first_not_bare"] == 1
    assert out["cells"]["direct/workspace/10"]["case_only"] == 1


def test_no_counter_drift_or_silent_omission():
    report.verify_subset({"a": {"ok": 20}}, {"a": {"ok": 20, "cap": 5}})
    for altered in ({"a": {}}, {"a": {"ok": 21}}):
        with pytest.raises(ValueError):
            report.verify_subset({"a": {"ok": 20}}, altered)
