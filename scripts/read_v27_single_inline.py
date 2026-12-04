"""Offline literal readout; keep all 64 planned slots, operand joins and layout pairs."""

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import v27_single_inline_panel as panel  # noqa: E402
from run_v27_binding_calibration import manifest, need, output_tokens, sha  # noqa: E402

ORIGINAL_SHA = "9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189"
FINISHED = "V27_SINGLE_OWNER_ORIGINAL_INLINE_COMPLETE"
CATEGORIES = (
    "exact",
    "wrong_palette",
    "other_bare_word",
    "other_eos",
    "length",
    "invalid",
    "missing",
)


def classify(row, observation, tok):
    if observation is None:
        return "missing"
    try:
        for key in ("id", "query_ids", "memory_ids"):
            need(observation[key] == row[key], "input mismatch")
        ids = observation["token_ids"]
        need(
            isinstance(ids, list)
            and all(type(i) is int and 0 <= i < tok.get_vocab_size() for i in ids),
            "IDs",
        )
        literal = output_tokens(tok, observation, panel.CAP)
        need(literal["text"] == observation["text"], "decoded suffix mismatch")
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        return "invalid"
    text = literal["text"]
    if literal["stop_reason"] == "length":
        return "length"
    if text == row["gold"]:
        return "exact"
    if text in panel.PALETTE:
        return "wrong_palette"
    return "other_bare_word" if re.fullmatch(r"[A-Za-z]+", text) else "other_eos"


def summarize(rows, observations, tok):
    expected = {r["id"] for r in rows}
    by_id = {r["id"]: r for r in observations}
    need(len(by_id) == len(observations) and by_id.keys() <= expected, "duplicate or unexpected ID")
    labels = {r["id"]: classify(r, by_id.get(r["id"]), tok) for r in rows}
    counts, units, edges = {}, [], []
    for family in ("revisions", "intersections"):
        for role in ("direct", "compose"):
            selected = [r for r in rows if (r["family"], r["role"]) == (family, role)]
            census = Counter(labels[r["id"]] for r in selected)
            counts[f"{family}:{role}"] = {k: census[k] for k in CATEGORIES} | {
                "planned": len(selected)
            }
    for r in (r for r in rows if r["role"] == "compose"):
        d = [labels[i] for i in r["required_direct"]]
        c = labels[r["id"]]
        joint = (
            "unavailable"
            if any(s in {"missing", "invalid"} for s in [*d, c])
            else ("all_direct_exact" if all(s == "exact" for s in d) else "direct_not_all_exact")
            + "/"
            + ("compose_exact" if c == "exact" else "compose_not_exact")
        )
        units.append(
            {
                k: r[k]
                for k in ("family", "group", "world", "layout", "unit", "id", "required_direct")
            }
            | dict(direct=d, composed=c, gold=r["gold"], joint=joint)
        )
    for group in panel.GROUPS:
        for layout in (0, 1):
            pair = [u for u in units if (u["group"], u["layout"]) == (group, layout)]
            need(
                [u["world"] for u in pair] == [0, 1] and pair[0]["gold"] != pair[1]["gold"],
                "fixed changed edge",
            )
            edges.append(
                dict(
                    group=group,
                    layout=layout,
                    endpoints=[u["id"] for u in pair],
                    direct_qualified=None
                    if any(s in ("invalid", "missing") for u in pair for s in u["direct"])
                    else all(all(s == "exact" for s in u["direct"]) for u in pair),
                    both_composed_exact=None
                    if any(u["composed"] in ("invalid", "missing") for u in pair)
                    else all(u["composed"] == "exact" for u in pair),
                )
            )
    return dict(
        planned=len(rows),
        observed=len(observations),
        counts=counts,
        units=units,
        edges=edges,
        joint_counts={
            f: dict(Counter(u["joint"] for u in units if u["family"] == f))
            for f in ("revisions", "intersections")
        },
        winner="none",
        old_gate="FAIL",
        non_regression="NOT_ESTABLISHED",
    )


def lines(p):
    return [json.loads(s) for s in p.read_bytes().splitlines()]


def replay(
    folder,
    tok,
    *,
    expected_terminal_sha256,
    source,
    inputs=panel,
    planned=64,
    terminal=FINISHED,
    report_fn=summarize,
):
    """Shared physical/token ledger audit; each entry point binds its panel and scoring function."""
    from run_v27_binding_calibration import GIB, REPO, REV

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
        and start["route"] == end["route"] == "original_inline"
        and start["no_retry"] is True
        and end["updates"] == 0
        and (adm["repository"], adm["snapshot"]) == (REPO, REV),
        "role and plan",
    )
    need(
        body == {"before": ORIGINAL_SHA, "after": ORIGINAL_SHA, "equal": True}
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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--folder", required=True, type=Path)
    p.add_argument("--source", required=True)
    p.add_argument("--terminal-sha256", required=True)
    p.add_argument("--tokenizer", required=True, type=Path)
    p.add_argument("--write", type=Path)
    a = p.parse_args()
    report = replay(
        a.folder,
        panel.form.tokenizer(a.tokenizer),
        source=a.source,
        expected_terminal_sha256=a.terminal_sha256,
    )
    if a.write:
        with a.write.open("x") as f:
            f.write(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n")
    print(
        json.dumps({k: v for k, v in report.items() if k not in ("units", "edges")}, sort_keys=True)
    )
