"""Paired invariants and deliberate corruption. No model or new generation."""

import itertools
import json
import os
from pathlib import Path

import analyze_v27_booth_pair as a
import pytest
import read_v27_booth_pair as reader


def test_cross_directional_and_interaction():
    states = {"I": ("0101", "0011"), "W": ("0011", "0111"), "O": ("1111", "0101")}
    table = a.cross(range(4), lambda m, r, i: states[m][a.ROUTES.index(r)][i] == "1")
    assert table["inline"]["flows"]["I_to_W"] == dict(
        n=4, both=1, neither=1, loss=1, gain=1, reference=2, comparison=2
    )
    assert table["workspace"]["flows"]["O_to_I"]["loss"] == 1
    assert table["I_to_W_interaction"] == dict(
        net=1, distribution={"-2": 0, "-1": 1, "0": 2, "1": 0, "2": 1}
    )
    assert table["O_to_W_interaction"]["net"] == 3
    with pytest.raises(ValueError, match="boolean"):
        a.cross([0], lambda m, r, i: 1)


def test_all_ordinal_transitions_and_tradeoffs():
    cases = list(itertools.product(("00", "01", "10", "11"), repeat=2))
    t = a.ordinal_table(cases + [("01", "11")] * 2 + [("01", "10")] * 3 + [("11", "10")] * 4)
    assert t["n"] == 25
    assert t["Q1_repaired_Q2_preserved"] == 3
    assert t["Q1_repaired_Q2_lost"] == 4
    assert t["Q2_lost_Q1_preserved"] == 5
    assert t["Q2"]["loss"] == 11 and t["Q2"]["gain"] == 4
    assert t["Q1"]["loss"] == 4 and t["Q1"]["gain"] == 9
    assert sum(sum(row.values()) for row in t["table"].values()) == 25
    with pytest.raises(ValueError, match="ordinal"):
        a.ordinal_table([("01", "missing")])


@pytest.fixture(scope="module")
def original():
    if not os.environ.get("V27_TOKENIZER"):
        pytest.skip("set V27_TOKENIZER for archived original replay")
    p = Path(os.environ["V27_TOKENIZER"])
    tasks, labels = a.panel.material(p)
    folder = reader.compact.HERE
    pin = reader.run.read(folder / "EVIDENCE.json")["products"]["DECISIONS.jsonl"]
    data = a.a.load_decisions(folder / "DECISIONS.jsonl", tasks, labels, pin)
    return tasks, labels, data, a.panel.tokenizer(p)


def test_null_matched_original(original):
    tasks, labels, o, tok = original
    data = dict.fromkeys(a.BODIES, o)
    inputs = a.analyze(tasks, labels, data, tok)
    address = json.loads(inputs["ADDRESS.json"])
    assert address["coverage"]["24"]["totals"] == dict.fromkeys(a.BODIES, 34)
    assert address["coverage"]["48"]["totals"] == dict.fromkeys(a.BODIES, 9)
    assert address["exchanges"]["fixed_eligible"]["bare"]["n"] == 523
    assert inputs["PROTECTED.jsonl"] == b""
    joint = address["edits"]["composed"]["bare"]
    for field, n, inline, workspace in (("joint", 256, 37, 73), ("double", 128, 0, 8)):
        assert joint[field]["n"] == n
        assert joint[field]["inline"]["counts"] == dict.fromkeys(a.BODIES, inline)
        assert joint[field]["workspace"]["counts"] == dict.fromkeys(a.BODIES, workspace)
        assert joint[field]["I_to_W_interaction"]["distribution"]["0"] == n
        assert joint[field]["workspace"]["flows"]["I_to_W"]["gain"] == 0
    assert address["decisions"]["composed"]["all_four"]["bare"]["n"] == 512
    ordinals = json.loads(inputs["ORDINAL.json"])
    for route, q1, q2 in (("inline", 28, 122), ("workspace", 73, 253)):
        slice_ = ordinals[route]["composed"]["by_layout"]["10"]["bare"]["I_to_W"]
        assert slice_["n"] == 256
        assert slice_["Q1"]["comparison"] == q1
        assert slice_["Q2"]["comparison"] == q2
    for broken in (dict(list(o.items())[1:]), dict(reversed(o.items()))):
        with pytest.raises(ValueError, match="complete aligned"):
            a.analyze(tasks, labels, dict(data, W=broken), tok)


