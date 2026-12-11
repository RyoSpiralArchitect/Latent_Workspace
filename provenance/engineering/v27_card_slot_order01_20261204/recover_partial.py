"""Read only the exact closed disk-floor failure. This cannot generate or turn it into a success."""

import argparse
import html
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_order as read  # noqa: E402
import run_v27_binding_calibration as guards  # noqa: E402
import v27_card_slot_panel as panel  # noqa: E402

SOURCE = "0f00f2b14403612c432df2a3a81de4025084c2ea"
TREE = "4cba260d14e0d78a7e5f2eae2dce60a509081087"
CHECKSUM = "d2dfce102297a6c9c21d0a47a2b27554526c0b190d47a9efaee969f59d3620c9"
FAIL = "0187b0843a44a9e28cb74c2d4c1038c793cdf98699c41ad1f5bad7a51a949999"
PREIMPORT = "e5a78cdaf8112fd0d85306eef851ee812334fe9b6d2014696728af2471e3e5f3"


def recover(tok):
    need = guards.need
    folder = HERE / "furnace"
    sums = (HERE / "preflight/RAW_SHA256SUMS").read_bytes()
    need(guards.sha(sums) == CHECKSUM, "independent remote raw manifest")
    expected = {n: h for h, n in (line.split() for line in sums.decode().splitlines())}
    need(
        expected["FAILED.json"] == FAIL
        and guards.manifest(folder).keys() == expected.keys()
        and not (folder / "FINISHED.json").exists()
        and not (folder / "BODY.json").exists(),
        "failure-only census",
    )
    for n, h in expected.items():
        need(guards.sha((folder / n).read_bytes()) == h, n)
    pre = (HERE / "preflight/PREIMPORT.json").read_bytes()
    need(guards.sha(pre) == PREIMPORT and json.loads(pre)["source_commit"] == SOURCE, "preimport")
    for n, h in json.loads(pre)["source_hashes"].items():
        need(guards.sha((ROOT / n).read_bytes()) == h, "source differs from acquisition: " + n)
    rows = panel.verified(tok)
    start, adm, before, failed = [
        json.loads((folder / (n + ".json")).read_bytes())
        for n in ("STARTED", "ADMISSION", "BODY_BEFORE", "FAILED")
    ]
    need(
        (
            start["source_commit"],
            start["source_tree"],
            start["route"],
            start["no_retry"],
            start["planned"],
            start["policy"],
            start["input_seal_sha256"],
        )
        == (
            SOURCE,
            TREE,
            "original_inline",
            True,
            128,
            panel.POLICY,
            guards.sha(panel.PLAN.read_bytes()),
        ),
        "role/source",
    )
    need(
        before["sha256"] == read.core.ORIGINAL_SHA
        and failed["exception"] == "ValueError"
        and failed["message"] == "disk safety floor"
        and failed["completed"] == 42,
        "failure identity",
    )
    raw = read.core.lines(folder / "ROWS.jsonl")
    n = len(raw)
    need(n == 42 and [r["id"] for r in raw] == [r["id"] for r in rows[:n]], "closed ordered prefix")
    result = read.summarize(rows, raw, tok)
    need(
        result["counts"]["all"]["missing"] == len(rows) - n
        and result["counts"]["all"]["invalid"] == 0,
        "decode and missingness",
    )
    config = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    lim, first = adm["limits"], adm["resources"]
    need(
        lim == config["resources"]
        and adm["runtime"] == config["expected_runtime"]
        and (adm["repository"], adm["snapshot"]) == (guards.REPO, guards.REV),
        "runtime",
    )
    g = guards.GIB
    need(
        not first["clients"]
        and first["free"] >= lim["admission_free_gib"] * g
        and first["available"] >= lim["host_admission_available_gib"] * g,
        "physical admission",
    )
    resource = read.core.lines(folder / "RESOURCES.jsonl")
    alloc = read.core.lines(folder / "ALLOCATOR.jsonl")
    phases = ["before_body_hash"]
    ticks = []
    for i, r in enumerate(raw):
        steps = [f"generation:{j}" for j in range(len(r["token_ids"]))]
        phases.extend([f"cell:{i}", *steps])
        ticks.extend(steps)
    emitted = len(ticks)
    phases.extend([f"cell:{n}", "generation:0", "generation:1"])
    ticks.extend(["generation:0", "generation:1"])
    need(
        [r["phase"] for r in resource] == phases and [a["phase"] for a in alloc] == ticks,
        "all physical guards, including interrupted cell",
    )
    need(
        all(
            0
            <= a["allocated_before"]
            == a["allocated_after"]
            <= a["reserved_after"]
            <= a["reserved_before"]
            <= lim["allocator_cap_gib"] * g
            for a in alloc
        ),
        "allocator",
    )
    elapsed = [r["elapsed"] for r in resource]
    need(
        elapsed == sorted(elapsed) and 0 <= elapsed[0] <= elapsed[-1] <= lim["max_elapsed_seconds"],
        "wall",
    )
    for r in [first, *resource]:
        need(
            r["total"] == first["total"]
            and r["uuid"] == first["uuid"]
            and set(r["clients"]) <= {start["pid"]}
            and r["available"] >= lim["host_abort_available_gib"] * g
            and r["free"] >= lim["abort_free_gib"] * g,
            "GPU/host",
        )
    floor = lim["disk_free_gib"] * g
    need(
        all(r["disk"] >= floor for r in [first, *resource[:-1]]) and resource[-1]["disk"] < floor,
        "exact first failing disk guard",
    )
    return (
        result
        | dict(
            status="PARTIAL_DISK_FLOOR_STOP_NOT_COMPLETE",
            source_commit=SOURCE,
            independent_raw_manifest_sha256=CHECKSUM,
            failed_sha256=FAIL,
            after_body_hash="UNAVAILABLE",
            completed_prefix_ids=[r["id"] for r in rows[:n]],
            interrupted_no_saved_reply=rows[n]["id"],
            never_entered_ids=[r["id"] for r in rows[n + 1 :]],
            saved_token_ids=emitted,
            allocator_guards=len(alloc),
            resource_samples=len(resource),
            disk_floor_bytes=floor,
            admission_available_bytes=first["disk"],
            last_guard=resource[-1],
        ),
        rows,
        raw,
    )


