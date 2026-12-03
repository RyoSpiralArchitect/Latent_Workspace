"""Future terminal-path closure: no score from incomplete or substituted packages."""

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import assemble_v26_readout as a  # noqa: E402


def data(v):
    return json.dumps(v, sort_keys=True).encode()


def digest(b):
    return hashlib.sha256(b).hexdigest()


def test_missing_terminal_requires_action_not_a_winner():
    out = a.assemble(None, None, None, None, None, None)
    assert out["status"] == "INCOMPLETE_READOUT" and out["winner"] is None
    assert set(out["missing"]) == {
        "passage_terminal",
        "preservation_terminal",
        "phase_a_inputs",
        "phase_b_panel",
    }
    with pytest.raises(ValueError, match="separately verified"):
        a.assemble(Path("/unused"), None, None, None, None, None)


def test_forged_root_pin_or_child_length_is_an_error_not_a_readout(tmp_path):
    p = tmp_path / "child.json"
    p.write_bytes(b"abc")
    with pytest.raises(ValueError, match="digest required"):
        a.checked_file(p, "not-a-digest")
    with pytest.raises(ValueError, match="Hash mismatch"):
        a.checked_file(p, "0" * 64)
    with pytest.raises(ValueError, match="Length"):
        a.bound(
            tmp_path,
            {"files": {"child.json": {"bytes": 2, "sha256": digest(b"abc")}}},
            "child.json",
        )


@pytest.fixture(scope="module")
def sentinel_capture():
    """Only the completed original-host role and the independently pinned Phase A, no arms."""
    root = (
        ROOT
        / "provenance/engineering/v26_passage_eval01_20261203/furnace/base_sentinel"
        / "raw/base_sentinel"
    )
    role_sha = "03449d5fc69ec763f681d1ab471fb1efd0ca6479d389107fa562a842da09b2a1"
    end = json.loads(a.checked_file(root / "FINISHED.json", role_sha))
    receipt = json.loads(a.bound(root, end, "SENTINEL.json"))
    frozen = a.rd.load_phase_a(a.rd.PHASE_A)
    return {
        t: (a.bound(root, end, f"sentinel_{t}.jsonl"), receipt["tasks"][t], frozen[t])
        for t in a.rd.TASKS
    }


def sentinel_stream(records):
    from latent_workspace.execution import canonical

    return b"".join(canonical(row).encode() + b"\n" for row in records)


@pytest.mark.parametrize("task", ["boolq", "squad"])
def test_sentinel_replay_binds_both_archives_and_sorts_by_key_not_row_order(sentinel_capture, task):
    stream, receipt, frozen = sentinel_capture[task]
    a.verify_sentinel_task(task, stream, receipt, frozen)
    reversed_stream = sentinel_stream(reversed(a.rows(stream)))
    a.verify_sentinel_task(
        task, reversed_stream, {**receipt, "sha256": digest(reversed_stream)}, frozen
    )


@pytest.mark.parametrize("field", ["id", "route", "cut", "duplicate"])
def test_sentinel_rejects_equally_large_alternative_even_with_rebound_receipt(
    sentinel_capture, field
):
    from latent_workspace.execution import canonical, plan_hash

    task = "boolq"
    stream, receipt, frozen = sentinel_capture[task]
    records = a.rows(stream)

    def key(row):
        return row["id"], row["route"], row["cut"]

    selected = {key(r["actual"]) for r in records}
    index = a.rd.pe.index(frozen)
    i = next(i for i, r in enumerate(records) if r["actual"]["route"] == "right")
    original = key(records[i]["actual"])
    if field == "duplicate":
        substitute = next(k for k in selected if k != original)
    else:
        j = ("id", "route", "cut").index(field)
        substitute = next(
            k
            for k in index
            if k not in selected and [n for n in range(3) if k[n] != original[n]] == [j]
        )
    row = index[substitute]
    records[i] = dict(actual=row, match=True, reference_sha256=digest(canonical(row).encode()))
    forged = sentinel_stream(records)
    alternative = plan_hash(sorted((key(r["actual"]) for r in records), key=canonical))
    assert alternative != receipt["selection_sha256"] and len(records) == receipt["cells"]
    reason = "Unique sentinel" if field == "duplicate" else "Registered sentinel selection"
    with pytest.raises(ValueError, match=reason):
        a.verify_sentinel_task(
            task,
            forged,
            {**receipt, "sha256": digest(forged), "selection_sha256": alternative},
            frozen,
        )


