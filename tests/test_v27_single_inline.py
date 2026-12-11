"""Single-owner instrument and offline replay tests; no model or protected panel is read."""

import copy
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_single_inline as read  # noqa: E402
import run_v27_binding_calibration as common  # noqa: E402
import v27_single_inline_panel as panel  # noqa: E402


@pytest.fixture(scope="module")
def frozen():
    tok = panel.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, panel.verified(tok)


def gold(row):
    return {k: row[k] for k in ("id", "query_ids", "memory_ids")} | dict(
        token_ids=row["target_ids"], text=row["gold"], stop_reason="eos"
    )


@pytest.mark.parametrize("family,n", [("revisions", 2), ("intersections", 4)])
def test_balance_and_literal_same_record_endpoints(frozen, family, n):
    _, rows = frozen
    rows = [r for r in rows if r["family"] == family]
    index = {r["id"]: r for r in rows}
    for role, per_color in [("direct", 2 * n), ("compose", 2)]:
        assert Counter(r["gold"] for r in rows if r["role"] == role) == {
            c: per_color for c in panel.PALETTE
        }
    for r in (r for r in rows if r["role"] == "compose"):
        ds = [index[k] for k in r["required_direct"]]
        assert len(ds) == len({d["address"] for d in ds}) == n
        assert all(
            (d["record"], d["unit"]) == (r["record"], r["unit"]) and d["role"] == "direct"
            for d in ds
        )
        assert r["gold"] == panel.visible_answer(r["record"], r["question"])


@pytest.mark.parametrize("group", list(panel.GROUPS))
def test_edits_and_layout(frozen, group):
    _, rows = frozen
    obs = {
        (r["world"], r["layout"]): r for r in rows if r["group"] == group and r["role"] == "compose"
    }
    assert len({r["question"] for r in obs.values()}) == 1
    for layout in (0, 1):
        a, b = (obs[i, layout] for i in (0, 1))
        assert a["gold"] != b["gold"]
        if group.startswith("rev"):
            assert Counter(a["record"].split()) == Counter(b["record"].split())
        else:
            assert len(set(a["record"].splitlines()) & set(b["record"].splitlines())) == 1
    for world in (0, 1):
        a, b = (obs[world, i] for i in (0, 1))
        assert a["gold"] == b["gold"] and a["record"] != b["record"]
        assert Counter(a["record"].splitlines()) == Counter(b["record"].splitlines())


@pytest.mark.parametrize(
    "text,kind",
    [
        ("red", "exact"),
        ("blue", "wrong_palette"),
        ("Red", "other_bare_word"),
        ("unknown", "other_bare_word"),
        ("red.", "other_eos"),
        ("red ", "other_eos"),
        ("", "other_eos"),
        ("The code is red.", "other_eos"),
        ("<s> red", "other_eos"),
    ],
)
def test_strict_literal(frozen, text, kind):
    tok, rows = frozen
    r = next(r for r in rows if r["gold"] == "red")
    ids = tok.encode(text, add_special_tokens=False).ids
    o = gold(r) | dict(token_ids=[*ids, 2], text=text)
    assert read.classify(r, o, tok) == kind


def test_capped_invalid_and_missing(frozen):
    tok, rows = frozen
    r = rows[0]
    ids = [panel.PALETTE["red"]] * 24
    obs = gold(r) | dict(
        token_ids=ids, text=tok.decode(ids, skip_special_tokens=False), stop_reason="length"
    )
    assert read.classify(r, obs, tok) == "length"
    for bad in [
        {"text": "changed"},
        {"token_ids": [2, 2]},
        {"token_ids": [True, 2]},
        {"memory_ids": [3]},
        {"query_ids": []},
    ]:
        assert read.classify(r, gold(r) | bad, tok) == "invalid"
    assert read.classify(r, None, tok) == "missing"