def test_target_repairs_keep_opposite_and_protected_distinct(original):
    _, labels, o, _ = original
    frozen = a.eligibility(labels, o)
    # A scoring-function fixture only: never send modified rows to raw replay.
    k = next(k for k in a.BEFORE if all(o[idx]["bare"] for idx in a.edit_keys(k, a.WS, "composed")))
    answer = a.edit_keys(k, a.WS, "composed")[0]
    changed = {**o, answer: dict(o[answer], bare=False)}
    counts, events = a.joint(dict(O=o, I=changed, W=o), labels, {"O": frozen}, "composed", "bare")
    assert counts["joint"][a.WS]["flows"]["I_to_W"]["gain"] == 1
    assert counts["joint"][a.WS]["flows"]["O_to_I"]["loss"] == 1
    assert counts["joint"]["I_to_W_interaction"]["net"] == 1
    assert {(e["direction"], e["key"]) for e in events} == {
        ("gain", "I_to_W/workspace"),
        ("loss", "O_to_I/workspace"),
    }
    for e in events:
        assert len(e["observed"]) == len(e["opposite"]) == 8
        assert e["base"] == k and e["controls"] == frozen[k]
        assert all(v["bare"] == [True, True] for v in e["observed"][2:])
        assert all(v["bare"][0] == v["bare"][1] for v in e["opposite"])
    protected = a.edit_keys(k, a.WS, "composed")[2]
    changed[protected] = dict(o[protected], bare=False)
    counts, events = a.joint(dict(O=o, I=changed, W=o), labels, {"O": frozen}, "composed", "bare")
    assert counts["joint"][a.WS]["flows"]["I_to_W"]["gain"] == 1
    assert events == []


def test_resource_replay(tmp_path):
    run = reader.run
    raw = run.read(run.CONFIG)
    gb = 1 << 30
    pid = 123
    here = tmp_path.resolve()

    def save(name, data):
        (here / name).write_bytes(reader.encoded(data))

    def rows(name, data):
        (here / name).write_bytes(b"".join(reader.encoded(r) for r in data))

    sample = dict(gpu_uuid="one", clients=[], host=107 * gb, disk=60 * gb, gpu_free_mib=32000)
    window = here / "window.json"
    save(window.name, dict(passed=True, samples=[dict(sample, mono=15 * i) for i in range(5)]))
    admit = dict(passed=True, just_before=dict(sample, mono=61))
    first = dict(
        uuid="one", clients=[], free=31 * gb, available=107 * gb, disk=60 * gb, total=32 * gb
    )
    save("STARTED.json", dict(pid=pid))
    save(
        "ADMISSION.json",
        dict(
            resources=first,
            runtime=raw["expected_runtime"],
            limits=raw["resources"],
            snapshot=run.g.REV,
            repository=run.g.REPO,
        ),
    )
    name = "generation:0:0"
    phases = [
        "before_body_hash",
        "before_restore",
        "after_restore",
        name,
        "after_pulses",
        "complete",
    ]
    guards = [
        dict(first, phase=phase, clients=[pid], elapsed=2 * i) for i, phase in enumerate(phases)
    ]
    alloc = dict(
        phase=name,
        allocated_before=13 * gb,
        allocated_after=13 * gb,
        reserved_before=16 * gb,
        reserved_after=14 * gb,
    )

    def audit(g, entry=admit, allocation=alloc):
        rows("RESOURCES.jsonl", g)
        rows("ALLOCATOR.jsonl", [allocation])
        return reader.resources(here, window, [name], entry)

    assert audit(guards)["guards"] == 6
    for i, change in (
        (3, dict(clients=[pid, pid + 1])),
        (1, dict(available=55 * gb)),
        (4, dict(disk=49 * gb)),
        (5, dict(free=0)),
        (2, dict(uuid="two")),
        (3, dict(elapsed=3)),
        (3, dict(phase="generation:0:1")),
    ):
        bad = guards.copy()
        bad[i] = dict(bad[i], **change)
        with pytest.raises(ValueError):
            audit(bad)
    with pytest.raises(ValueError):
        audit(guards[:-1])
    with pytest.raises(ValueError, match="fresh admission"):
        audit(guards, entry=dict(admit, just_before=dict(sample, mono=121)))
    with pytest.raises(ValueError, match="generation allocator"):
        audit(guards, allocation=dict(alloc, reserved_before=31 * gb))


def test_exclusive_consistent(tmp_path):
    folder = tmp_path / "result"
    reader.write_or_compare({"a": b"closed"}, folder, True)
    with pytest.raises(FileExistsError):
        reader.write_or_compare({"a": b"replacement"}, folder, True)
    reader.write_or_compare({"a": b"closed"}, folder, False)
    with pytest.raises(ValueError, match="projection drift"):
        reader.write_or_compare({"a": b"replacement"}, folder, False)
