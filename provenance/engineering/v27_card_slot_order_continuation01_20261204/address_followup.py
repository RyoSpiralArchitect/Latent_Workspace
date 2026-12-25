"""Post-acquisition descriptive checks; only reads closed evidence, cannot generate model tokens."""

import argparse
import importlib.util
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import read_v27_card_slot_continuation as read  # noqa: E402

SRC = "89d9b30ba8242296fb0bf3766f9e1ec6c2925e1d"
END = "dd5d38148d0799a683cedd6c28afbfad23471cae2200e98c5938497bea4c883f"


def compute(tok):
    pre, raw = HERE / "preflight", HERE / "furnace"
    rep, rows, obs = read.audit(tok, SRC, END, raw, pre)
    read.need(json.loads((HERE / "COMBINED.json").read_bytes()) == rep, "combined report")
    idx, by = ({r["id"]: r for r in records} for records in (rows, obs))
    view = {r["id"]: r for r in rep["endpoints"]}
    pairs = []
    for e in read.panel.parent.make_edges(rows):
        if e["axis"] != "line_swap":
            continue
        a, b = e["a"], e["b"]
        if idx[a]["card_line"] != "first":
            a, b = b, a
        read.need(
            idx[a]["card_line"] == "first"
            and idx[b]["card_line"] == "second"
            and idx[a]["question"] == idx[b]["question"]
            and idx[a]["gold"] == idx[b]["gold"]
            and idx[a]["record"].splitlines()[::-1] == idx[b]["record"].splitlines(),
            "not an isolated line reversal",
        )
        pairs.append(
            dict(
                first=a,
                later=b,
                gold=idx[a]["gold"],
                card=idx[a]["card"],
                position=idx[a]["position"],
                question=idx[a]["question"],
                receipts=[rep["endpoint_origin"][i] for i in (a, b)],
                actual=[by[i]["text"] if i in by else None for i in (a, b)],
                labels=[view[i]["label"] for i in (a, b)],
                strict=[view[i]["strict"] for i in (a, b)],
            )
        )
    neighbors = [x for x in pairs if x["labels"][0] == "neighbor"]
    address = {}
    for card in read.panel.parent.CARDS:
        address[card] = {}
        for k, subset in (("original", rows[:42]), ("continuation", rows[43:]), ("combined", rows)):
            subset = [
                r
                for r in subset
                if (r["card"], r["card_line"], r["position"]) == (card, "first", "second")
            ]
            address[card][k] = dict(
                n=len(subset), labels=dict(Counter(view[r["id"]]["label"] for r in subset))
            )
    prose = []
    for r in rows:
        i = r["id"]
        if view[i]["strict"] == "other_eos":
            text = by[i]["text"]
            mentions = re.findall(r"\b(?:red|blue|green|black)\b", text.lower())
            prose.append(
                dict(
                    id=i,
                    gold=r["gold"],
                    neighbor=r["neighbor"],
                    text=text,
                    palette_mentions=mentions,
                )
            )
    spec = importlib.util.spec_from_file_location("window_guard", HERE / "window.py")
    window = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(window)
    ws = json.loads((pre / "PHYSICAL_WINDOW.json").read_bytes())
    last = json.loads((pre / "JUST_BEFORE.json").read_bytes())
    start = json.loads((raw / "STARTED.json").read_bytes())
    adm = json.loads((raw / "ADMISSION.json").read_bytes())["resources"]
    read.need(
        ws["passed"]
        and last["passed"]
        and window.passing(ws["samples"] + [last["just_before"]])
        and 0 <= last["just_before"]["mono"] - ws["samples"][-1]["mono"] <= 60
        and adm["uuid"] == last["just_before"]["gpu_uuid"]
        and not adm["clients"]
        and json.loads((pre / "RELATED_WORKERS.json").read_bytes())
        == {"other_acquisition_pids": []},
        "operational guard",
    )
    rr = read.read.core.lines(raw / "RESOURCES.jsonl")
    read.need(all(set(x["clients"]) <= {start["pid"]} for x in rr), "another model client")
    return dict(
        kind="descriptive_post_acquisition_not_a_new_score",
        all_line_pairs=pairs,
        neighbor_on_first_then_strict_target_count=sum(
            x["strict"][1] == "exact" for x in neighbors
        ),
        neighbor_on_first_count=len(neighbors),
        neighbor_when_target_card_printed_later=sum(x["labels"][1] == "neighbor" for x in pairs),
        second_on_first_printed_by_card=address,
        other_eos_literals=prose,
        physical=dict(
            resource_samples=len(rr),
            token_guards=rep["continuation"]["saved_tokens"],
            min_disk_bytes=min(x["disk"] for x in [adm, *rr]),
            min_gpu_free_bytes=min(x["free"] for x in [adm, *rr]),
            min_host_available_bytes=min(x["available"] for x in [adm, *rr]),
            last_guard_elapsed_seconds=rr[-1]["elapsed"],
        ),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--write", action="store_true")
    a = p.parse_args()
    data = compute(read.panel.form.tokenizer(a.tokenizer))
    path = HERE / "ADDRESS_WITNESSES.json"
    s = json.dumps(data, sort_keys=True, indent=2) + "\n"
    if a.write:
        with path.open("x") as f:
            f.write(s)
    else:
        read.need(path.read_bytes() == s.encode(), "address witness output differs")
    print(
        json.dumps(
            {k: v for k, v in data.items() if k not in ("all_line_pairs", "other_eos_literals")}
        )
    )
