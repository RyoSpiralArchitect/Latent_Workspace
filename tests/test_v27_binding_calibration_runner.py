"""Offline new-role checks. No test initiates a model forward."""

import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import run_v27_binding_calibration as run  # noqa: E402


class Decoder:
    def decode(self, ids, *, skip_special_tokens):
        assert not skip_special_tokens
        return {(): "", (3528,): "red", (1661,): "red", (1, 3528): "<s> red"}.get(tuple(ids), "?")


@pytest.mark.parametrize("ids,text", [([2], ""), ([1661, 2], "red"), ([1, 3528, 2], "<s> red")])
def test_strict_eos_and_alternate_ids(ids, text):
    a = run.output_tokens(Decoder(), {"token_ids": ids, "stop_reason": "eos"}, 24)
    assert a == dict(token_ids=ids, text=text, stop_reason="eos")


@pytest.mark.parametrize(
    "ids,why",
    [
        ([], "length"),
        ([2, 3528], "eos"),
        ([3528], "length"),
        ([2], "length"),
        ([3528] * 25, "length"),
    ],
)
def test_incomplete_or_bad_generation(ids, why):
    with pytest.raises(ValueError):
        run.output_tokens(Decoder(), dict(token_ids=ids, stop_reason=why), 24)


def test_exclusive_output_and_manifest(tmp_path):
    run.write_new(tmp_path / "STARTED.json", {"cells": 64})
    with pytest.raises(FileExistsError):
        run.write_new(tmp_path / "STARTED.json", {"cells": 1})
    assert run.manifest(tmp_path)["STARTED.json"]["sha256"] == run.sha(run.encoded({"cells": 64}))
    (tmp_path / "linked").symlink_to(tmp_path / "STARTED.json")
    with pytest.raises(ValueError):
        run.manifest(tmp_path)


@pytest.mark.parametrize("fault", ["client", "disk", "admission", "elapsed", "gpu", "uuid", "host"])
def test_no_foreign_process_or_floor_waivers(fault):
    limits = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_text())["resources"]
    r = dict(uuid="x", free=32 * run.GIB, clients=[], available=101 * run.GIB, disk=51 * run.GIB)
    run.check_floors(r, limits, "x", 2, True)
    r.update(
        {
            "client": {"clients": [os.getpid() + 1]},
            "disk": {"disk": 49 * run.GIB},
            "admission": {"free": 30 * run.GIB},
            "gpu": {"free": 0},
            "host": {"available": 20 * run.GIB},
            "uuid": {"uuid": "y"},
            "elapsed": {},
        }[fault]
    )
    with pytest.raises(ValueError):
        run.check_floors(r, limits, "x", 20000 if fault == "elapsed" else 2, fault == "admission")


@pytest.mark.skipif(not os.environ.get("V27_TOKENIZER"), reason="no pinned tokenizer supplied")
@pytest.mark.parametrize("route", ["inline", "workspace"])
def test_exact_census_and_input_digests(monkeypatch, route):
    rc = run.modules()
    tok = rc.form.tokenizer(Path(os.environ["V27_TOKENIZER"]))
    # Exercise the exact IDs and refuse a chat-template/token discrepancy without an HF model.
    monkeypatch.setattr(rc.form, "TEMPLATE_HASH", run.sha(b"template"))
    hf = SimpleNamespace(
        get_chat_template=lambda: "template",
        eos_token_id=2,
        encode=lambda s, **k: tok.encode(s, **k).ids,
        apply_chat_template=lambda messages, **k: (
            tok.encode(
                "<s>[INST] " + messages[0]["content"] + "[/INST]", add_special_tokens=False
            ).ids
        ),
    )
    cells = run.prepare_cells(tok, hf, route, rc)
    assert len(cells) == 64 and all(bool(r["memory_ids"]) == (route == "workspace") for r in cells)
    hf.apply_chat_template = lambda *a, **k: [2]
    with pytest.raises(ValueError, match="query ID"):
        run.prepare_cells(tok, hf, route, rc)


def test_a_clean_terminal_not_just_counts(tmp_path):
    rc = run.modules()
    run.write_new(
        tmp_path / "FINISHED.json",
        dict(
            status=run.COMPLETE,
            route="workspace",
            source_commit="src",
            source_tree="tree",
            cd_seal_sha256=run.CD_SHA,
            completed=64,
            updates=0,
        ),
    )
    with pytest.raises(ValueError, match="A lineage"):
        run.check_a(tmp_path, Decoder(), "src", "tree", run.CD_SHA, rc)


def test_verified_physical_cd_files_and_index(monkeypatch):
    commit = "a" * 40
    tracked = []

    def fake_git(*args):
        if args[0] == "ls-files":
            tracked.append(Path(args[-1]).name)
            return args[-1]
        return {"--show-toplevel": str(ROOT), "HEAD": commit, "HEAD^{tree}": "t"}.get(args[-1], "")

    monkeypatch.chdir(ROOT)
    monkeypatch.setattr(run, "git", fake_git)
    assert run.source(commit, run.CD / "SEAL.json", run.CD_SHA) == "t"
    assert set(tracked) == {
        "C.jsonl",
        "D.jsonl",
        "C_EDGES.json",
        "D_EDGES.json",
        "seal.py",
        "SEAL.json",
    }
    read = Path.read_bytes
    monkeypatch.setattr(
        Path, "read_bytes", lambda p: b"altered" if p.name == "D_EDGES.json" else read(p)
    )
    with pytest.raises(ValueError, match="C/D bytes: D_EDGES.json"):
        run.source(commit, run.CD / "SEAL.json", run.CD_SHA)
