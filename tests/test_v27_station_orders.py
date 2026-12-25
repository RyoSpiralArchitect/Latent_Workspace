"""Coverage of the four physical presentations per fixed Station-02 pilot log."""

import json
import os
from pathlib import Path

import score_v27_station as score
import v27_station_orders as o
import v27_station_rectangle as s


def test_four_orders():
    path = Path(os.environ["V27_TOKENIZER"])
    _, gold, info = o.build(path)
    assert info == json.loads(o.MANIFEST.read_bytes())
    assert info["planned"] == 2560 and info["also_in_pilot"] == 640 and info["also_in_grid"] == 1280
    assert info["unique_across_grid_and_orders"] == 16640
    labels = score.index(map(json.loads, gold.splitlines()))
    answers = [
        dict(key=k, token_ids=[lab["answer_id"], 2], stop_reason="eos") for k, lab in labels.items()
    ]
    tok = s.tokenizer(path)
    receipt = o.evaluate(labels, answers, tok)
    for route in s.ROUTES:
        metrics = receipt["routes"][route]
        assert metrics["correct_all_four"]["bare"] == 128
        assert metrics["all_four_layouts"]["all_components"]["bare"] == 16
        assert (
            metrics["pairs"]["train_order"]["bare"] == metrics["pairs"]["fact_order"]["bare"] == 256
        )
    a = next(
        r
        for r in answers
        if labels[r["key"]]["route"] == "workspace" and labels[r["key"]]["kind"] == "composed"
    )
    a["token_ids"] = [2]
    damaged = o.evaluate(labels, answers, tok)["routes"]["workspace"]
    assert damaged["correct_all_four"]["bare"] == 127
    assert damaged["all_four_layouts"]["whole"]["bare"] == 15
    assert damaged["pairs"]["train_order"]["bare"] == damaged["pairs"]["fact_order"]["bare"] == 255
    answers.remove(a)
    incomplete = o.evaluate(labels, answers, tok)
    assert incomplete["status"] == "INCOMPLETE"
    x = incomplete["routes"]["workspace"]["all_four_layouts"]["whole"]
    assert (x["observed"], x["missing"], x["planned"]) == (15, 1, 16)
