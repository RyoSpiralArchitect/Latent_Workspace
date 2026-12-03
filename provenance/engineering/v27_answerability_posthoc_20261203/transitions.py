"""Offline only: four-outcome transition tables for authenticated, completed V27 free answers."""

import argparse
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
import v27_free_readout as free  # noqa: E402

SOURCE = "0a1ae6cc3d50de08c039a658f41ad4c83e0d7748"
PLAN = ROOT / "configs/v27/DIAGNOSTIC_01.json"
ROLES = ("base", "arm_A", "arm_B")
OUTCOMES = ("Yes", "No", "Unknown", "unparsed")


def require(ok, explanation):
    if not ok:
        raise ValueError(explanation)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def official(raw, expected):
    """Authenticates only the source and files consumed by this offline analysis."""
    raw = Path(raw)
    plan = json.loads(PLAN.read_bytes())
    require(re.fullmatch(r"[0-9a-f]{64}", expected), "supply independently obtained terminal SHA")
    terminal = (raw / "FINISHED.json").read_bytes()
    require(sha(terminal) == expected, "wrong diagnostic terminal SHA")
    end = json.loads(terminal)
    require(
        end["status"] == plan["pass_status"]
        and end["completed_roles"] == list(ROLES)
        and end["new_sequences"] == sum(free.PLANNED_SEQUENCES.values())
        and end["native_weight_updates"] == 0,
        "incomplete diagnostic terminal",
    )

    def bound(name, sub=None):
        p = raw / name
        require(not p.is_symlink() and p.is_file(), f"missing/linked {name}")
        body = p.read_bytes()
        rec = {"bytes": len(body), "sha256": sha(body)}
        require(end["files"][name] == rec, f"dispatcher hash: {name}")
        if sub is not None:
            require(sub["files"][name.split("/", 1)[1]] == rec, f"role hash: {name}")
        return body

    start = json.loads(bound("STARTED.json"))
    seal = start["seal"]
    require(seal["source_commit"] == SOURCE and start["plan"] == plan, "sealed diagnostic source")
    for name in (free.PLAN, "configs/v27/DIAGNOSTIC_01.json", "scripts/v27_free_readout.py"):
        require(
            sha((ROOT / name).read_bytes()) == seal["source_hashes"][name], f"local input {name}"
        )
    for role in ROLES:
        role_end = json.loads(bound(f"{role}/FINISHED.json"))
        require(
            role_end["status"] == f"V27_DIAGNOSTIC_{role.upper()}_COMPLETE"
            and role_end["new_sequences"] == free.PLANNED_SEQUENCES[role],
            f"unfinished {role}",
        )
        role_start = json.loads(bound(f"{role}/STARTED.json", role_end))
        require(
            role_start["role"] == role
            and role_start["seal"] == seal
            and role_start["plan"] == plan,
            f"mismatched role source: {role}",
        )
        for file in ("free/FREE.json", "free/free.jsonl"):
            bound(f"{role}/{file}", role_end)
    return end


def unit_table(pairs):
    corpus = free.load_plan()
    family_ids = {f["id"] for f in corpus["facts"]}
    group = defaultdict(Counter)
    per_family = {k: defaultdict(Counter) for k in sorted(family_ids)}
    per_unit = []
    seen = set()
    for a, b in pairs:
        require(free.key(a) == free.key(b), "mismatched unit")
        if a["kind"] != "fact":
            continue
        k = free.key(a)
        require(k not in seen and k[0] in family_ids, "duplicate or unknown fact unit")
        seen.add(k)
        src, route, gold = a["id"], a["route"], a["gold"]
        require(gold == b["gold"] and gold in OUTCOMES[:3], "invalid official gold")
        oa, ob = (r["parsed"] if r["parsed"] is not None else "unparsed" for r in (a, b))
        require(oa in OUTCOMES and ob in OUTCOMES, "invalid logged parse")
        group[route, gold][oa, ob] += 1
        per_family[src][route, gold][oa, ob] += 1
        per_unit.append(
            dict(
                family=src,
                route=route,
                gold=gold,
                variant=a["variant"],
                seed=a["seed"],
                base=oa,
                ft=ob,
            )
        )

    def format_group(c):
        return {
            "units": c.total(),
            "base": {v: sum(c[v, b] for b in OUTCOMES) for v in OUTCOMES},
            "ft": {v: sum(c[a, v] for a in OUTCOMES) for v in OUTCOMES},
            "base_to_ft": {a: {b: c[a, b] for b in OUTCOMES} for a in OUTCOMES},
        }

    sizes = {
        (r, g): n
        for r in ("workspace", "inline")
        for g, n in (("Yes", 32), ("No", 32), ("Unknown", 16))
    }
    sizes["empty", "Unknown"] = 16
    require(set(group) == set(sizes) and len(seen) == 176, "route, gold and empty census")
    for (r, g), n in sizes.items():
        require(group[r, g].total() == n, "route denominator")
        require(all(v[r, g].total() == n // 8 for v in per_family.values()), "family denominator")
    result = {
        "distinct_families": len(per_family),
        "fact_units": len(seen),
        "outcomes": list(OUTCOMES),
        "by_route_gold": {f"{r}/{g}": format_group(group[r, g]) for r, g in sizes},
        "by_family_nonzero": {
            f: {
                f"{r}/{g}": {f"{a}->{b}": count for (a, b), count in sorted(v[r, g].items())}
                for r, g in sizes
            }
            for f, v in per_family.items()
        },
        "unit_index": per_unit,
    }
    return result


def analyze(raw, expected):
    official(raw, expected)
    raw = Path(raw)
    out = {
        "status": "POSTHOC_DESCRIPTIVE_ONLY_NO_GATE",
        "source": SOURCE,
        "terminal_sha256": expected,
        "arms": {},
    }
    for arm in ROLES[1:]:
        _, pairs = free.compare(raw / "base/free", raw / arm / "free", arm)
        out["arms"][arm] = unit_table(pairs)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, required=True)
    cli.add_argument("--terminal-sha256", required=True)
    args = cli.parse_args()
    print(json.dumps(analyze(args.raw, args.terminal_sha256), indent=2, sort_keys=True))
