"""Synthetic receipts only. These tests never create or use a model."""

import io
import json
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read as r  # noqa: E402

sys.path[:0] = [str(r.ROOT / "src"), str(r.ROOT / "scripts")]
import v27_free_readout as free  # noqa: E402
import v27_mech_readout as mech  # noqa: E402


@pytest.fixture(scope="module")
def source_map():
    paths = ["src", "scripts", "tests", "configs", "data/v10", "pyproject.toml"]
    archived = subprocess.check_output(["git", "archive", r.SOURCE, *paths], cwd=r.ROOT)
    with tarfile.open(fileobj=io.BytesIO(archived)) as archive:
        hashes = {f.name: r.sha(archive.extractfile(f).read()) for f in archive if f.isfile()}
    assert len(hashes) == 871 and r.sha(r.canonical(hashes)) == r.SOURCE_MAP
    return hashes


def write(path, obj):
    path.write_text(json.dumps(obj))


def bank(role, cut, fam):
    plan = r.read(r.ROOT / r.MECH)
    values = dict(
        inline_yes=1,
        inline_no=-1,
        right_yes=2 if cut == 4 else -2,
        right_no=0,
        wrong_yeslike=-3,
        wrong_nolike=-1,
        empty=0,
        neutral=0,
    )
    obs = {}
    for k in plan["conditions"]:
        m = values[k]
        obs[k] = dict(
            yes=m, no=0, margin=m, predicted_yes=m > 0, logits_sha256=r.sha((fam + k).encode())
        )
        if k in mech.LATENT:
            obs[k].update(
                lens={str(j): m for j in range(cut, 33)}, terminal_lens_minus_native_margin=0
            )
    patches = []
    for j in mech.patch_boundaries(cut, 32):
        for a, b in mech.PAIRS:
            m = obs[a]["margin"] if j == 32 else obs[b]["margin"] + 0.5
            patches.append(
                dict(
                    boundary=j,
                    donor=a,
                    recipient=b,
                    margin=m,
                    patched_logits_sha256=obs[a]["logits_sha256"],
                    shift=m - obs[b]["margin"],
                    donor_minus_recipient=obs[a]["margin"] - obs[b]["margin"],
                )
            )
    return dict(
        cut=cut,
        id=fam,
        observed=obs,
        patches=patches,
        native_forwards=54,
        exact_self_patches=16,
        exact_trace_identities=6,
        exact_terminal_patches=6,
        prejoin_nonempty_query_exact=True,
    )


def reseal(d, end=None):
    p = d / "FINISHED.json"
    end = r.read(p) if end is None else end
    end["files"] = {
        x.relative_to(d).as_posix(): dict(bytes=x.stat().st_size, sha256=r.digest(x))
        for x in d.rglob("*")
        if x.is_file() and x != p
    }
    write(p, end)
    return r.digest(p)


