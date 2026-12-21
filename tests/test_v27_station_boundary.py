"""Reconstruct only the boundary split on CPU; no pretrained forward or endpoint."""

import json
import os
from pathlib import Path

import pytest
import read_v27_station_boundary as reader
import run_v27_station_boundary as run
import v27_station_orders as orders
import v27_station_rectangle as st


def test_unchanged_body_plan():
    old = run.previous.lineage()
    m = run.lineage()
    assert all(v == m[k] for k, v in old.items() if k not in ("prompts", "planned"))
    assert m["prompts"] != old["prompts"]
    assert m["planned"] == dict(inline=2048, workspace=2048)


def test_exact_delta(tmp_path):
    path = Path(os.environ["V27_TOKENIZER"])
    tok = st.tokenizer(path)
    tasks, answers, _ = orders.build(path)
    old = {v["key"] for v in map(json.loads, tasks.splitlines())}
    labels = {v["key"]: v for v in map(json.loads, answers.splitlines())}
    direct = {
        v["key"]: v
        for v in map(json.loads, tasks.splitlines())
        if labels[v["key"]]["kind"] == "direct"
    }
    # Independently reconstruct all services. Insert the gap into lines of
    # decoded text, without using the private order map or the design script.
    new = {}
    for v in direct.values():
        q, m = v["query_ids"], v["memory_ids"]
        lines = tok.decode(m or q, skip_special_tokens=False).split("\n")
        i = next(i for i, x in enumerate(lines) if x.startswith("Record: Train "))
        for change in (False, True):
            row = lines.copy()
            if change:
                for j in (0, 1):
                    row[i + j] = lines[i + j][:-2] + lines[i + 1 - j][-2:]
            for pos in (i + 1, i + 2):
                rec = "\n".join([*row[:pos], "", *row[pos:]])
                ids = tok.encode(rec, add_special_tokens=False).ids
                assert sorted(ids) == sorted([*(m or q), 781])
                query, memory = (q, ids) if m else (ids, [])
                k = st.signature(v["route"], query, memory)
                assert k not in old and k not in new
                new[k] = dict(key=k, route=v["route"], query_ids=query, memory_ids=memory)
    assert len(new) == 4 * len(direct) == run.COUNT
    tmp_path = tmp_path.resolve()
    data = tmp_path / "rows.jsonl"
    full = st.pack(new)
    data.write_bytes(full)
    rows = run.parent(tmp_path, tok)
    assert len(rows) == len(list(run.groups(rows))) == 4096
    assert set(rows[0]) == {"key", "query_ids", "memory_ids", "route"}
    with pytest.raises(ValueError):
        run.pilot.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.previous.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.verify([rows[0]] + rows[:-1])
    with pytest.raises(ValueError):
        run.verify([dict(rows[0], answer=0), *rows[1:]])
    with pytest.raises(ValueError):
        run.verify(rows[::-1])
    with pytest.raises(ValueError):
        reader.replay_boundary(rows[:512], [{}] * 512, tok)
    for broken in (
        st.pack(direct),
        b"".join(reversed(full.splitlines(keepends=True))),
        full + b"\n",
        full[: full.find(b"\n") + 1],
        tasks,
    ):
        data.write_bytes(broken)
        with pytest.raises(ValueError):
            run.parent(tmp_path, tok)
