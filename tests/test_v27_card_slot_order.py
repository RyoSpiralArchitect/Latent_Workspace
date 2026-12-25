"""Test registered edits, literal forms, paired readout and replay without a pretrained model."""

import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_order as read  # noqa: E402
import run_v27_binding_calibration as guard  # noqa: E402
import v27_card_slot_panel as panel  # noqa: E402


@pytest.fixture(scope="module")
def frozen():
    tok = panel.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    return tok, panel.verified(tok)


def reply(row, word, tok):
    ids = tok.encode(word, add_special_tokens=False).ids
    return {k: row[k] for k in ("id", "query_ids", "memory_ids")} | dict(
        text=word, token_ids=[*ids, 2], stop_reason="eos"
    )


def test_factorial_balance(frozen):
    _, rows = frozen
    assert (
        len(rows) == 128
        and len({r["record"] for r in rows}) == 32
        and len({r["owner"] for r in rows}) == 4
    )
    for role in ("gold", "neighbor", "other_only", "absent"):
        assert Counter(r[role] for r in rows) == {c: 32 for c in panel.PALETTE}
    for r in rows:
        assert r["target_ids"] == [panel.PALETTE[r["gold"]], 2] and not r["memory_ids"]
        assert len({r[k] for k in ("gold", "neighbor", "other_only", "absent")}) == 4
        line = r["record"].splitlines()[0]
        assert (r["card_line"] == "first") == (" " + r["card"] + ":" in line)
    assert sum(r["gold_shared"] for r in rows) == 64
    assert len(set((r["card"], r["position"], r["line"]) for r in rows)) == 8
    assert set(Counter((r["card"], r["position"], r["line"]) for r in rows).values()) == {16}


@pytest.mark.parametrize("axis", panel.AXES)
def test_visible_edits_only(frozen, axis):
    _, rows = frozen
    idx = {r["id"]: r for r in rows}
    edges = [e for e in panel.make_edges(rows) if e["axis"] == axis]
    assert len(edges) == 64 and Counter(k for e in edges for k in (e["a"], e["b"])) == Counter(
        idx.keys()
    )
    for e in edges:
        a, b = (idx[e[k]] for k in ("a", "b"))
        assert a["question"] == b["question"] and Counter(a["query_ids"]) == Counter(b["query_ids"])
        al, bl = a["record"].splitlines(), b["record"].splitlines()
        if axis == "line_swap":
            assert al[::-1] == bl and a["gold"] == b["gold"]
        else:
            changed = [i for i in range(2) if al[i] != bl[i]]
            assert len(changed) == 1
            i = changed[0]
            first, pair = al[i][:-1].split(": ")
            assert bl[i] == first + ": " + ", ".join(reversed(pair.split(", "))) + "."
            assert (first.endswith(" " + a["card"])) == (axis == "queried_swap")
            assert (a["gold"], b["gold"]) == (
                (b["neighbor"], a["neighbor"]) if axis == "queried_swap" else (b["gold"], a["gold"])
            )


@pytest.mark.parametrize(
    "key,form,color",
    [
        ("gold", "lower", "target"),
        ("gold", "cap", "target"),
        ("neighbor", "cap", "neighbor"),
        ("neighbor", "lower", "neighbor"),
        ("other_only", "lower", "other_only"),
        ("absent", "cap", "absent"),
        ("gold", "prose", "no_bare_color"),
        ("gold", "suffix", "no_bare_color"),
        ("gold", "upper", "no_bare_color"),
    ],
)
def test_no_credit_through_color_view(frozen, key, form, color):
    tok, rows = frozen
    r = rows[0]
    val = r[key]
    s = {
        "lower": val,
        "cap": val.capitalize(),
        "prose": f"The code is {val}.",
        "upper": val.upper(),
        "suffix": val + " ",
    }[form]
    actual = read.describe(r, reply(r, s, tok), tok)
    assert actual["label"] == color and (actual["strict"] == "exact") == (
        key == "gold" and form == "lower"
    )


