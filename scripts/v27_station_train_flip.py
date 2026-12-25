"""Reconstruct the train-order complement and all four opaque keys per route offline."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import analyze_v27_station_fact as prior  # noqa: E402
import v27_station_orders as orders  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

st = prior.st
score = prior.score
HERE = st.ROOT / "provenance/engineering/v27_station02_fact01_20261220"
NEW = st.ROOT / "provenance/engineering/v27_station02_train01_20261221"
FACT_END = "fa63a0a416434e09cbbe3021ba495668a98e1dbc63f02c2367063ca6326b17fe"
FACT_ANSWERS = "1923ed8811246ba58148094b07ac6a5dd9f46846e89a46684b872c51faea9800"


def load_panel(tokenizer):
    """Per question: pilot, fact reversed, train reversed, both reversed."""
    raw, solutions, meta = orders.build(tokenizer)
    need(meta == json.loads(orders.MANIFEST.read_bytes()), "four-order generator or input drift")
    prompts = score.index(map(json.loads, raw.splitlines()))
    labels = score.index(map(json.loads, solutions.splitlines()))
    units, old_labels, _ = prior.flip.load_panel(tokenizer)
    need(all(labels[k] == v for k, v in old_labels.items()), "old cohort label identity")
    logs = prior.layouts()[0]
    by_text = {
        r["record"]: st.physical(r) for block in orders.layouts().values() for r in block.values()
    }
    need(len(by_text) == 128, "four records per original")
    lookup = {(x["route"], *score.at(x)): k for k, x in labels.items()}
    matched = []
    seen = set()
    for u in units:
        r = logs[u["pilot"]]
        kind, j, s = u["kind"], u["entity"], u["slot"]
        who = j ^ r["links"] if kind == "direct" else j
        train, row, _, _, _ = prior.pilot.printed_order(r, who)
        q, g = next((q, a) for k, x, y, q, a in st.questions(r) if (k, x, y) == (kind, j, s))
        lines = r["record"].splitlines()
        item = dict(u, train_first_before=train == 0, upper_before=row == 0)
        for rt in prior.ROUTES:
            keys = []
            for t, f in ((0, 0), (0, 1), (1, 0), (1, 1)):
                text = "\n".join(lines[:2][:: 1 - 2 * t] + lines[2:][:: 1 - 2 * f])
                key = lookup[rt, by_text[text], kind, j, s]
                need(
                    key not in seen and labels[key]["answer"] == st.solve(text, q) == g,
                    "one unchanged literal target per route/order",
                )
                seen.add(key)
                keys.append(key)
            need(keys[:2] == u[rt], "first two keys must be the observed sessions")
            item[rt] = keys
        matched.append(item)
    fresh = {k: v for k, v in prompts.items() if k not in old_labels}
    need(
        seen == labels.keys() == prompts.keys()
        and len(matched) == 320
        and len(fresh) == 1280
        and {u[rt][i] for u in matched for rt in prior.ROUTES for i in (2, 3)} == fresh.keys(),
        "exact train-only complement",
    )
    return matched, labels, fresh


def prepare(tokenizer):
    matches, labels, fresh = load_panel(tokenizer)
    old = []
    for idx, (parent, terminal, reply) in enumerate(
        ((prior.PRIOR, prior.pilot.TERMINAL, prior.flip.PIN), (HERE, FACT_END, FACT_ANSWERS))
    ):
        data = (parent / "REPLIES.jsonl").read_bytes()
        need(
            sha((parent / "FINISHED.json").read_bytes()) == terminal and sha(data) == reply,
            "frozen prior run",
        )
        keys = {u[rt][idx] for u in matches for rt in prior.ROUTES}
        need(score.index(map(json.loads, data.splitlines())).keys() == keys, "prior keys")
        old.append(data)
    prompts = st.pack(fresh)
    pairs = b"".join(map(encoded, matches))
    planned = {}
    for rt in prior.ROUTES:
        planned[rt] = dict(Counter(labels[k]["kind"] for k in fresh if labels[k]["route"] == rt))
        need(planned[rt] == dict(link=128, direct=256, composed=256), "within-route census")
    manifest = dict(
        status="TRAIN_ORDER_COMPLEMENT_INPUTS_ONLY",
        model_calls=0,
        updates=0,
        layout_manifest=sha(orders.MANIFEST.read_bytes()),
        pilot_terminal=prior.pilot.TERMINAL,
        fact_terminal=FACT_END,
        previous_replies=sha(b"".join(old)),
        old=1280,
        pending=1280,
        total=2560,
        planned=planned,
        prompts=sha(prompts),
        matches=sha(pairs),
    )
    return {
        "prompts/rows.jsonl": prompts,
        "offline_only/matches.jsonl": pairs,
        "TRAIN_DELTA.json": prior.pilot.pretty(manifest),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", required=True, type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--verify-only", action="store_true")
    a = p.parse_args()
    data = prepare(a.tokenizer)
    if not a.verify_only:
        a.out.mkdir(mode=0o700, exist_ok=False)
        for name, blob in data.items():
            path = a.out / name
            path.parent.mkdir(mode=0o700, exist_ok=True)
            with path.open("xb") as f:
                f.write(blob)
    need(all((a.out / k).read_bytes() == b for k, b in data.items()), "order export drift")
    print(data["TRAIN_DELTA.json"].decode().strip())