def fixture(tmp, role, hashes):
    d = tmp / role
    (d / "free").mkdir(parents=True)
    (d / "mech").mkdir()
    dp = r.read(r.ROOT / r.PLAN)
    check = dict(
        schema="pre-import-source-check-v1",
        source_commit=r.SOURCE,
        entry=r.ENTRY,
        source_files=871,
        untracked_check="all",
        isolated_python=True,
        fresh_bytecode_cache=True,
    )
    write(
        d / "STARTED.json",
        dict(
            role=role,
            seal=dict(source_commit=r.SOURCE, source_hashes=hashes),
            plan=dp,
            source_check=check,
        ),
    )
    chain = {
        k: dp[k] for k in ("primary_source_commit", "primary_plan_sha256", "primary_seal_sha256")
    }
    chain.update(
        primary_terminal_sha256="fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218",
        training_raw_terminal_sha256="42ca64ebb3bfb21d101d9ec741a593d7fdad922752a4fd30ffff22531c22a689",
        training_terminal_sha256="169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949",
        preservation_terminal_sha256="f" * 64,
    )
    write(d / "PREDECESSORS.json", chain)
    write(
        d / "WEIGHT_IDENTITY.json", dict(before=r.WEIGHTS[role], after=r.WEIGHTS[role], equal=True)
    )
    write(d / "INFERENCE_POLICY.json", dict(native_sha256=r.WEIGHTS[role]))
    for name in (
        "ORIGINAL_IDENTITY.json",
        "HOST_RESOURCES.jsonl",
        "RESOURCES.jsonl",
        "free/allocator.jsonl",
    ):
        write(d / name, {})
    c = free.load_plan()
    count = 0
    with (d / "free/free.jsonl").open("w") as f:
        for spec in free.specs(c, role):
            t = spec["gold"] or "A line."
            if spec["kind"] == "fact" and spec["cut"] == 8:
                t = "No." if spec["gold"] == "Yes" else "Unable to say."
            row = dict(
                **spec,
                role=role,
                query_ids=[3],
                memory_ids=[4] if spec["cut"] else [],
                token_ids=[2],
                generated_tokens=1,
                max_new_tokens=spec["cap"],
                text=t,
                temperature=c["temperature"],
                top_p=c["top_p"],
                stop_reason="eos",
                **free.score(spec, t),
            )
            f.write(json.dumps(row) + "\n")
            count += 1
    fs = dict(
        schema="v27-free-complete-01",
        role=role,
        corpus_sha256=free.CORPUS_SHA256,
        num_sequences=count,
        new_sequences=count,
        generated_tokens=count,
        stop_counts={"eos": count},
        sha256=r.digest(d / "free/free.jsonl"),
    )
    for name in ("free/FREE.json", "FREE_SUMMARY.json"):
        write(d / name, fs)
    plan = r.read(r.ROOT / r.MECH)
    cuts = plan["roles"][role]
    if role != "base":
        write(d / "RESTORE.json", dict(exact=True, arm=role, cut=cuts[0]))
    rows = [bank(role, cut, f["id"]) for cut in cuts for f in plan["families"]]
    write(
        d / "mech/INPUTS.json",
        [
            dict(
                id=f["id"],
                conditions={
                    k: {
                        "prompt": [1],
                        "memory": [] if k in ("empty", "inline_yes", "inline_no") else [i],
                    }
                    for i, k in enumerate(plan["conditions"])
                },
            )
            for f in plan["families"]
        ],
    )
    for row in rows:
        write(d / f"mech/cut{row['cut']}_{row['id']}.json", row)
    n = len(rows)
    ms = dict(
        role=role,
        cuts=cuts,
        families=8,
        input_sha256=r.digest(d / "mech/INPUTS.json"),
        new_sequences=0,
        native_weight_updates=0,
        native_forwards=n * 54,
        exact_self_patches=n * 16,
        exact_terminal_patches=n * 6,
        exact_trace_identities=n * 6,
        descriptive_by_cut=mech.summarize(rows),
    )
    for name in ("mech/MECHANISM.json", "MECH_SUMMARY.json"):
        write(d / name, ms)
    end = dict(
        status=f"V27_DIAGNOSTIC_{role.upper()}_COMPLETE",
        role=role,
        new_sequences=count,
        weight_deletions=0,
        native_weight_updates=0,
        judge_calls=0,
        outcome=dict(
            new_sequences=count, checkpoint_saves=0, native_weight_updates=0, judge_calls=0, **chain
        ),
    )
    return d, reseal(d, end)


