"""Design only: move one line break at fixed token budget. No forward or export."""

import argparse
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_prefix_inputs as inp  # noqa: E402
from run_v27_binding_calibration import encoded, need, sha  # noqa: E402

st = inp.st
FILE = inp.HERE / "BOUNDARY_SPLIT.json"
GAPS = ("between_trains", "before_facts")


def add_gap(record, gap):
    lines = record.splitlines()
    need(gap in GAPS and len(lines) == 4 and all(lines), "only shift one blank line")
    lines.insert(GAPS.index(gap) + 1, "")
    return "\n".join(lines)


def line_positions(stream, inline, lf):
    indices = [i for i, x in enumerate(stream) if x == lf]
    need(len(indices) == (7 if inline else 3), "unaltered four-line record and chat frame")
    return indices[2:5] if inline else indices


def check_insert(original, changed, linebreak, lf):
    # Exactly one extra token. No change to the tokenization of either neighbor.
    k = linebreak + 1
    need(
        original[linebreak] == lf and changed == original[:k] + [lf] + original[k:],
        "single literal newline, no retokenization",
    )


def design(path):
    squares, labels, _ = inp.squares(path)
    logs = inp.panel.prior.layouts()[0]
    tok = st.tokenizer(path)
    lf = tok.token_to_id("<0x0A>")
    need(lf == 781, "pinned Mistral LF")

    def enc(t):
        return tok.encode(t, add_special_tokens=False).ids

    def render(rec, q, inline):
        inst = st.INST + "the requested word alone."
        raw = st.render(inst, q, rec if inline else None)
        return raw, enc(raw), [] if inline else enc("Record: " + rec)

    tasks = {}
    counts = Counter()
    lengths = Counter()
    distance = defaultdict(set)
    pairs = []
    for u in squares:
        rt, site = u["route"], u["site"]
        inline = rt == "inline"
        log = logs[u["log"]]
        lines = log["record"].splitlines()
        base = "\n".join(lines[:2] + lines[2:][:: 1 - 2 * u["fact_flip"]])
        q = next(
            q
            for k, j, s, q, t in st.questions(log)
            if (k, j, s, t) == ("direct", u["entity"], u["slot"], u["target"])
        )
        marker = enc(" " + q[-2])
        need(len(marker) == 1, "one letter token")
        for mask in inp.BITS:
            pos = inp.position(mask, u["train_first_before"])
            rec = inp.design.swap(base, *map(int, mask))
            _, query, memory = render(rec, q, inline)
            parent = st.signature(rt, query, memory)
            need(
                u["keys"][mask] == parent and st.solve(rec, q) == u["target"],
                "exact original match",
            )
            stream = query if inline else memory
            ends = line_positions(stream, inline, lf)
            row, service = int(site[0]), int(pos[1])
            need(
                stream[ends[service] - 2] == stream[ends[1 + row] + 2] == marker[0],
                "absolute letter addresses",
            )
            addresses = {}
            for g, gap in enumerate(GAPS):
                variant = add_gap(rec, gap)
                need(variant.replace("\n\n", "\n") == rec, "unchanged nonempty lines")
                raw, x, m = render(variant, q, inline)
                edited = x if inline else m
                check_insert(stream, edited, ends[g], lf)
                d = ends[service] - 2 + int(service == 1 and g == 0)
                p = ends[1 + row] + 3
                need(
                    edited[d] == edited[p] == marker[0]
                    and edited[ends[1] + 2 :] == stream[ends[1] + 1 :],
                    "both absolute fact rows fixed across gaps",
                )
                distance[site[0] + pos[1] + "/" + gap].add(p - d)
                key = st.signature(rt, x, m)
                need(
                    (inline or query == x)
                    and len(m) <= 128
                    and len(m) + len(x) + st.CAP <= 256
                    and all(
                        enc(raw + " " + t + "</s>") == x + enc(" " + t) + [2]
                        for t in (u["target"], u["target"].title())
                    )
                    and key not in labels
                    and key not in tasks,
                    "fresh key and fixed answer paths",
                )
                tasks[key] = dict(key=key, route=rt, query_ids=x, memory_ids=m)
                counts["/".join((rt, site, pos, gap))] += 1
                lengths[f"{rt}/q{len(x)}/m{len(m)}"] += 1
                addresses[gap] = key
            pairs.append(dict(parent=parent, nd=pos, site=site, route=rt, keys=addresses))
    need(
        len(tasks) == 4096
        and len(counts) == 64
        and set(counts.values()) == {64}
        and {p["parent"] for p in pairs} == labels.keys(),
        "full matched gap inventory",
    )
    expected = {
        row + dest + "/" + gap: {base + int(dest == "1" and gap == "before_facts")}
        for row, dest, base in (("0", "0", 17), ("0", "1", 4), ("1", "0", 25), ("1", "1", 12))
        for gap in GAPS
    }
    need(distance == expected, "first train fixed; second train one token farther")
    need(lengths == {"inline/q72/m0": 2048, "workspace/q29/m41": 2048}, "balanced lengths")
    return dict(
        status="DESIGN_ONLY_NOT_ACQUIRED",
        model_calls=0,
        updates=0,
        observed=0,
        pairs=len(pairs),
        new_keys=len(tasks),
        anchor_reissued=0,
        lf=lf,
        condition="Move one LF from between train lines to immediately before the facts.",
        by_route_site_nd_gap=counts,
        lengths=lengths,
        letter_distance_row_d_gap={k: min(v) for k, v in distance.items()},
        parent=sha(inp.protocol.PLAN.read_bytes()),
        generator=sha(Path(__file__).read_bytes()),
        prompts=sha(st.pack(tasks)),
        paired_indices=sha(b"".join(map(encoded, pairs))),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--verify-only", action="store_true")
    args = p.parse_args()
    data = inp.panel.prior.pilot.pretty(design(args.tokenizer))
    if args.verify_only:
        need(data == FILE.read_bytes(), "boundary plan drift")
    print(data.decode(), end="")
