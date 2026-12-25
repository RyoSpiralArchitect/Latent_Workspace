"""CPU-only control construction, closed observational parity and fail-closed paired accounting."""

import copy
import json
import os
import runpy
import subprocess
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest
import read_v27_card_overlap as read
import run_v27_card_overlap as run
import v27_card_overlap as p


@pytest.fixture(scope="module")
def tok():
    return p.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))


@pytest.fixture(scope="module")
def rows(tok):
    return p.verified(tok)


def lines(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def test_balance_and_freshness(rows, tok):
    ws = p.verified(tok, True)
    old = lines(p.base.ROWS)
    assert not ({r["owner"] for r in rows} & {r["owner"] for r in old})
    assert len({(r["record"], r["question"]) for r in rows}) == 1152
    assert len({r["triplet"] for r in rows}) == 384
    for r, w in zip(rows, ws, strict=True):
        assert r["join_sha256"] == w["join_sha256"]
        assert not r["memory_ids"] and w["memory_ids"]
        assert r["question"].startswith("What is the second code")
        assert r["gold"] == p.base.visible_answer(r["record"], r["question"])
        assert not any(color in tok.decode(w["query_ids"]) for color in p.base.PALETTE)
    for role in ("neutral", "anchor", "gold", "neighbor"):
        c = Counter((r["owner"], r["card"], r["line"], r["overlap"], r[role]) for r in rows)
        assert set(c.values()) == {6}
    assert len({tuple(r["query_ids"]) for r in ws}) == 8


@pytest.mark.parametrize(
    "key", ["deferred_memory", "deferred_query", "query_ids", "gold", "record"]
)
def test_tamper(rows, key):
    ws = lines(p.WS)
    data = [
        r | dict(deferred_memory=w["memory_ids"], deferred_query=w["query_ids"])
        for r, w in zip(copy.deepcopy(rows), ws, strict=True)
    ]
    if key in ("gold", "record"):
        data[0][key] = "changed"
    else:
        data[0][key][0] = -1
    with pytest.raises(ValueError):
        p.validate(data)


def test_all_512_historical_endpoints(tok):
    # Data regression only. No old observation is included in the new panel.
    former = p.base.HERE
    second = former.parent / "v27_card_name_content_workspace01_20261204"
    pairs = lines(second / "PAIRED_ROWS.jsonl")
    inputs = lines(p.base.ROWS)
    deferred = lines(p.base.WS)
    for role, folder in zip(read.ROUTES, (former, second), strict=True):
        observations = lines(folder / "furnace/ROWS.jsonl")
        assert len(observations) == 256
        for row, w, o, pair in zip(inputs, deferred, observations, pairs, strict=True):
            assert row["id"] == w["id"] == o["id"] == pair["id"]
            v = read.describe(row if role == "inline" else row | w, o, tok)
            old = pair[role]
            assert v["binding"] == old["lower_margin"] and v["text"] == old["text"]
            assert v["first"] == old["first_token_id"] and v["tokens"] == old["token_ids"]
            assert v["strict"] == int(old["strict"] == "exact")
            for label in ("target", "neighbor"):
                assert (v["label"] == label) == (old["label"] == label)


def test_disjoint_terminal_pin(tmp_path):
    with pytest.raises(FileNotFoundError):
        p.role(True, tmp_path, "0" * 64)


def test_held_window_does_not_launch(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "OP", tmp_path)
    monkeypatch.setattr(run, "OUTPUT", tmp_path / "new")
    monkeypatch.setattr(run.inline, "source", lambda *args: None)
    monkeypatch.setattr(run.inline, "execute", lambda *args, **kwargs: pytest.fail("dispatch"))
    fake = SimpleNamespace(
        argv=["run", "inline", "--source-commit", "0" * 40],
        executable=run.sys.executable,
        flags=SimpleNamespace(isolated=True),
        dont_write_bytecode=True,
    )
    monkeypatch.setattr(run, "sys", fake)
    with pytest.raises(FileNotFoundError):
        run.main(fake.argv[1:])
    assert not run.OUTPUT.exists()
    (tmp_path / "inline.window.json").write_text('{"passed":false}')

    def reject(command, check):
        assert check and command[-2] == "admit"
        raise subprocess.CalledProcessError(1, command)

    monkeypatch.setattr(run.subprocess, "run", reject)
    with pytest.raises(subprocess.CalledProcessError):
        run.main(fake.argv[1:])
    assert not run.OUTPUT.exists()


def test_physical_floor_includes_reserve():
    passing = runpy.run_path(str(run.WINDOW))["passing"]
    rows = [
        dict(
            mono=15 * i,
            clients=[],
            disk=52 << 30,
            host=100 << 30,
            gpu_free_mib=31 * 1024,
            gpu_uuid="one",
        )
        for i in range(5)
    ]
    assert passing(rows)
    rows[2]["disk"] -= 1
    assert not passing(rows)
    assert not passing([dict(r, disk=50 << 30) for r in rows])


def test_effect_direction_and_missing(rows):
    views = []
    for mode in read.ROUTES:
        obs = {}
        for r in rows:
            error = mode == "workspace" and r["overlap"] == "gold"
            fields = dict.fromkeys(read.MEASURES, int(not error))
            obs[r["id"]] = dict(**fields, label="neighbor" if error else "target")
        views.append(obs)
    outcome = read.compare(rows, *views)
    s = outcome["sections"]["current pass/line1"]
    assert s["n_triples"] == 96
    assert s["counts"]["gold"]["workspace"]["labels"] == {"neighbor": 96}
    assert s["effects"]["gold_minus_none"]["bare"]["difference"] == dict(
        mean=-1, negative=96, positive=0, tie=0
    )
    assert s["effects"]["neighbor_minus_none"]["bare"]["difference"]["tie"] == 96
    views[0].popitem()
    with pytest.raises(ValueError, match="ordered census"):
        read.compare(rows, *views)


@pytest.mark.parametrize("key", ["route_witness", "join_sha256", "query_ids", "token_ids", "text"])
def test_corrupt_delivery_rejected(tok, key):
    before = p.base.HERE.parent / "v27_card_name_content_workspace01_20261204"
    o = lines(before / "furnace/ROWS.jsonl")[0]
    row = lines(p.base.WS)[0]
    o[key] = "corrupt"
    with pytest.raises(ValueError):
        read.describe(row, o, tok)