@pytest.mark.parametrize(
    "damage", ["receipt_selection", "missing_selection", "stream", "reference"]
)
def test_sentinel_rejects_tampered_receipts_or_rows(sentinel_capture, damage):
    stream, saved, frozen = sentinel_capture["squad"]
    receipt = dict(saved)
    if damage == "receipt_selection":
        receipt["selection_sha256"] = "0" * 64
    elif damage == "missing_selection":
        del receipt["selection_sha256"]
    elif damage == "stream":
        stream += b"\n"
    else:
        records = a.rows(stream)
        records[0]["reference_sha256"] = "0" * 64
        stream = sentinel_stream(records)
        receipt["sha256"] = digest(stream)
    reason = {
        "receipt_selection": "Registered sentinel selection",
        "missing_selection": "Registered sentinel selection",
        "stream": "Sentinel stream receipt",
        "reference": "Bitwise sentinel replay",
    }[damage]
    with pytest.raises(ValueError, match=reason):
        a.verify_sentinel_task("squad", stream, receipt, frozen)


def test_all_secondary_sources_and_paired_p_replay_are_required(tmp_path, monkeypatch):
    import v26_preservation_readout as pr

    primary = "e" * 64
    roles = [f"{p}_{x}" for p in ("comparison", "mmlu_pro", "audit") for x in "AB"]
    term = dict(
        status="V26_PRESERVATION_COMPLETE_NOT_VERDICT",
        completed_roles=roles,
        files={},
        summary={"primary_terminal_sha256": primary, "preservation": {}},
    )
    train = {}

    def put(name, blob):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(blob)
        entry = dict(bytes=len(blob), sha256=digest(blob))
        term["files"][name] = entry
        return entry

    calls = []

    def fake_numbers(comp, pro, bank):
        calls.append((comp.name, pro.name, bank))
        return dict(numbers={"mmlu570_net_loss": 0}, pairs={"fixture": True})

    monkeypatch.setattr(pr, "preservation_numbers", fake_numbers)
    for name in roles:
        arm = name[-1]
        role = dict(status=f"V26_PRESERVATION_{name.upper()}_COMPLETE", files={})

        def emit(n, blob):
            role["files"][n] = put(name + "/" + n, blob)

        emit("PRIMARY_CHAIN.json", data({"primary_terminal_sha256": primary}))
        if name.startswith("audit"):
            train[f"raw/arm_{arm}/DDEV_STEP32.json"] = json.dumps({"fixture": arm})
            emit("P_BANK.json", data({"fixture": arm}))
            emit("DDEV_FINAL.json", data({"fixture": arm}))
            emit("DDEV_SOURCE.json", data({"fixture": "source"}))
            groups = {f"block_{i:02d}": {} for i in range(32)}
            groups.update(
                {
                    k: {}
                    for k in ["model.embed_tokens.weight", "model.norm.weight", "lm_head.weight"]
                }
            )
            emit(
                "LAYER_CHANGES.json",
                data({"original": pr.ORIGINAL, "final": pr.NATIVE[arm], "groups": groups}),
            )
            term["summary"]["preservation"][arm] = dict(
                numbers={"mmlu570_net_loss": 0}, pairs={"fixture": True}
            )
        else:
            files = (
                ["mmlu.jsonl", "worlds.jsonl", "free.jsonl"]
                if name.startswith("comparison")
                else ["direct.jsonl", "reasoning.jsonl"]
            )
            for n in ["INPUT_MANIFEST.json", *files]:
                emit(n, b"{}\n")
        put(name + "/FINISHED.json", data(role))
    pin = digest(data(term))
    (tmp_path / "FINISHED.json").write_bytes(data(term))
    got = a.native_preservation(tmp_path, pin, primary, train)
    assert got["A"]["completed_panels"] == sorted(a.rd.REQUIRED_PANELS)
    assert len(calls) == 2 and calls[1][:2] == ("comparison_B", "mmlu_pro_B")
    with pytest.raises(ValueError, match="bound to this primary"):
        a.native_preservation(tmp_path, pin, "0" * 64, train)
    (tmp_path / "audit_B/DDEV_FINAL.json").write_bytes(b"{}")
    with pytest.raises(ValueError, match="Hash mismatch"):
        a.native_preservation(tmp_path, pin, primary, train)
