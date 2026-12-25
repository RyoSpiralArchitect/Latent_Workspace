"""Offline realization of the pre-existing Station-02 prefix split, with private matches."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_v27_station_prefix as protocol  # noqa: E402
import v27_station_prefix_split as design  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

panel = design.panel
st = panel.st
score = panel.score
BITS = ("00", "01", "10", "11")
HERE = protocol.PLAN.parent


def position(mask, train_first_before):
    """A 0 means first, for the original number then the target destination."""
    need(mask in BITS and type(train_first_before) is bool, "two binary positions")
    return mask if train_first_before else mask.translate(str.maketrans("01", "10"))


def squares(path):
    tok = st.tokenizer(path)
    parent = json.loads(design.PLAN.read_bytes())
    need(
        design.PLAN.read_bytes() == protocol.PLAN.read_bytes()
        and sha(design.PLAN.read_bytes()) == protocol.PLAN_SHA
        and parent["generator"] == sha(Path(design.__file__).read_bytes()),
        "historical design unchanged",
    )
    units, labels, _ = panel.load_panel(path)
    raw, _, _ = panel.orders.build(path)
    original = score.index(map(json.loads, raw.splitlines()))
    bylog = panel.prior.layouts()[0]
    matches = []
    tasks = {}
    answers = {}
    for u in units:
        if u["kind"] != "direct":
            continue
        log = bylog[u["pilot"]]
        q, target = next(
            (q, t)
            for k, j, s, q, t in st.questions(log)
            if (k, j, s) == ("direct", u["entity"], u["slot"])
        )
        for f in (0, 1):
            lines = log["record"].splitlines()
            base = "\n".join(lines[:2] + lines[2:][:: 1 - 2 * f])
            for rt in st.ROUTES:
                first = u[rt][f]
                ref = original[first]
                keys = {}
                for bit in BITS:
                    record = design.swap(base, *map(int, bit))
                    inline = rt == "inline"
                    text = st.render(
                        st.INST + "the requested word alone.", q, record if inline else None
                    )
                    query = tok.encode(text, add_special_tokens=False).ids
                    memory = (
                        []
                        if inline
                        else tok.encode("Record: " + record, add_special_tokens=False).ids
                    )
                    key = st.signature(rt, query, memory)
                    task = dict(key=key, route=rt, query_ids=query, memory_ids=memory)
                    lines = record.splitlines()
                    tr = int(position(bit, u["train_first_before"])[1])
                    row = next(
                        i
                        for i, line in enumerate(lines[2:])
                        if line.startswith("Platform " + q[-2] + ":")
                    )
                    need(
                        key not in answers
                        and lines[tr][-2] == q[-2]
                        and row == int(u["upper_before"] == bool(f))
                        and st.solve(record, q) == target
                        and sorted(query) == sorted(ref["query_ids"])
                        and sorted(memory) == sorted(ref["memory_ids"])
                        and (inline or query == ref["query_ids"]),
                        "literal target, printed order and constant token budget",
                    )
                    lab = dict(labels[first], key=key, record=st.physical(dict(record=record)))
                    if bit in ("00", "11"):
                        need(
                            key == u[rt][f + 2 * int(bit[0])]
                            and original[key] == task
                            and labels[key] == lab,
                            "old diagonal identity",
                        )
                    else:
                        need(key not in original, "never reissue a diagonal or non-direct query")
                        tasks[key] = task
                    keys[bit] = key
                    answers[key] = lab
                matches.append(
                    dict(
                        keys=keys,
                        route=rt,
                        site=str(row) + str(u["slot"]),
                        log=u["pilot"],
                        entity=u["entity"],
                        slot=u["slot"],
                        fact_flip=f,
                        train_first_before=u["train_first_before"],
                        target=target,
                    )
                )
    need(
        len(matches) == 512
        and len(tasks) == 1024
        and len(answers) == 2048
        and sha(st.pack(tasks)) == parent["new_prompts"] == protocol.PROMPTS
        and sha(b"".join(map(encoded, matches))) == parent["paired_indices"],
        "both counters and both frozen digests",
    )
    return matches, answers, tasks


def prepare(path):
    matches, labels, tasks = squares(path)
    return {
        "prompts/rows.jsonl": st.pack(tasks),
        "offline_only/matches.jsonl": b"".join(map(encoded, matches)),
        "offline_only/answers.jsonl": st.pack(labels),
        "PREFIX_SPLIT.json": design.PLAN.read_bytes(),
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
    print(data["PREFIX_SPLIT.json"].decode().strip())
