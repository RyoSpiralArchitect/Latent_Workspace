"""Offline replay of trained cut-4/cut-8 replication endpoints; no G0 or gains."""

import argparse
import gzip
import json
import math
import sys
from pathlib import Path
from statistics import fmean

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]
import assemble_v26_readout as a  # noqa: E402

from latent_workspace import depth_decision as dd  # noqa: E402
from latent_workspace import natural_memory as nm  # noqa: E402

PRIMARY = "fe77c98d4e62044a3daffbc7393208fcf3b7435b4db864cf0b6b4cf702015218"
PANEL = "1994a4dacad6b22cc702c6be87f02a279b2dd4bedff6f2d0a98947af2a1cdbbe"
MANIFEST = ROOT / "configs/v26/phase_b_rows_20261202/MANIFEST.json"
OUTPUT = HERE / "REPLICATION_ENDPOINTS.json"
need = a.rd.require


def check_scores(task, c, item):
    if task == "boolq":
        need(c["label"] == item["label"], "Pinned BoolQ gold")
        need(all(math.isfinite(c[k]) for k in ("logit_yes", "logit_no")), "Nonfinite logit")
        need(c["predicted"] == int(c["logit_yes"] > c["logit_no"]), "BoolQ prediction")
        need(c["correct"] is (c["predicted"] == item["label"]), "BoolQ scoring")
        return
    need(
        (c["seed"], c["max_new_tokens"], c["temperature"], c["top_p"]) == (20261201, 32, 0, 1),
        "Frozen greedy settings",
    )
    answer = nm.answer_text(c["text"])
    need(answer == c["answer"] and len(answer.split()) == c["answer_words"], "Answer extraction")
    for metric, fn in (
        ("exact", nm.squad_exact),
        ("contains", nm.squad_contains),
        ("f1", nm.squad_f1),
    ):
        need(fn(answer, item["golds"]) == c[metric], f"SQuAD {metric}")
    tok, stop = c["token_ids"], c["stop_reason"]
    need(
        0 < len(tok) == c["generated_tokens"] <= 32
        and stop in ("eos", "length")
        and ((tok[-1] == 2) == (stop == "eos"))
        and 2 not in tok[:-1]
        and (stop == "eos" or len(tok) == 32),
        "EOS, cap and token count",
    )


def load_arm(raw, terminal, task, arm, items, ids):
    cut, role = a.rd.CUT[arm], f"arm_{arm}"
    end = json.loads(a.bound(raw, terminal, f"{role}/FINISHED.json"))
    summary = json.loads(a.bound(raw, terminal, f"{role}/PASSAGE.json"))
    need(end["role"] == role and end["status"] == f"V26_PASSAGE_{role.upper()}_COMPLETE", role)
    need(
        end["files"]["PASSAGE.json"] == terminal["files"][f"{role}/PASSAGE.json"]
        and summary["status"] == "PASSAGE_CELLS_COMPLETE_NOT_G0_OR_QUALITY"
        and summary["arm"] == arm
        and summary["own_cut"] == cut,
        "Nested role and cut",
    )
    key = f"replication_{task}"
    filename = f"{key}.jsonl"
    path = f"{role}/{filename}"
    meta, inner = terminal["files"][path], summary["files"][key]
    need(
        end["files"][filename] == meta and all(inner[k] == v for k, v in meta.items()),
        "Nested stream identity",
    )
    records = a.rows(a.bound(raw, terminal, path))
    cells = a.rd.check_matrix(records, ids, task, cut, panel=True)
    need(len(records) == inner["cells"] == 2 * len(ids), "Full two-route census")
    for item in items:
        partner = items[item["wrong"]]
        need(partner["group"] != item["group"], "Wrong passage crosses components")
        for route, source in (("right", item), ("wrong", partner)):
            cell = cells[item["id"], route, cut]
            need(
                cell["query_tokens"] == len(item["prompts"]["latent"])
                and cell["memory_tokens"] == len(source["memory_ids"])
                and cell["own_memory_tokens"] == len(item["memory_ids"]),
                "Pinned input lengths",
            )
            check_scores(task, cell, item)
    metrics = {
        m: {r: [a.rd.score(cells[i, r, cut], m) for i in ids] for r in ("right", "wrong")}
        for m in a.rd.METRICS[task]
    }
    return metrics, {"path": path, **meta, "rows": len(records)}


