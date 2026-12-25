"""Reconstruct only the prefix split on CPU; no pretrained forward or endpoint."""

import json
import os
from pathlib import Path

import pytest
import read_v27_station_prefix as reader
import run_v27_station_prefix as run
import v27_station_orders as orders
import v27_station_rectangle as st


def test_unchanged_body_plan():
    old = run.train.lineage()
    m = run.lineage()
    assert all(v == m[k] for k, v in old.items() if k not in ("prompts", "planned"))
    assert m["prompts"] != old["prompts"]
    assert m["planned"] == dict(inline=512, workspace=512)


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
    # Independent reconstruction: transpose only the two destinations
    # on every previous service order. Both new sides arise once.
    new = {}
    for v in direct.values():
        q, m = v["query_ids"], v["memory_ids"]
        text = tok.decode(m or q, skip_special_tokens=False)
        lines = text.split("\n")
        i = next(i for i, x in enumerate(lines) if x.startswith("Record: Train "))
        left, right = lines[i : i + 2]
        lines[i] = left[:-2] + right[-2:]
        lines[i + 1] = right[:-2] + left[-2:]
        ids = tok.encode("\n".join(lines), add_special_tokens=False).ids
        assert sorted(ids) == sorted(m or q)
        route = v["route"]
        q, m = (q, ids) if m else (ids, [])
        k = st.signature(route, q, m)
        assert k not in old and k not in new
        new[k] = dict(key=k, query_ids=q, memory_ids=m, route=route)
    assert len(new) == len(direct) == run.COUNT
    tmp_path = tmp_path.resolve()
    data = tmp_path / "rows.jsonl"
    full = st.pack(new)
    data.write_bytes(full)
    rows = run.parent(tmp_path, tok)
    assert len(rows) == len(list(run.groups(rows))) == 1024
    assert set(rows[0]) == {"key", "query_ids", "memory_ids", "route"}
    with pytest.raises(ValueError):
        run.pilot.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.train.parent(tmp_path, tok)
    with pytest.raises(ValueError):
        run.verify([rows[0]] + rows[:-1])
    with pytest.raises(ValueError):
        run.verify([dict(rows[0], answer=0), *rows[1:]])
    with pytest.raises(ValueError):
        run.verify(rows[::-1])
    with pytest.raises(ValueError):
        reader.replay_prefix(rows[:512], [{}] * 512, tok)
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
