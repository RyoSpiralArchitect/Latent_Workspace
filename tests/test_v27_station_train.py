"""Reconstruct only the train-order complement on CPU; no pretrained forward or endpoint."""

import json
import os
from pathlib import Path

import pytest
import read_v27_station_train as reader
import run_v27_station_train as run
import v27_station_orders as orders
import v27_station_rectangle as st


def test_unchanged_body_plan():
    old = run.fact.lineage()
    m = run.lineage()
    assert all(v == m[k] for k, v in old.items() if k not in ("prompts", "planned"))
    assert m["prompts"] != old["prompts"]
    assert m["planned"] == dict(inline=640, workspace=640)


def test_exact_delta(tmp_path):
    path = Path(os.environ["V27_TOKENIZER"])
    tok = st.tokenizer(path)
    tasks, answers, _ = orders.build(path)
    orig = {st.physical(r): r for r in st.records() if st.pilot(r)}
    pick = set()
    for block in orders.layouts().values():
        for lay in block.values():
            lines = orig[lay["pilot"]]["record"].splitlines()
            if lay["record"].splitlines()[:2] == lines[:2][::-1]:
                pick.add(st.physical(lay))
    assert len(pick) == 64 and not pick & orig.keys()
    records = {v["key"]: v["record"] for v in map(json.loads, answers.splitlines())}
    prompts = {v["key"]: v for v in map(json.loads, tasks.splitlines())}

    def subset(allowed):
        return st.pack({k: v for k, v in prompts.items() if records[k] in allowed})

    tmp_path = tmp_path.resolve()
    data = tmp_path / "rows.jsonl"
    full = subset(pick)
    data.write_bytes(full)
    rows = run.parent(tmp_path, tok)
    assert len(rows) == len(list(run.groups(rows))) == 1280
    assert set(rows[0]) == {"key", "query_ids", "memory_ids", "route"}
    with pytest.raises(ValueError):
        run.pilot.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.fact.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.verify([rows[0]] + rows[:-1])
    with pytest.raises(ValueError):
        run.verify([dict(rows[0], answer=0), *rows[1:]])
    with pytest.raises(ValueError):
        run.verify(rows[::-1])
    with pytest.raises(ValueError):
        reader.replay_train(rows[:640], [{}] * 640, tok)
    for broken in (
        subset(orig),
        b"".join(reversed(full.splitlines(keepends=True))),
        full + b"\n",
        full[: full.find(b"\n") + 1],
        tasks,
    ):
        data.write_bytes(broken)
        with pytest.raises(ValueError):
            run.parent(tmp_path, tok)
