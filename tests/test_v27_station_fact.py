"""Reconstruct only the fact twins on CPU; no pretrained forward or endpoint."""

import json
import os
from pathlib import Path

import pytest
import run_v27_station_fact as run
import v27_station_orders as orders
import v27_station_rectangle as st


def test_unchanged_body_plan():
    old = run.pilot.lineage()
    m = run.lineage()
    assert all(v == m[k] for k, v in old.items() if k != "prompts")
    assert m["prompts"] != old["prompts"]
    assert m["planned"] == dict(inline=320, workspace=320)


def test_exact_delta(tmp_path):
    path = Path(os.environ["V27_TOKENIZER"])
    tok = st.tokenizer(path)
    tasks, answers, _ = orders.build(path)
    orig = {st.physical(r): r for r in st.records() if st.pilot(r)}
    pick = set()
    for block in orders.layouts().values():
        for lay in block.values():
            lines = orig[lay["pilot"]]["record"].splitlines()
            if lay["record"].splitlines() == [lines[i] for i in [0, 1, 3, 2]]:
                pick.add(st.physical(lay))
    assert len(pick) == 32 and not pick & orig.keys()
    records = {v["key"]: v["record"] for v in map(json.loads, answers.splitlines())}
    prompts = {v["key"]: v for v in map(json.loads, tasks.splitlines())}

    def subset(allowed):
        return st.pack({k: v for k, v in prompts.items() if records[k] in allowed})

    tmp_path = tmp_path.resolve()
    data = tmp_path / "rows.jsonl"
    full = subset(pick)
    data.write_bytes(full)
    rows = run.parent(tmp_path, tok)
    assert len(rows) == len(list(run.groups(rows))) == 640
    assert set(rows[0]) == {"key", "query_ids", "memory_ids", "route"}
    with pytest.raises(ValueError):
        run.pilot.parent(tmp_path, tok)
    for broken in (subset(orig), full + b"\n", full[: full.find(b"\n") + 1], tasks):
        data.write_bytes(broken)
        with pytest.raises(ValueError):
            run.parent(tmp_path, tok)
