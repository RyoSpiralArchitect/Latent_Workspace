"""Replay the same physical and token guards as inline, requiring the actual cut-4 route."""

import json
import re

import v27_card_workspace_pair as panel
from read_v27_single_inline import ORIGINAL_SHA, lines
from run_v27_binding_calibration import manifest, need, sha

ROOT = panel.ROOT


def replay(
    folder,
    tok,
    *,
    expected_terminal_sha256,
    source,
    report_fn,
    panel=panel,
):
    from run_v27_binding_calibration import GIB, REPO, REV

    inputs, planned, terminal = panel, panel.PLANNED, panel.FINISHED

    rows = inputs.verified(tok)
    need(len(rows) == planned, "prospective planned census")
    end_raw = (folder / "FINISHED.json").read_bytes()
    need(sha(end_raw) == expected_terminal_sha256, "independently recorded terminal SHA")
    end = json.loads(end_raw)
    files = manifest(folder)
    need(
        end["files"] == files
        and set(files)
        == {
            "STARTED.json",
            "BODY_BEFORE.json",
            "BODY.json",
            "ADMISSION.json",
            "RESOURCES.jsonl",
            "ROWS.jsonl",
            "ALLOCATOR.jsonl",
        },
        "complete sealed file set",
    )
    start, body, before, adm = [
        json.loads((folder / f"{n}.json").read_bytes())
        for n in ("STARTED", "BODY", "BODY_BEFORE", "ADMISSION")
    ]
    need(
        re.fullmatch("[0-9a-f]{40}", source)
        and start["source_commit"] == end["source_commit"] == source
        and start["source_tree"] == end["source_tree"],
        "source lineage",
    )
    need(
        start["policy"] == inputs.POLICY
        and start["input_seal_sha256"] == end["input_seal_sha256"] == sha(inputs.PLAN.read_bytes())
        and start["planned"] == end["completed"] == planned
        and end["status"] == terminal
        and start["route"] == end["route"] == panel.ROUTE
        and start["cut"] == end["cut"] == panel.CUT
        and start["inline_terminal_sha256"] == end["inline_terminal_sha256"] == panel.TERM
        and start["workspace_inputs_sha256"]
        == end["workspace_inputs_sha256"]
        == panel.WORKSPACE_INPUTS
        and start["no_retry"] is True
        and end["updates"] == 0
        and (adm["repository"], adm["snapshot"]) == (REPO, REV),
        "role and plan",
    )
    need(
        body == {"before": ORIGINAL_SHA, "after": ORIGINAL_SHA, "equal": True}
        and before == json.loads((panel.FORMER / "furnace/BODY_BEFORE.json").read_bytes())
        and before["sha256"] == ORIGINAL_SHA,
        "original body before/after",
    )
    obs = lines(folder / "ROWS.jsonl")
    need([o["id"] for o in obs] == [r["id"] for r in rows], "one ordered reply per cell")
    report = report_fn(rows, obs, tok)
    need(
        not any(c["invalid"] or c["missing"] for c in report["counts"].values()),
        "invalid terminal row",
    )
    guards, alloc = lines(folder / "RESOURCES.jsonl"), lines(folder / "ALLOCATOR.jsonl")
    p = json.loads((ROOT / "configs/v27/DIAGNOSTIC_01.json").read_bytes())
    limits, first = adm["limits"], adm["resources"]
    need(
        limits == p["resources"] and adm["runtime"] == p["expected_runtime"],
        "qualified runtime/floors",
    )
    phases = ["before_body_hash"]
    token_phases = []
    for i, o in enumerate(obs):
        steps = [f"generation:{j}" for j in range(len(o["token_ids"]))]
        phases.extend([f"cell:{i}", *steps])
        token_phases.extend(steps)
    need(
        [g["phase"] for g in guards] == [*phases, "after_generation", "complete"], "guard sequence"
    )
    need(
        [a["phase"] for a in alloc] == token_phases
        and all(
            0
            <= a["allocated_before"]
            == a["allocated_after"]
            <= a["reserved_after"]
            <= a["reserved_before"]
            <= limits["allocator_cap_gib"] * GIB
            for a in alloc
        ),
        "allocator/steps",
    )
    need(
        not first["clients"]
        and first["free"] >= limits["admission_free_gib"] * GIB
        and first["available"] >= limits["host_admission_available_gib"] * GIB,
        "admission",
    )
    elapsed = [g["elapsed"] for g in guards]
    need(
        elapsed == sorted(elapsed)
        and 0 <= elapsed[0] <= elapsed[-1] <= limits["max_elapsed_seconds"],
        "elapsed",
    )
    for g in [first, *guards]:
        need(
            g["uuid"] == first["uuid"]
            and g["total"] == first["total"]
            and set(g["clients"]) <= {start["pid"]}
            and g["disk"] >= limits["disk_free_gib"] * GIB
            and g["available"] >= limits["host_abort_available_gib"] * GIB
            and g["free"] >= limits["abort_free_gib"] * GIB,
            "physical safety",
        )
    return report | dict(
        source_commit=source, terminal_sha256=sha(end_raw), generated_tokens=len(alloc)
    )
