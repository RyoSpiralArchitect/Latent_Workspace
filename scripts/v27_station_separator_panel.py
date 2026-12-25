"""Join exact prior suffix controls to the assigned boundary square, offline only."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_v27_station_separator as run  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

ROOT = run.PLAN.parent
PRIOR = ROOT.parent / "v27_station02_tail01_20261221"
SOURCE = "06c07a5a7a8da97811aff05c430e7e4d52595e08"
HISTORY = {
    "FINISHED.json": run.TERMINAL,
    "SUPPORT.jsonl": "342342d79ae219ec7dff3abff47611772a44e7b80eeead9d1b261af02cdc81a5",
    "RESPONSES.jsonl": "3f649335a9c4da2ccfc77fc4c7940b472c9b69ba48bea80b2994219320a00052",
    "SWAP_KEYS.jsonl": "60e1e2718e5c62f3445f167090b01cdd803d5e11db60ca3c9694e79c4c01a92b",
}
LABELS = {29493: "comma", 1093: "paren", 781: "newline", 2: "eos"}


def compact():
    prior = {}
    for name, digest in HISTORY.items():
        raw = (PRIOR / name).read_bytes()
        need(sha(raw) == digest, "wrong TAIL01 " + name)
        prior[name] = list(map(json.loads, raw.splitlines()))
    return prior["SUPPORT.jsonl"], prior["RESPONSES.jsonl"], prior["SWAP_KEYS.jsonl"]


def manifest():
    layouts, previous, masks = compact()
    need([r["layout"] for r in masks] == list(run.LAYOUTS), "selection order")
    out = []
    grid = defaultdict(set)
    for m in masks:
        i = m["layout"]
        h = layouts[i]
        need(
            h["layout"] == i and h["words"][0] == "moon" and h["words"][1] in ("stone", "fish"),
            "selected facts",
        )
        for c, word in enumerate(run.FIRST):
            for sep in run.SEPS:
                for j in range(2):
                    old = previous[8 * i + 2 * c + j]
                    stop = old["token_ids"][1]
                    need(
                        old["index"] == 8 * i + 2 * c + j
                        and h["keys"][j] == old["key"]
                        and old["forced"] == word
                        and stop in LABELS,
                        "prior support",
                    )
                    grid[m["block"]].add((h["platform"], h["words"][1], j, word, sep))
                    out.append(
                        dict(
                            index=len(out),
                            layout=i,
                            background=m["block"],
                            memory=m["mem"],
                            questions=m["questions"],
                            gap=h["gap"],
                            row=h["row"],
                            nd=h["nd"],
                            log=h["log"],
                            platform=h["platform"],
                            second=h["words"][1],
                            key=old["key"],
                            ask=j + 1,
                            word=word,
                            separator=sep,
                            control=old["index"],
                            chosen=stop,
                            replay=sep == stop,
                        )
                    )
    need(
        len(out) == 768
        and len(grid) == 16
        and all(len(s) == 48 for s in grid.values())
        and len(set((x["key"], x["word"], x["separator"]) for x in out)) == 768,
        "unique test grid",
    )
    return out, previous


def verify(parent, tok):
    raw = run.parent(parent, tok)
    selected, old = manifest()
    x = [(d, k) for _, p in run.groups(raw) for d, k in run.cells(p)]
    count = Counter()
    steps = 0
    for (a, ids), r in zip(x, selected, strict=True):
        m = a["memory_ids"]
        masked = m.copy()
        masked[31] = masked[39] = None
        i = r["layout"] * 2
        choices = [z["query_ids"] for z in raw[i : i + 2]]
        need(
            ids == (r["word"], r["separator"])
            and a["key"] == r["key"]
            and sha(encoded(m)) == r["memory"]
            and sha(encoded(masked)) == r["background"]
            and sha(encoded(choices)) == r["questions"]
            and tok.decode([a["query_ids"][26]]) == r["platform"]
            and tok.decode([run.tail.prefix_ids(raw[i : i + 2])[2]]) == r["second"],
            "prompt-panel mapping",
        )
        if r["replay"]:
            count[r["separator"]] += 1
            steps += len(old[r["control"]]["tail"]) - 1
    need(count == {29493: 10, 1093: 86, 781: 8} and steps == 1513, "prior controls")
    return b"".join(map(encoded, selected))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--parent", type=Path, required=True)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    joined = verify(a.parent, run.pilot.form.tokenizer(a.tokenizer))
    file = ROOT / "CELLS.jsonl"
    if not a.verify_only:
        with file.open("xb") as f:
            f.write(joined)
    need(file.read_bytes() == joined, "frozen grid")
    print(json.dumps(dict(sha256=sha(joined), cases=768, matching=104, steps=1513)))
