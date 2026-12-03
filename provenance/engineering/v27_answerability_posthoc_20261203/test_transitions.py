import hashlib
import json

import pytest
import transitions as a


def pairs():
    out = []
    for s in a.free.specs(a.free.load_plan(), "arm_A"):
        src = "No" if s["gold"] == "Unknown" else s["gold"]
        tgt = "Unknown" if s["gold"] == "Unknown" or s["variant"] == "no_0" else src
        if s["variant"] == "yes_1" and s["seed"] == 809:
            tgt = None
        out.append(({**s, "parsed": src}, {**s, "parsed": tgt}))
    return out


def test_selective_and_false_abstention_counted_separately():
    actual = a.unit_table(pairs())
    assert actual["fact_units"] == 176 and actual["distinct_families"] == 8
    gx = actual["by_route_gold"]
    assert sum(v["units"] for v in gx.values()) == 176
    for route in ("workspace", "inline"):
        assert gx[route + "/Unknown"]["base_to_ft"]["No"]["Unknown"] == 16
        assert gx[route + "/No"]["base_to_ft"]["No"]["Unknown"] == 16
        assert gx[route + "/Yes"]["base_to_ft"]["Yes"]["unparsed"] == 8
    assert gx["empty/Unknown"]["units"] == 16
    assert len(actual["unit_index"]) == 176
    assert all(s["workspace/No"]["No->Unknown"] == 2 for s in actual["by_family_nonzero"].values())


@pytest.mark.parametrize("damage", ["drop", "duplicate", "label"])
def test_reject_bad_pairs(damage):
    xs = [p for p in pairs() if p[0]["kind"] == "fact"]
    if damage == "drop":
        xs.pop()
    elif damage == "duplicate":
        xs[-1] = xs[0]
    else:
        xs[-1][1]["gold"] = "Other"
    with pytest.raises(ValueError):
        a.unit_table(xs)


def fixture(tmp):
    plan = json.loads(a.PLAN.read_bytes())
    pins = {
        n: a.sha((a.ROOT / n).read_bytes())
        for n in (a.free.PLAN, "configs/v27/DIAGNOSTIC_01.json", "scripts/v27_free_readout.py")
    }
    start = {"plan": plan, "seal": {"source_commit": a.SOURCE, "source_hashes": pins}}

    def store(name, value):
        p = tmp / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_text(json.dumps(value))
        raw = p.read_bytes()
        return {"sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}

    files = {"STARTED.json": store("STARTED.json", start)}
    for role in a.ROLES:
        inner = {}
        for file, obj in (
            ("STARTED.json", dict(start, role=role)),
            ("free/FREE.json", {}),
            ("free/free.jsonl", []),
        ):
            key = f"{role}/{file}"
            files[key] = inner[file] = store(key, obj)
        k = f"{role}/FINISHED.json"
        files[k] = store(
            k,
            dict(
                status=f"V27_DIAGNOSTIC_{role.upper()}_COMPLETE",
                files=inner,
                new_sequences=a.free.PLANNED_SEQUENCES[role],
            ),
        )
    return dict(
        files=files,
        status=plan["pass_status"],
        completed_roles=list(a.ROLES),
        native_weight_updates=0,
        new_sequences=824,
    )


def test_refuse_before_close_and_after_tamper(tmp_path):
    with pytest.raises(FileNotFoundError):
        a.official(tmp_path, "0" * 64)
    end = fixture(tmp_path)
    p = tmp_path / "FINISHED.json"
    p.write_text(json.dumps(end))
    pin = a.sha(p.read_bytes())
    assert a.official(tmp_path, pin) == end
    with pytest.raises(ValueError):
        a.official(tmp_path, "1" * 64)
    (tmp_path / "arm_B/free/free.jsonl").write_bytes(b"changed")
    with pytest.raises(ValueError, match="dispatcher hash"):
        a.official(tmp_path, pin)


def test_reject_missing_later_role_despite_existing_earlier_files(tmp_path):
    end = fixture(tmp_path)
    end["completed_roles"].pop()
    p = tmp_path / "FINISHED.json"
    p.write_text(json.dumps(end))
    with pytest.raises(ValueError, match="incomplete diagnostic terminal"):
        a.official(tmp_path, a.sha(p.read_bytes()))