@pytest.mark.parametrize("role", r.ROLES)
def test_role_no_global_needed(tmp_path, source_map, role):
    d, pin = fixture(tmp_path, role, source_map)
    rep = r.report(d, role, pin)
    expected = {"base": (328, 864), "arm_A": (248, 432), "arm_B": (248, 432)}
    assert (rep["free_sequences"], rep["mechanism_native_forwards"]) == expected[role]
    f = rep["free_fact_by_family"]["f01"]
    assert rep["free_fact_by_route"]["empty"]["observed_by_authored_gold"]["Unknown"] == dict(
        Yes=0, No=0, Unknown=16, unparsed=0
    )
    assert rep["free_fact_by_route"]["inline"]["opposite_fact_wording_seed_pairs"] == dict(
        correct_both=32, n=32
    )
    assert f["empty"]["observed_by_authored_gold"] == {
        "Unknown": dict(Yes=0, No=0, Unknown=2, unparsed=0)
    }
    assert f["inline"]["opposite_fact_wording_seed_pairs"] == dict(correct_both=4, n=4)
    if role != "arm_B":
        assert f["workspace@4"]["opposite_fact_wording_seed_pairs"]["correct_both"] == 4
    if role != "arm_A":
        assert f["workspace@8"]["observed_by_authored_gold"]["Unknown"]["unparsed"] == 2
        assert f["workspace@8"]["opposite_fact_wording_seed_pairs"]["correct_both"] == 0
    for row in rep["untreated_endpoints"]:
        assert row["routes"]["inline"]["correct_both"]
        assert row["routes"]["workspace"]["correct_both"] == (row["cut"] == 4)
        assert row["wrong_record_workspace"] == dict(
            yeslike_margin=-3, nolike_margin=-1, yeslike_minus_nolike=-2
        )
    assert "wrong record has no gold" in r.render(rep)
    assert "block 32 = donor recovery control" in r.render(rep)


def test_pin_tamper_eligibility(tmp_path, source_map):
    d, pin = fixture(tmp_path, "arm_A", source_map)
    with pytest.raises(ValueError, match="terminal SHA"):
        r.report(d, "arm_A", "0" * 64)
    p = d / "mech/cut4_badge.json"
    p.write_bytes(p.read_bytes() + b" ")
    with pytest.raises(ValueError, match="manifest mismatch"):
        r.report(d, "arm_A", pin)
    end = r.read(d / "FINISHED.json")
    end["status"] = "INCOMPLETE_NO_RETRY"
    with pytest.raises(ValueError, match="not complete"):
        r.report(d, "arm_A", reseal(d, end))


@pytest.mark.parametrize(
    "bad,match",
    [
        ("wrong_source", "source seal"),
        ("wrong_plan", "diagnostic plan"),
        ("missing", "mechanism files"),
        ("patch", "patch cells"),
        ("donor", "terminal donor control"),
        ("free", "exact planned row"),
        ("required", "required role files"),
        ("linked", "non-regular path"),
    ],
)
def test_semantic_damage_even_if_resealed(tmp_path, source_map, bad, match):
    d, _ = fixture(tmp_path, "arm_B", source_map)
    if bad.startswith("wrong_"):
        p = d / "STARTED.json"
        obj = r.read(p)
        if bad == "wrong_source":
            obj["seal"]["source_hashes"][r.PLAN] = "0" * 64
        else:
            obj["plan"]["no_retry"] = False
        write(p, obj)
    elif bad == "missing":
        (d / "mech/cut8_key.json").unlink()
    elif bad == "required":
        (d / "free/allocator.jsonl").unlink()
    elif bad == "linked":
        p = d / "mech/INPUTS.json"
        dest = tmp_path / "external.json"
        p.rename(dest)
        p.symlink_to(dest)
    elif bad in ("patch", "donor"):
        p = d / "mech/cut8_key.json"
        obj = r.read(p)
        if bad == "patch":
            obj["patches"][0] = obj["patches"][1]
        else:
            obj["patches"][-1]["patched_logits_sha256"] = "0" * 64
        write(p, obj)
    else:
        p = d / "free/free.jsonl"
        rows = p.read_text().splitlines()
        rows[-1] = rows[-2]
        p.write_text("\n".join(rows) + "\n")
        fs = r.read(d / "free/FREE.json")
        fs["sha256"] = r.digest(p)
        for name in ("free/FREE.json", "FREE_SUMMARY.json"):
            write(d / name, fs)
    with pytest.raises(ValueError, match=match):
        r.report(d, "arm_B", reseal(d))