def overview(rep, rows, raw):
    by = {o["id"]: o for o in raw}
    desc = {v["id"]: v for v in rep["endpoints"]}
    out = [
        "# Partial literal panel: 42 recorded; 86 missing",
        "",
        "This is not a completed panel. Only the earlier 42 closed replies can be decoded. "
        "One subsequent cell entered generation with no saved reply; 85 did not enter. "
        "Every planned slot is listed below. [Literal records and target IDs](INPUTS.jsonl).",
        "",
        "| ID | Card / position | Gold | Neighbor | Literal reply | Strict | Bare role |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        k = r["id"]
        if k in by:
            literal = (
                "<code>"
                + html.escape(json.dumps(by[k]["text"], ensure_ascii=False), quote=False).replace(
                    "|", "&#124;"
                )
                + "</code>"
            )
        else:
            literal = (
                "— interrupted; no saved reply"
                if k == rep["interrupted_no_saved_reply"]
                else "— never entered"
            )
        out.append(
            f"| {k} | {r['card']} / {r['position']} | {r['gold']} | {r['neighbor']} | "
            f"{literal} | {desc[k]['strict']} | {desc[k]['label']} |"
        )
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    report, rows, raw = recover(panel.form.tokenizer(a.tokenizer))
    for path, s in [
        (
            HERE / "PARTIAL_REPORT.json",
            json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n",
        ),
        (HERE / "PARTIAL_LITERALS.md", overview(report, rows, raw)),
    ]:
        if a.write:
            with path.open("x") as f:
                f.write(s)
        guards.need(path.read_bytes() == s.encode(), "offline partial publication differs")
    print(
        json.dumps(
            dict(
                all=report["all"],
                pairs={k: report["contrasts"][k] for k in panel.AXES},
                interrupted=report["interrupted_no_saved_reply"],
                never_entered=len(report["never_entered_ids"]),
            ),
            sort_keys=True,
        )
    )