def test_joint_census_and_edges(frozen):
    tok, rows = frozen
    rep = read.summarize(rows, list(map(gold, rows)), tok)
    assert rep["joint_counts"] == {
        f: {"all_direct_exact/compose_exact": 8} for f in ("revisions", "intersections")
    }
    assert len(rep["edges"]) == 8 and all(
        e["direct_qualified"] and e["both_composed_exact"] for e in rep["edges"]
    )
    obs = list(map(gold, rows))
    other = next(c for c in panel.PALETTE if c != rows[0]["gold"])
    obs[0].update(token_ids=[panel.PALETTE[other], 2], text=other)
    rep = read.summarize(rows, obs[:-1], tok)
    assert rep["counts"]["intersections:compose"]["missing"] == 1 and rep["planned"] == 64
    assert rep["units"][0]["joint"] == "direct_not_all_exact/compose_exact"
    assert rep["edges"][-1]["both_composed_exact"] is None
    assert rep["edges"][-1]["direct_qualified"] is True
    assert not rep["edges"][0]["direct_qualified"] and rep["edges"][0]["both_composed_exact"]
    with pytest.raises(ValueError, match="duplicate"):
        read.summarize(rows, obs + [obs[0]], tok)


@pytest.fixture
def synthetic(tmp_path, frozen):
    _, rows = frozen
    source = "a" * 40
    limit = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    sample = dict(
        uuid="test",
        clients=[],
        disk=51 * common.GIB,
        available=101 * common.GIB,
        free=31 * common.GIB,
        total=32 * common.GIB,
    )
    src = dict(
        source_commit=source,
        source_tree="b" * 40,
        input_seal_sha256=common.sha(panel.PLAN.read_bytes()),
        route="original_inline",
    )
    for fname, body in {
        "STARTED": src | dict(policy=panel.POLICY, pid=1337, planned=64, no_retry=True),
        "BODY_BEFORE": dict(sha256=read.ORIGINAL_SHA),
        "BODY": dict(before=read.ORIGINAL_SHA, after=read.ORIGINAL_SHA, equal=True),
        "ADMISSION": dict(
            resources=sample,
            runtime=limit["expected_runtime"],
            limits=limit["resources"],
            snapshot=common.REV,
            repository=common.REPO,
        ),
    }.items():
        common.write_new(tmp_path / (fname + ".json"), body)
    obs = list(map(gold, rows))
    gen = [f"generation:{j}" for j in range(2)]
    guards = ["before_body_hash"]
    for i in range(64):
        guards.extend([f"cell:{i}", *gen])
    guards.extend(["after_generation", "complete"])
    for name, items in {
        "ROWS": obs,
        "RESOURCES": [sample | dict(phase=p, elapsed=i) for i, p in enumerate(guards)],
        "ALLOCATOR": [
            dict(
                phase=p,
                allocated_before=10,
                allocated_after=10,
                reserved_before=11,
                reserved_after=10,
            )
            for _ in rows
            for p in gen
        ],
    }.items():
        (tmp_path / (name + ".jsonl")).write_bytes(b"".join(map(common.encoded, items)))
    return tmp_path, src | dict(completed=64, updates=0, status=read.FINISHED), source


@pytest.mark.parametrize(
    "fault", [None, "receipt", "resource", "allocator", "order", "body", "input", "manifest"]
)
def test_full_replay_or_tamper(frozen, synthetic, fault):
    folder, end, source = synthetic
    if fault in {"resource", "allocator", "order", "input"}:
        name = {
            "resource": "RESOURCES",
            "allocator": "ALLOCATOR",
            "order": "ROWS",
            "input": "ROWS",
        }[fault]
        path = folder / (name + ".jsonl")
        data = read.lines(path)
        if fault == "order":
            data.reverse()
        elif fault == "input":
            data[0]["query_ids"] = []
        elif fault == "allocator":
            data[0]["allocated_after"] = 9
        else:
            data[0]["clients"] = [42]
        path.write_bytes(b"".join(map(common.encoded, data)))
    if fault == "body":
        path = folder / "BODY.json"
        path.write_bytes(common.encoded({"equal": True}))
    files = copy.deepcopy(common.manifest(folder))
    if fault == "manifest":
        files.pop("ROWS.jsonl")
    common.write_new(folder / "FINISHED.json", end | dict(files=files))
    digest = common.sha((folder / "FINISHED.json").read_bytes()) if fault != "receipt" else "9" * 64
    if fault:
        with pytest.raises(ValueError):
            read.replay(folder, frozen[0], expected_terminal_sha256=digest, source=source)
    else:
        assert (
            read.replay(folder, frozen[0], expected_terminal_sha256=digest, source=source)[
                "generated_tokens"
            ]
            == 128
        )
