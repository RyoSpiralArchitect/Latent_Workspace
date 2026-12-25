"""Counterexamples and physical/logical accounting; no acquisition."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
import score_v27_station as read
import stress_v27_station as stress
import v27_station_rectangle as st


@pytest.fixture(scope="module")
def panel(tmp_path_factory):
    path = Path(os.environ["V27_TOKENIZER"])
    tasks, labels = st.material(path)
    pins = json.loads((st.HERE / "STATION_02.json").read_bytes())
    d = tmp_path_factory.mktemp("station")
    assert (
        st.sha(st.pack(tasks)) == pins["prompts"] and st.sha(st.pack(labels)) == pins["answer_key"]
    )
    assert st.sha(Path(st.__file__).read_bytes()) == pins["generator"]
    assert st.verify_views(tasks, labels)["unique_prompts"] == 15360
    assert st.input_twins(tasks, labels) == pins["logical_input_twins"]
    little, tags = st.subset(tasks, labels)
    assert st.sha(little) == pins["pilot"]["prompts"]
    labels_file = d / "offline.jsonl"
    labels_file.write_bytes(tags)
    key = read.read_labels(labels_file, True)
    return labels, key, st.tokenizer(path), labels_file, path


def test_grid():
    st.check_separation()
    s = st.structure()
    assert s["logical_records"] == 1024 and s["physical_records"] == 768
    assert len(s["cells"]) == 4 and set(s["cells"].values()) == {128}
    assert len(s["directions"]) == len(s["slots"]) == 16
    assert sum(st.pilot(r) for r in st.records()) == 32
    for _, _, _, _, _, word in st.inputs():
        assert word in (*st.WORDS, *"".join(st.PLATFORMS))


def test_physical_census(panel):
    labels, _, tok, _, _ = panel
    answers = [
        dict(key=k, token_ids=[x["answer_id"], 2], stop_reason="eos") for k, x in labels.items()
    ]
    doc = read.report(labels, answers, tok, False)
    assert doc["inline_to_workspace"]["all"]["both_right"] == 3072
    for x in doc["routes"].values():
        assert {k: v["joint"]["bare"] for k, v in x["triples"].items()} == dict(
            all=3072, distinct=1792, shared_target=640, shared_wrong=640
        )
        assert x["edits"]["all"]["all_components"]["bare"] == 512
        assert x["edits"]["all"]["composed_stable"]["bare"] == 1536
        axes = x["physical_pairs"]
        assert (
            axes["target_order:different"]["bare"] == axes["bystander_order:same"]["bare"] == 1536
        )
        for field in ("links", "tags", "train"):
            assert axes[field + ":different"]["bare"] == 1216
            assert axes[field + ":same"]["bare"] == 320


def test_traps(panel):
    _, labels, tok, _, _ = panel
    report = stress.stress(labels, tok)
    assert report == json.loads((st.HERE / "COUNTEREXAMPLES.json").read_bytes())
    d = report["per_route"]
    assert d["key"]["whole"] == d["key"]["all_components"] == 16
    assert d["opposite_address"]["bare"] == 32 and d["opposite_address"]["whole"] == 0
    assert d["opposite_both"]["bare"] == 32 and not d["opposite_both"]["change"]
    assert d["replay_before"]["bare"] == 112 and not d["replay_before"]["change"]
    assert d["write_everywhere"]["change"] == 16 and not d["write_everywhere"]["stable"]
    assert d["wrong_link"]["whole"] == 16 and not d["wrong_link"]["all_components"]
    assert d["case_only"]["bare"] == 128 and not d["case_only"]["literal"]

    assert (
        d["correct_then_cap"]["first"] == d["correct_then_cap"]["caps"] == 128
        and not d["correct_then_cap"]["bare"]
    )
    assert d["missing_composed"]["missing"] == 128 and not d["missing_composed"]["whole_observed"]


def test_four_cell_aliases(panel):
    _, labels, tok, _, _ = panel
    census = read.cells.inputs()
    assert census == json.loads((st.HERE / "CELLS.json").read_bytes())
    assert census["x2"]["edited_both_unique"] == 0
    assert census["x2"]["stable_both_unique"] == 32
    assert census["x2"]["opposite_both"] == 128
    assert sum(i["n"] for i in census["full"].values()) == 3072
    for rule in ("opposite_both", "missing_composed", "case_only", "correct_then_cap"):
        data = read.report(labels, stress.fixture(labels, rule), tok, True)
        for side in data["routes"].values():
            groups = side["source_cells"]
            assert {k: {"n": v["n"]} for k, v in groups.items()} == census["pilot"]
            for group in groups.values():
                assert sum(n for k, n in group.items() if k != "n") == group["n"]
            if rule == "opposite_both":
                assert groups["TD"]["TD"] == groups["NO+TD"]["TD"] == 16
                assert groups["distinct"]["D"] == 32
            elif rule == "missing_composed":
                assert all(g["missing"] == g["n"] for g in groups.values())
            elif rule == "case_only":
                assert groups["distinct"]["T"] == 32 and groups["ND+TO"]["TO"] == 16
            else:
                assert all(g["other_or_format"] == g["n"] for g in groups.values())


def test_missing_and_faults(panel):
    _, labels, tok, _, _ = panel
    rows = stress.fixture(labels, "key")
    i = next(i for i, x in enumerate(rows) if labels[x["key"]]["kind"] == "composed")
    rows.pop(i)
    trial = read.report(labels, rows, tok, True)
    assert (
        trial["status"] == "INCOMPLETE"
        and trial["inline_to_workspace"]["all"]["missing_either"] == 1
    )
    for bad in (
        rows[0],
        dict(rows[0], key="alien"),
        dict(rows[0], token_ids=[2, 3]),
        dict(rows[0], stop_reason="length"),
    ):
        with pytest.raises(ValueError):
            read.loaded(labels, [bad, *rows], tok)
    for bad in ([1, 2, 2], [True, 2], [], [42], [32768, 2]):
        with pytest.raises(ValueError):
            read.loaded(labels, [dict(rows[0], token_ids=bad)], tok)


def test_isolated_entry(panel, tmp_path):
    _, labels, _, labels_file, path = panel
    answers = tmp_path / "synthetic.jsonl"
    answers.write_bytes(
        b"".join(st.canonical(x) + b"\n" for x in stress.fixture(labels, "replay_before"))
    )
    output = tmp_path / "scores.json"
    cmd = [
        sys.executable,
        "-I",
        "-B",
        str(Path(read.__file__)),
        "--pilot",
        "--tokenizer",
        str(path),
        "--labels",
        str(labels_file),
        "--answers",
        str(answers),
        "--answers-sha256",
        st.sha(answers.read_bytes()),
        "--out",
        str(output),
    ]
    subprocess.run(cmd, check=True, capture_output=True)
    assert (
        json.loads(output.read_bytes())["routes"]["workspace"]["unique"]["composed"]["bare"] == 112
    )
    assert subprocess.run(cmd, capture_output=True).returncode != 0
    with pytest.raises(ValueError, match="key drift"):
        read.read_labels(labels_file, False)
