"""Offline descriptive accounting on the registered 32 paired updates; no model loading."""

import argparse
import gzip
import hashlib
import json
import math
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CAPTURE = HERE.parent / "v26_phase_b_training_terminal_20261203/TERMINAL_RECEIPTS.json.gz"
TRAINING = "169ac2ea8680fbcca1ba74de3cfdfd28d2fe9a1433c84e70c1e83da2f6574949"
sys.path.insert(0, str(ROOT / "scripts"))
from run_v26_phase_b import gradient_role, gradient_shares  # noqa: E402


def require(flag, reason):
    if not flag:
        raise ValueError(reason)


def ds(windows):
    return gradient_shares([r for w in windows for r in w])


def result():
    archive = CAPTURE.read_bytes()
    items = json.loads(gzip.decompress(archive))
    term = items["training/FINISHED.json"].encode()
    require(hashlib.sha256(term).hexdigest() == TRAINING, "training terminal")
    t = json.loads(term)
    rows, updates = {}, {}
    for a in "AB":
        rows[a], updates[a] = [], []
        for i in range(1, 33):
            name = f"step{i}.json"
            data = items[f"raw/arm_{a}/{name}"].encode()
            meta = t["role_manifests"][f"arm_{a}"][name]
            require(
                len(data) == meta["bytes"] and hashlib.sha256(data).hexdigest() == meta["sha256"],
                name,
            )
            s = json.loads(data)
            require(s["update"]["completed_steps"] == i, "update cursor")
            rows[a].append(s["rows"])
            updates[a].append(
                {k: s["update"][k] for k in ("preclip_native_l2", "clip_coefficient")}
            )

    def exposure(arm):
        return [[(r["key"], r["tokens"], gradient_role(r)) for r in w] for w in rows[arm]]

    require(exposure("A") == exposure("B"), "paired row order, roles and tokens")
    full = {a: ds(rows[a]) for a in "AB"}
    require(full == t["summary"]["gradient_shares"], "sealed aggregates")
    bins = []
    for i in range(0, 32, 8):
        bins.append(
            dict(
                first_update=i + 1,
                last_update=i + 8,
                arms={a: ds(rows[a][i : i + 8]) for a in "AB"},
            )
        )
    coordinates = [(s, i) for s, ww in enumerate(rows["A"]) for i in range(len(ww))]
    # Same selection in both arms: where either had the largest row norm.
    largest = {
        a: max(coordinates, key=lambda si: rows[a][si[0]][si[1]]["native_grad_l2"]) for a in "AB"
    }

    def without(s, i):
        shares = {}
        for a in "AB":
            r = rows[a][s][i]
            sums = full[a]["squared_norm_sums"]
            world = sums["world"]
            q = r["native_grad_l2"] ** 2
            if gradient_role(r) == "world":
                world -= q
            shares[a] = world / (math.fsum(sums.values()) - q)
        return shares, shares["B"] / shares["A"]

    def ratio(si):
        return without(*si)[1]

    all_ratios = [ratio(si) for si in coordinates]
    extremes = []
    for s, i in sorted(set(largest.values())):
        share, r = without(s, i)
        extremes.append(
            dict(
                update=s + 1,
                row_index_zero_based=i,
                key=rows["A"][s][i]["key"],
                role=gradient_role(rows["A"][s][i]),
                largest_in=[a for a in "AB" if largest[a] == (s, i)],
                per_arm={
                    a: dict(
                        row_native_grad_l2=rows[a][s][i]["native_grad_l2"],
                        row_fraction_of_all_squared_row_norms=rows[a][s][i]["native_grad_l2"] ** 2
                        / math.fsum(full[a]["squared_norm_sums"].values()),
                        scaled_ce=rows[a][s][i]["scaled_ce"],
                        scaled_kl=rows[a][s][i]["scaled_kl"],
                        window=updates[a][s],
                    )
                    for a in "AB"
                },
                descriptive_world_share_omitting_this_pair=share,
                B_over_A_if_omitted=r,
            )
        )
    return dict(
        status="OFFLINE_DIAGNOSTIC_NOT_A_TRAINING_OR_QUALITY_RESULT",
        source_commit="c433f287ce56dc54243acf484ecb4788d26a5da0",
        capture_sha256=hashlib.sha256(archive).hexdigest(),
        training_terminal_sha256=TRAINING,
        matched_updates=32,
        matched_rows=len(coordinates),
        full=full,
        full_B_over_A=full["B"]["world_gradient_share"] / full["A"]["world_gradient_share"],
        eight_update_bins=bins,
        paired_row_extremes=extremes,
        leave_each_aligned_pair_out=dict(
            n=len(all_ratios),
            minimum=min(all_ratios),
            median=statistics.median(all_ratios),
            maximum=max(all_ratios),
            ratios_above_frozen_world_dominance_threshold=sum(x > 2 for x in all_ratios),
        ),
        no_updates_omitted_in_actual_training=True,
        no_readout_winner=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", action="store_true")
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    r = result()
    path = HERE / "RESULT.json"
    if a.verify:
        require(r == json.loads(path.read_bytes()), "stored result")
        print("64 step receipts verified; paired gradient accounting reproduced")
    elif a.write:
        with path.open("x") as f:
            json.dump(r, f, indent=2, sort_keys=True, allow_nan=False)
            f.write("\n")
    else:
        print(json.dumps(r, indent=2, sort_keys=True, allow_nan=False))