def replay(raw, panel_path):
    terminal = json.loads(a.checked_file(raw / "FINISHED.json", PRIMARY))
    need(
        terminal["status"] == "V26_PASSAGE_READOUT_COMPLETE_NOT_VERDICT"
        and terminal["completed_roles"] == ["base_sentinel", "arm_A", "arm_B"],
        "Original completed primary",
    )
    meta = json.loads(MANIFEST.read_bytes())["files"]["INPUTS.json.gz"]
    need(meta == {"bytes": 2598022, "sha256": PANEL}, "Frozen panel manifest")
    packed = a.checked_file(panel_path, PANEL)
    need(len(packed) == meta["bytes"], "Frozen panel size")
    panel = json.loads(gzip.decompress(packed))["panel"]
    boot = json.loads(a.checked_file(a.rd.CRITERION, a.rd.CRITERION_SHA))["bootstrap"]
    need((boot["seed"], boot["resamples"], boot["alpha"]) == (20261202, 10000, 0.05), "Bootstrap")
    result = {
        "schema": "v26-replication-endpoints-1",
        "scope": "Trained arms only; no original-host panel, gain estimate, G0 or verdict.",
        "arms": {"A": {"cut": 4}, "B": {"cut": 8}},
        "contrasts": {
            "endpoint": "B_right - A_right",
            "content": "(B_right - B_wrong) - (A_right - A_wrong)",
        },
        "units": "Unscaled scores on [0,1]; differences are absolute, not relative.",
        "source_sha256": {
            "primary_terminal": PRIMARY,
            "phase_b_inputs_gz": PANEL,
            "criterion": a.rd.CRITERION_SHA,
        },
        "bootstrap": {
            "resamples": boot["resamples"],
            "alpha": boot["alpha"],
            "base_seed": boot["seed"],
            "cluster": "Train-panel partition component; paired item-weighted resampled means.",
        },
        "tasks": {},
    }
    for k, task in enumerate(dd.TASKS):
        items = panel[task]
        ids = [i["id"] for i in items]
        clusters = a.rd.pe.clusters(items)
        expected = (742, 667) if task == "boolq" else (1000, 37)
        need(
            len(set(ids)) == len(ids) and (len(ids), len(set(clusters))) == expected, "Panel census"
        )
        need(all(i.startswith(f"{task}-train:") for i in ids), "Train-split IDs only")
        if task == "boolq":
            need(sum(i["label"] for i in items) == 478, "BoolQ panel gold census")
        seed = [boot["seed"], 2 + k]  # Same per-task streams as depth_decision.replication.
        scores, sources, metrics = {}, {}, {}
        for arm in dd.ARMS:
            scores[arm], sources[arm] = load_arm(raw, terminal, task, arm, items, ids)
        for m in a.rd.METRICS[task]:
            ar, aw, br, bw = (scores[x][m][r] for x in dd.ARMS for r in ("right", "wrong"))
            series = {
                "endpoint": [b - a_ for b, a_ in zip(br, ar, strict=True)],
                "content": [(b - w) - (a_ - v) for b, w, a_, v in zip(br, bw, ar, aw, strict=True)],
            }
            intervals = dd.cluster_bootstrap(
                series, clusters, resamples=boot["resamples"], seed=seed, alpha=boot["alpha"]
            )
            metrics[m] = {
                "route_means": {x: {r: fmean(v) for r, v in scores[x][m].items()} for x in dd.ARMS},
                "route_score_sums": {
                    x: {r: sum(v) for r, v in scores[x][m].items()} for x in dd.ARMS
                },
                "paired_B_minus_A": intervals,
            }
        result["tasks"][task] = {
            "items": len(ids),
            "components": len(set(clusters)),
            "bootstrap_seed": seed,
            "streams": sources,
            "metrics": metrics,
        }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primary-raw", type=Path, default=HERE / "primary-raw")
    parser.add_argument(
        "--panel",
        type=Path,
        default=HERE / "INPUTS.json.gz",
        help="Frozen Phase B INPUTS.json.gz; specify its path if held elsewhere.",
    )
    parser.add_argument("--record", action="store_true", help="Exclusively create the receipt.")
    args = parser.parse_args()
    payload = (
        json.dumps(replay(args.primary_raw, args.panel), indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    ).encode()
    if args.record:
        with OUTPUT.open("xb") as fp:
            fp.write(payload)
    else:
        need(OUTPUT.read_bytes() == payload, "Receipt differs from replay")
    print(f"{OUTPUT.name}: {a.rd.sha(payload)}")
