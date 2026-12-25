"""Use deterministic adversarial rows, never a model, to check pairing and orientation."""

import os
from pathlib import Path

import analyze_v27_booth_original as study
import pytest
import v27_booth_panel as panel


@pytest.fixture(scope="module")
def grid():
    return panel.material(Path(os.environ["V27_TOKENIZER"]))


def test_matched_positions_from_printed_record():
    for k, text, pairs in panel.displays():
        lines = text.splitlines()
        for q, question, target in panel.questions(k, pairs):
            factors = study.factor_cells(k, q)
            name = lines[factors["name_row"]]
            fact = lines[factors["fact_row"] + 2]
            assert name[-2] == fact.split(":")[0][-1]
            if q[0] != "direct":
                assert question.endswith(name.split()[1] + "?")
            if q[0] == "link":
                assert target == name[-2]
            else:
                assert fact.split(": ")[1].removesuffix(".").split(", ")[q[2]] == target


def sentinel(labels):
    for idx, y in reversed(list(labels.items())):
        k, q, r = idx
        guess = q
        if q[0] == "composed" and r == "workspace":
            if not study.factor_cells(k, q)["same_row"]:
                guess = "composed", 1 - q[1], q[2]
        hit = guess == q
        ans = labels[k, guess, r]
        yield (
            idx,
            dict(
                key=y["key"],
                route=r,
                question_id=q,
                factors=k,
                token_ids=[ans["answer_ids"][0], 2],
                target=y["answer"],
                **dict.fromkeys(study.METRICS, hit),
                stop="eos",
                text=ans["answer"],
                origin="target" if hit else "other_same",
                ties=1,
                winner_set=ans["answer_ids"][:1],
                margin=1.0,
                pair_mass=0.8,
                immediate_eos=True,
                requested_case_gap=0.5,
                best_vs_outside=1.0,
            ),
        )


def test_swapped_keys_are_not_hash_joins(grid):
    tasks, labels = grid
    all_rows = dict(sentinel(labels))
    strata = {k: "right" for k, _, _ in panel.displays() if k[7] == 0}
    tables, pairs = study.summary(all_rows, tasks, labels, strata)
    assert len(pairs) == 4096
    joint = tables["joins"]["composed"]["bare"]
    assert joint["joint"] == dict(
        n=256, both=128, neither=0, loss=128, gain=0, reference=256, comparison=128
    )
    assert joint["both_assignments"]["loss"] == 128
    assert joint["protected_losses"]["n"] == 0
    assert tables["joins"]["direct"]["bare"]["both_assignments"]["both"] == 128
    comparison = tables["contrasts"]["composed"]
    assert comparison["all_four"]["bare"]["loss"] == 512
    assert comparison["controls_inline_workspace"]["11"]["bare"]["loss"] == 1024
    assert comparison["direct_to_composed"]["workspace"]["first"]["loss"] == 1024
    w = tables["views"]["workspace"]["composed"]
    assert w["by_alignment"]["0"]["first"] == 0
    assert w["by_alignment"]["1"]["bare"] == 1024
    assert w["ordinal"]["both_positive_miss_first"] == 512
    assert w["link_and_direct"]["11"]["bare"] == 1024
    x = tables["edges"]["workspace"]["link/composed/changed"]
    assert x["same_id"] == x["same_suffix"] == 1024
    assert x["bare"]["gain"] == x["bare"]["loss"] == 512
    assert tables["edges"]["inline"]["link/composed/changed"]["same_id"] == 0
    all_rows.pop(next(iter(all_rows)))
    with pytest.raises(ValueError, match="whole"):
        study.summary(all_rows, tasks, labels, strata)


def test_cannot_replace_a_missed_or_duplicate_decision(tmp_path, grid):
    tasks, labels = grid
    sample = next(sentinel(labels))[1]
    blob = study.encoded(sample)
    file = tmp_path / "projection"
    file.write_bytes(blob)
    with pytest.raises(ValueError, match="missing"):
        study.load_decisions(file, tasks, labels, study.sha(blob))
    file.write_bytes(blob * 2)
    with pytest.raises(ValueError, match="hash"):
        study.load_decisions(file, tasks, labels, study.sha(blob))
    with pytest.raises(ValueError, match="invalid"):
        study.load_decisions(file, tasks, labels, study.sha(blob * 2))
