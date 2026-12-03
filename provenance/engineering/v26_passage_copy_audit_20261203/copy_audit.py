"""Post-hoc exact token overlap: a surface trace, not factual correctness or causality."""

import argparse
import gzip
import hashlib
import json
import os.path
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "v26_generation_delta_20261203"
sys.path.insert(0, str(DATA))
import replay as original  # noqa: E402


def need(value, msg):
    if not value:
        raise ValueError(msg)


def grams(tokens, k):
    return [tuple(tokens[i : i + k]) for i in range(len(tokens) - k + 1)]


def indicators(a, b, allowed, k, cap=None):
    """Compare each output's hit with the same dictionary; cap is a shared token opportunity."""
    return tuple(any(g in allowed for g in grams(x[:cap], k)) for x in (a, b))


def pair_counts(rows):
    c = Counter(rows)
    return dict(
        base=c[1, 0] + c[1, 1],
        trained=c[0, 1] + c[1, 1],
        gained=c[0, 1],
        lost=c[1, 0],
        both=c[1, 1],
        neither=c[0, 0],
        n=c.total(),
    )


def cells(raw, cut):
    result = {}
    for line in raw.splitlines():
        r = json.loads(line)
        if r["cut"] not in (None, cut) or r["route"] not in ("right", "wrong", "latent_empty"):
            continue
        k = (r["id"], r["route"])
        need(k not in result, "duplicate cell")
        result[k] = r
    return result


def body(row, eos):
    tokens = row["token_ids"]
    if row["stop_reason"] == "eos":
        need(tokens[-1] == eos and eos not in tokens[:-1], "EOS suffix")
        return tokens[:-1]
    need(row["stop_reason"] == "length" and eos not in tokens, "cap")
    return tokens


def panels(arm):
    reference = json.loads((DATA / f"RESULT_{arm}.json").read_bytes())
    need(reference == original.analyze(arm), "replay official complete main generations first")
    ds = json.loads(gzip.decompress((DATA / "PHASE_A_MAIN_INPUTS.json.gz").read_bytes()))
    eos = ds["tokenizer"]["eos"]
    items = ds["squad"]
    prefix = os.path.commonprefix([r["memory_ids"] for r in items])
    need(len(prefix) > 0, "shared passage-render prefix")
    raw = original.ROOT / "provenance/pilots/v26_depth_sweep01_20261201/furnace/raw"
    cut = reference["cut"]
    a = {}
    for role in ("squad_right", "squad_wrong"):
        records = gzip.decompress((raw / role / "cells.jsonl.gz").read_bytes())
        need(hashlib.sha256(records).hexdigest() == reference["base_sha256"][role], "frozen body")
        fresh = cells(records, cut)
        need(not set(a).intersection(fresh), "overlapping frozen routes")
        a.update(fresh)
    ft = gzip.decompress((DATA / f"MAIN_{arm}.jsonl.gz").read_bytes())
    need(hashlib.sha256(ft).hexdigest() == reference["trained_uncompressed_sha256"], "trained body")
    b = cells(ft, cut)
    need(set(a) == set(b) and len(a) == 3000, "same full paired routes")
    return reference, items, prefix, eos, cut, a, b


def audit(arm):
    reference, items, prefix, eos, cut, a, b = panels(arm)
    output = {}
    # Fixed illustrative 4- and 8-token windows; neither is an acceptance criterion.
    for k in (4, 8):
        groups = {}
        for donor, route, name in (
            ("right", "right", "own_on_right"),
            ("wrong", "wrong", "partner_on_wrong"),
            ("wrong", "latent_empty", "absent_partner_on_empty"),
            ("right", "latent_empty", "absent_own_on_empty"),
        ):
            measures = {"all_tokens": [], "same_prefix_length": []}
            eligible = 0
            for i in items:
                partner = items[i["wrong"]]
                need(i["group"] != partner["group"], "wrong from different article")
                own = i["memory_ids"][len(prefix) :]
                wrong = partner["memory_ids"][len(prefix) :]
                d, other = (own, wrong) if donor == "right" else (wrong, own)
                allowed = (
                    set(grams(d, k)) - set(grams(other, k)) - set(grams(i["prompts"]["latent"], k))
                )
                aa, bb = (body(mat[(i["id"], route)], eos) for mat in (a, b))
                width = min(len(aa), len(bb))
                eligible += width >= k
                measures["all_tokens"].append(indicators(aa, bb, allowed, k))
                measures["same_prefix_length"].append(indicators(aa, bb, allowed, k, width))
            groups[name] = {
                "counts": {m: pair_counts(v) for m, v in measures.items()},
                "eligible_both_lengths": eligible,
            }
        output[str(k)] = groups
    return {
        "scope": "POST_HOC_LITERAL_TOKEN_OVERLAP_NOT_ATTRIBUTION",
        "arm": arm,
        "cut": cut,
        "n": len(items),
        "articles": len({i["group"] for i in items}),
        "aligned_prefix_token_ids_dropped": prefix,
        "base_sha256": reference["base_sha256"],
        "trained_sha256": reference["trained_uncompressed_sha256"],
        "results": output,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("arm", choices=("A", "B"))
    cli.add_argument("--record", action="store_true")
    op = cli.parse_args()
    out = (json.dumps(audit(op.arm), sort_keys=True, indent=2) + "\n").encode()
    path = HERE / f"COPY_{op.arm}.json"
    if op.record:
        original.keep(path, out)
    need(path.read_bytes() == out, "mismatched saved audit")
    print(path.name, hashlib.sha256(out).hexdigest())
