"""Show literal matched replies on the old examples or a specified case; no inference."""

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "scripts"))
import analyze_v27_booth_pair as view  # noqa: E402
from run_v27_binding_calibration import need, sha  # noqa: E402

ANCHORS = (
    ("010000010", "Alice", 2),
    ("011111110", "Alice", 1),
    ("110100000", "Henry", 1),
    ("100101001", "Lucy", 1),
    ("011011100", "David", 1),
    ("000010100", "Alice", 2),
)


def query(code, visitor, ordinal):
    need(len(code) == 9 and set(code) <= set("01"), "nine binary display factors")
    k = tuple(map(int, code))
    people = view.panel.GROUPS[k[0]][0]
    need(visitor in people and ordinal in (1, 2), "person and ordinal consistent with display")
    return k, ("composed", people.index(visitor), ordinal - 1)


def quoted(s):
    # JSON strings keep empty output, newlines and leading/trailing spaces visible.
    return (
        "`"
        + json.dumps(s, ensure_ascii=False).replace("`", "\\u0060").replace("|", "\\u007c")
        + "`"
    )


def cell(x, tok):
    first = tok.decode(x["token_ids"][:1], skip_special_tokens=False)
    label = quoted(x["text"])
    if x["stop"] == "cap":
        label += " [cap]"
    if x["ties"] > 1:
        label += f" [tie ×{x['ties']}]"
    if first != x["text"]:
        label += " (first " + quoted(first) + ")"
    return label


def render(k, q, data, labels, tok, records, winners):
    qs = [labels[k, q, t] for t in view.ROUTES]
    keys = [x["key"] for x in qs]
    need(all(x["answer"] == qs[0]["answer"] for x in qs), "shared answer")
    question = qs[0]["question"]
    lines = [
        f"### {view.tokens(k)} · {question}",
        "",
        "```text",
        records[k],
        "```",
        "",
        f"Requested: {quoted(qs[0]['answer'])}. Keys `{keys[0][:12]}` / `{keys[1][:12]}`.",
        "",
        "| Body | Inline reply | Workspace reply | Required vs sibling, I / W | Mean ID only |",
        "|---|---|---|---:|---|",
    ]
    for m in view.BODIES:
        x, y = (data[m][k, q, r] for r in view.ROUTES)
        need([x["key"], y["key"]] == keys, "same query, both routes")
        top = winners[m][tuple(keys)]
        mean = quoted(tok.decode([top[0]], skip_special_tokens=False))
        if len(top) > 1:
            mean += f" [tie ×{len(top)}]"
        lines.append(
            f"| {m} | {cell(x, tok)} | {cell(y, tok)} | "
            f"{x['margin']:+.3f} / {y['margin']:+.3f} | {mean} |"
        )
    return lines + [""]


def matching(data, labels, tok, winners, anchors):
    records = {k: s for k, s, _ in view.panel.displays()}
    lines = [
        "# Same question, both assignment directions",
        "",
        "Original O, X2-inline-trained I, X2-Workspace-trained W. Path names are columns, "
        "not the teaching treatments. Each example is followed by the same question with "
        "only the two booth assignments exchanged. The originals were exposed before this run.",
        "",
        "Replies are JSON strings without the terminal EOS. Every unmarked reply ended; "
        "[cap] stops at 24 IDs. First tokens are shown separately when different. Ties are "
        "first-step ties, broken by lowest ID. Signed margins compare the two spellings "
        "of the requested word jointly against its sibling, not against the entire vocabulary. "
        "The last column comes from the fixed mean of the full first vectors and **has no "
        "observed continuation**.",
        "",
    ]
    for j, (code, person, ordinal) in enumerate(anchors, 1):
        k, q = query(code, person, ordinal)
        lines.extend([f"## {j}. {person} · {view.panel.ORD[ordinal - 1]} word", ""])
        for key in (k, view.swap(k)):
            lines.extend(render(key, q, data, labels, tok, records, winners))
    return "\n".join(lines).encode()


def winner_sets(folder):
    prior = HERE.parent / "v28_booth_route_bounds01_20261226"
    entry = view.reader.run.read(prior / "MEAN.json")
    limits = view.reader.run.read(folder / "ROUTE_LIMITS.json")
    need(
        view.reader.run.digest(prior / "MEAN.json") == limits["prior_mean"]
        and view.reader.run.digest(HERE / "compact/READBACK.json") == limits["readback"],
        "arithmetic lineage",
    )
    result = {}
    for m in view.BODIES:
        name = "MEAN_WITNESSES.jsonl"
        path = prior / name if m == "O" else folder / (m + "_" + name)
        pin = entry["table_sha256"] if m == "O" else limits["witnesses"][path.name]
        need(sha(path.read_bytes()) == pin, "witness integrity")
        result[m] = {tuple(x["keys"]): x["winners"] for x in view.reader.lines(path)}
        need(len(result[m]) == 5120, "one witness per question")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--tokenizer", type=Path, required=True)
    ap.add_argument("--readback-sha256", required=True)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--case", nargs=3, metavar=("BITS", "VISITOR", "ORDINAL"))
    mode.add_argument("--write", action="store_true")
    args = ap.parse_args()
    _, labels, data, tok = view.validate_compact(
        HERE / "compact", args.tokenizer, args.readback_sha256
    )
    selection = [(*args.case[:2], int(args.case[2]))] if args.case else ANCHORS
    result = matching(data, labels, tok, winner_sets(HERE / "bounds"), selection)
    if args.case:
        print(result.decode())
    else:
        view.reader.write_or_compare({"EXAMPLES.md": result}, HERE / "examples", args.write)
        print(sha(result))
