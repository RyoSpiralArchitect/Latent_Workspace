"""Off-host independent recount: standard library, raw inputs/replies, no training or inference."""

import argparse
import hashlib
import json
import re
import statistics
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "v27_card_name_content01_20261204"


def obj(path):
    return json.loads(path.read_bytes())


def lines(path):
    return list(map(json.loads, path.read_bytes().splitlines()))


def check(value, message):
    if not value:
        raise ValueError(message)


def verify():
    report = obj(HERE / "PAIRED_REPORT.json")
    rows = lines(OLD / "INLINE_INPUTS.jsonl")
    qws = lines(OLD / "WORKSPACE_PAIRS.jsonl")
    ia, wa = [lines(d / "furnace/ROWS.jsonl") for d in (OLD, HERE)]
    parsed = lines(HERE / "PAIRED_ROWS.jsonl")
    ids = [r["id"] for r in rows]
    check(len(ids) == len(set(ids)) == 256, "frozen census")
    check(all(ids == [r["id"] for r in x] for x in (qws, ia, wa, parsed)), "two full raw routes")
    alts = obj(OLD / "INPUT_SEAL.json")["first_step_alternatives"]
    derived = []
    for row, q, a, b, j in zip(rows, qws, ia, wa, parsed, strict=True):
        check(a["query_ids"] == row["query_ids"] and a["memory_ids"] == [], "physical inline")
        check(
            b["query_ids"] == q["query_ids"] and b["memory_ids"] == q["memory_ids"] != [],
            "physical Workspace",
        )
        check(
            q["join_sha256"] == row["join_sha256"] == b["join_sha256"] == j["join_sha256"],
            "identity",
        )
        check(
            b["route_witness"]["nonempty_memory_forwards"] == len(b["token_ids"]), "every forward"
        )
        check(
            b["route_witness"]["cut"] == 4
            and b["route_witness"]["memory_sha256"] == q["memory_sha256"],
            "witness",
        )
        record = {}
        for name, o in (("inline", a), ("workspace", b)):
            gold, neighbor, dec = row["gold"], row["neighbor"], o["first_decision"]
            vals, tok = dec["alternatives"], o["token_ids"]
            is_exact = tok == row["target_ids"] and o["stop_reason"] == "eos"
            bare_neighbor = o["stop_reason"] == "eos" and o["text"] in (
                neighbor,
                neighbor.capitalize(),
            )
            lower = vals[gold] - vals[neighbor]
            case = max(vals[gold], vals[gold.capitalize()]) - max(
                vals[neighbor], vals[neighbor.capitalize()]
            )
            colors = {
                gold: "target",
                neighbor: "neighbor",
                row["other_only"]: "other_only",
                row["absent"]: "absent",
            }
            word = next((c.lower() for c, i in alts.items() if i == tok[0]), None)
            role = colors.get(word, "not_palette")
            check(tok[0] == dec["argmax_id"] and dec["top_ties"] >= 1, "vocabulary decision")
            joined = j[name]
            check(
                (is_exact, bare_neighbor, lower, case, role)
                == (
                    joined["strict"] == "exact",
                    joined["label"] == "neighbor",
                    joined["lower_margin"],
                    joined["case_max_margin"],
                    joined["first_role"],
                ),
                "raw reclassification",
            )
            check(
                (o["text"], tok, o["stop_reason"])
                == (joined["text"], joined["token_ids"], joined["stop"]),
                "literal suffix",
            )
            record[name] = dict(
                exact=is_exact,
                neighbor=bare_neighbor,
                lower=lower,
                case=case,
                vocab_top_ties=dec["top_ties"],
                actual_first=role,
                first_id=tok[0],
                stop=o["stop_reason"],
                text=o["text"],
                exactly_newline=bool(o["text"]) and not o["text"].strip(),
            )
        derived.append((row, record))
    groups = {"all": derived, "primary_permit_first_slot2": [], "other_224": []}
    for row, v in derived:
        focal = (row["card"], row["card_line"], row["position"]) == ("permit", "first", "second")
        groups["primary_permit_first_slot2" if focal else "other_224"].append((row, v))
        groups.setdefault("n{n}b{b}l{l}s{s}".format(**row), []).append((row, v))
    result = {}
    for name, items in groups.items():
        s = report["sections"][name]
        check(s["n"] == len(items), "stratum size")
        data = {}
        for label, key in (("strict_pair", "exact"), ("neighbor_pair", "neighbor")):
            votes = Counter((r["inline"][key], r["workspace"][key]) for _, r in items)
            counts = dict(
                both=votes[1, 1],
                inline_only=votes[1, 0],
                workspace_only=votes[0, 1],
                neither=votes[0, 0],
            )
            check(counts == s[label], "paired counts")
            data[label] = counts
        for label, key in (("lower_margin", "lower"), ("case_max_margin", "case")):
            ds = [r["workspace"][key] - r["inline"][key] for _, r in items]
            check(
                (
                    statistics.mean(ds),
                    statistics.median(ds),
                    sum(x > 0 for x in ds),
                    sum(x == 0 for x in ds),
                    sum(x < 0 for x in ds),
                )
                == tuple(
                    s[label][k]
                    for k in ("mean_delta", "median_delta", "increased", "equal", "decreased")
                ),
                "raw margins",
            )
            data[label + "_mean_delta"] = statistics.mean(ds)
        for route in ("inline", "workspace"):
            vals = [v[route] for _, v in items]
            first_roles = dict(Counter(r["actual_first"] for r in vals))
            check(first_roles == s[route]["actual_first_roles"], "actual first roles")
            data[route] = dict(
                first_roles=first_roles,
                first_ids=dict(Counter(str(r["first_id"]) for r in vals)),
                full_vocab_argmax_tied=sum(r["vocab_top_ties"] > 1 for r in vals),
                stops=dict(Counter(r["stop"] for r in vals)),
                whitespace_only=sum(r["exactly_newline"] for r in vals),
                distinct_texts=len({r["text"] for r in vals}),
            )
        result[name] = data
    pre = HERE / "preflight"
    for manifest, root in (("OPERATOR_SHA256SUMS", pre), ("RAW_SHA256SUMS", HERE / "furnace")):
        entries = [s.split() for s in (pre / manifest).read_text().splitlines()]
        check(len(entries) == len({n for _, n in entries}), "unique manifest")
        for h, n in entries:
            check(hashlib.sha256((root / n).read_bytes()).hexdigest() == h, "file hash")
    for name in ("CPU.log", "MAC_CPU.log"):
        check(re.match(r"63 passed in ", (pre / name).read_text().splitlines()[-1]), "63 CPU tests")
    terminal = obj(HERE / "furnace/FINISHED.json")
    win, just = obj(pre / "PHYSICAL_WINDOW.json"), obj(pre / "JUST_BEFORE.json")
    samples = win["samples"] + [just["just_before"]]
    check(win["passed"] and just["passed"] and len(samples) == 6, "window")
    check(
        samples[4]["mono"] - samples[0]["mono"] >= 60
        and 0 <= samples[5]["mono"] - samples[4]["mono"] <= 60,
        "admission time",
    )
    disk = [r["disk"] for r in samples]
    check(
        min(disk) >= 52 * 2**30
        and max(disk) - min(disk) <= 2**29
        and all(
            not r["clients"] and r["gpu_free_mib"] >= 31 * 1024 and r["host"] >= 100 * 2**30
            for r in samples
        ),
        "actual admission gates",
    )
    check(obj(pre / "RELATED_WORKERS.json") == {"other_acquisition_pids": []}, "one worker")
    check(
        terminal["completed"] == 256
        and terminal["updates"] == 0
        and len(obj(pre / "PREIMPORT.json")["source_hashes"]) == 665,
        "closed",
    )
    return dict(
        status="RAW_ROUTE_PAIRS_RECOUNTED",
        rows=256,
        primary=32,
        other=224,
        factorial_cells=16,
        sections=result,
        paired_rows_sha256=hashlib.sha256((HERE / "PAIRED_ROWS.jsonl").read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    content = (json.dumps(verify(), sort_keys=True, indent=2) + "\n").encode()
    path = HERE / "CROSSCHECK.json"
    if args.write:
        with path.open("xb") as f:
            f.write(content)
    else:
        check(path.read_bytes() == content, "cross-check changed")
    print("Raw recount: 256 pairs, 32 primary, all 16 cells and operator receipts verified")