@pytest.mark.parametrize("emit", ["gold", "neighbor", "constant", "capital", "prose"])
def test_same_changed_not_enough_for_correct_pair(frozen, emit):
    tok, rows = frozen
    obs = [
        reply(
            r,
            {
                "gold": r["gold"],
                "neighbor": r["neighbor"],
                "constant": "red",
                "capital": r["gold"].capitalize(),
                "prose": f"It is {r['gold']}.",
            }[emit],
            tok,
        )
        for r in rows
    ]
    s = read.summarize(rows, obs, tok)
    for ax in panel.AXES:
        e = s["contrasts"][ax]
        assert e["planned"] == 64 and sum(e["transitions"].values()) == 64
        assert e["both_bare"] == (0 if emit == "prose" else 64)
        if emit in ("gold", "neighbor", "capital"):
            assert (e["different_bare"] if ax == "queried_swap" else e["same_bare"]) == 64
            assert e["both_target"] == (0 if emit == "neighbor" else 64)
            assert e["both_exact"] == (64 if emit == "gold" else 0) and e["both_neighbor"] == (
                64 if emit == "neighbor" else 0
            )
        if emit == "constant":
            assert e["same_bare"] == 64 and e["both_target"] == (0 if ax == "queried_swap" else 16)
        if emit == "prose":
            assert e["at_least_one_noncolor"] == 64 and e["both_exact"] == 0


def test_missing_invalid_and_length_keep_denominators(frozen):
    tok, rows = frozen
    obs = [reply(r, r["gold"], tok) for r in rows[1:]]
    obs[0]["text"] += "!"
    ids = [panel.PALETTE["red"]] * panel.CAP
    obs[1].update(
        token_ids=ids, stop_reason="length", text=tok.decode(ids, skip_special_tokens=False)
    )
    rep = read.summarize(rows, obs, tok)
    c = rep["counts"]["all"]
    assert (c["planned"], c["missing"], c["invalid"], c["length"]) == (128, 1, 1, 1)
    for ax in panel.AXES:
        e = rep["contrasts"][ax]
        assert e["both_bare"] + e["at_least_one_noncolor"] + e["invalid_or_missing"] == 64
        assert (
            e["both_exact"]
            + e["neither_exact"]
            + e["exact_gained"]
            + e["exact_lost"]
            + e["invalid_or_missing"]
            == 64
        )
    with pytest.raises(ValueError, match="duplicate"):
        read.summarize(rows, obs + [obs[0]], tok)


def test_new_role_replays_and_does_not_accept_a_different_terminal(frozen, tmp_path):
    tok, rows = frozen
    core = read.core
    cfg = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    obs = [reply(r, r["gold"], tok) for r in rows]
    src = dict(
        source_commit="a" * 40,
        source_tree="b" * 40,
        route="original_inline",
        input_seal_sha256=guard.sha(panel.PLAN.read_bytes()),
    )
    sample = dict(
        uuid="test",
        free=32 * guard.GIB,
        total=32 * guard.GIB,
        available=101 * guard.GIB,
        disk=51 * guard.GIB,
        clients=[],
    )
    for name, obj in {
        "STARTED": src | dict(planned=128, pid=25, no_retry=True, policy=panel.POLICY),
        "ADMISSION": dict(
            resources=sample,
            limits=cfg["resources"],
            runtime=cfg["expected_runtime"],
            repository=guard.REPO,
            snapshot=guard.REV,
        ),
        "BODY_BEFORE": dict(sha256=core.ORIGINAL_SHA),
        "BODY": dict(before=core.ORIGINAL_SHA, after=core.ORIGINAL_SHA, equal=True),
    }.items():
        guard.write_new(tmp_path / (name + ".json"), obj)
    phases = ["before_body_hash"]
    steps = []
    for i, o in enumerate(obs):
        seq = [f"generation:{j}" for j in range(len(o["token_ids"]))]
        steps += seq
        phases.extend([f"cell:{i}", *seq])
    for name, data in {
        "ROWS": obs,
        "RESOURCES": [
            sample | dict(phase=p, elapsed=i)
            for i, p in enumerate([*phases, "after_generation", "complete"])
        ],
        "ALLOCATOR": [
            dict(
                phase=p, allocated_before=1, allocated_after=1, reserved_before=2, reserved_after=1
            )
            for p in steps
        ],
    }.items():
        (tmp_path / (name + ".jsonl")).write_bytes(b"".join(map(guard.encoded, data)))
    f = tmp_path / "FINISHED.json"
    end = src | dict(
        completed=128, updates=0, status=panel.FINISHED, files=guard.manifest(tmp_path)
    )
    guard.write_new(f, end)
    result = read.replay(tmp_path, tok, src["source_commit"], guard.sha(f.read_bytes()))
    assert result["all"]["strict"]["exact"] == 128 and result["generated_tokens"] == len(steps)
    f.write_bytes(guard.encoded(end | dict(status=core.FINISHED)))
    with pytest.raises(ValueError, match="role and plan"):
        read.replay(tmp_path, tok, src["source_commit"], guard.sha(f.read_bytes()))
