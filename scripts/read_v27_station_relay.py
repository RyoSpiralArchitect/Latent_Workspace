"""Offline replay of every first decision, exchanged block and recipient continuation."""

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import read_v27_matched_swap as audit  # noqa: E402
import run_v27_station_relay as run  # noqa: E402
import v27_station_relay_probe as p  # noqa: E402
from run_v27_binding_calibration import encoded, need, output_tokens  # noqa: E402


def digest(value):
    return isinstance(value, str) and bool(re.fullmatch(r"[a-f0-9]{64}", value))


def greedy_consistent(top, ties, maximum, z, logits):
    """A missing logit cannot overrule a known smaller tied ID or consume negative mass."""
    known = [p.IDS[k] for k, v in logits.items() if v == maximum]
    return (
        all(i >= top for i in known)
        and len(known) + int(top not in p.IDS.values()) <= ties
        and ties <= 32768 - top
        and z + 1e-10 >= maximum + math.log(ties)
        and (ties - len(known)) * math.exp(maximum - z)
        + sum(math.exp(v - z) for v in logits.values())
        <= 1 + 1e-9
    )


def decision(x):
    need(
        set(x) == {"sha256", "top", "ties", "z", "logits", "max"}
        and digest(x["sha256"])
        and type(x["top"]) is type(x["ties"]) is int
        and 0 <= x["top"] < 32768
        and 1 <= x["ties"] <= 32768
        and set(x["logits"]) == set(p.IDS)
        and all(math.isfinite(u) for u in (x["max"], x["z"], *x["logits"].values()))
        and x["max"] <= x["z"] <= x["max"] + math.log(32768) + 1e-12
        and max(x["logits"].values()) <= x["max"]
        and greedy_consistent(x["top"], x["ties"], x["max"], x["z"], x["logits"])
        and all(x["logits"][s] == x["max"] for s, i in p.IDS.items() if i == x["top"]),
        "invalid full-vocabulary decision",
    )


def verify_block(rows, rs, offset, tok):
    phases = []
    clean, paired, tails = {}, {}, {}
    for n, (op, x) in enumerate(zip(p.operations(), rs, strict=True), offset):
        name, d, r, j = op
        rec = rows[r]
        common = {
            "index",
            "kind",
            "depth",
            "recipient",
            "donor",
            "decision",
            "route",
            "token_ids",
            "text",
            "stop_reason",
            "tail_ref",
        }
        fields = common | ({"after"} if d else {"states", "lens"})
        need(
            (x["kind"], x["depth"], x["index"], x["recipient"], x["donor"], x["route"])
            == (name, d, n, rec["key"], rows[j]["key"], "workspace"),
            "exact pulse order",
        )
        a = x["decision"]
        decision(a)
        phases.append(f"generation:{n}:0")
        if d:
            need(digest(x["after"]), "packed digest")
            p.parity(name, d, r, x, clean, paired)
        else:
            need(
                len(x["lens"]) == 33
                and x["lens"][-1] == a
                and a["sha256"] == rec["expected"]
                and x["token_ids"] == rec["token_ids"]
                and x["stop_reason"] == rec["stop_reason"],
                "clean parity",
            )
            for z in x["lens"]:
                decision(z)
            states = x["states"]
            need(
                set(states) == {str(i) for i in p.DEPTHS}
                and all(
                    v.keys() == p.SITE.keys()
                    and all(map(digest, v.values()))
                    and v["end"] == v["ask_end"]
                    for v in states.values()
                ),
                "boundary states",
            )
            clean[r] = x
            if r % 2:
                need(
                    all(
                        v["memory"] == clean[r ^ 1]["states"][k]["memory"]
                        for k, v in states.items()
                    ),
                    "fixed memory across ordinal",
                )
            if r >= 2:
                need(
                    states["4"]["query"] == clean[r ^ 2]["states"]["4"]["query"]
                    and x["lens"][:5] == clean[r ^ 2]["lens"][:5],
                    "independent question",
                )
        key = (r, a["top"])
        if key not in tails:
            fields.add("tail")
            need("tail" in x and x["tail_ref"] == n, "new tail owner")
            for i, z in enumerate(x["tail"], 1):
                decision(z)
                phases.append(f"generation:{n}:{i}")
            tails[key] = (n, [a["top"]] + [s["top"] for s in x["tail"]])
        need(
            set(x) == fields
            and (x["tail_ref"], x["token_ids"]) == tails[key]
            and output_tokens(tok, x, 24)["text"] == x["text"],
            "recipient-specific greedy tail",
        )
    return phases


def replay(raw, observations, tok):
    width = len(list(p.operations()))
    need(len(observations) == run.COUNT, "all decisions")
    phases = []
    for i, (_, block) in enumerate(run.groups(raw)):
        phases.extend(
            verify_block(block, observations[i * width : (i + 1) * width], i * width, tok)
        )
    return phases, dict(
        by_kind=dict(Counter(x["kind"] for x in observations)),
        stops=dict(Counter(x["stop_reason"] for x in observations)),
        unique_tails=sum("tail" in x for x in observations),
        native_depths=33,
        updates=0,
        missing=0,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("folder", "parent", "tokenizer", "window", "report"):
        ap.add_argument("--" + k, type=Path, required=True)
    ap.add_argument("--source", required=True)
    ap.add_argument("--terminal", required=True)
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    need(not audit.g.git("status", "--porcelain", "--untracked-files=all"), "clean checkout")
    result = audit.audit(
        args.folder,
        args.parent,
        run.base.pilot.form.tokenizer(args.tokenizer),
        args.source,
        args.terminal,
        args.window,
        protocol=run,
        replay=replay,
    )
    blob = encoded(result)
    if not args.verify_only:
        with args.report.open("xb") as out:
            out.write(blob)
    need(args.report.read_bytes() == blob, "exact audit")
    print(json.dumps(result, sort_keys=True))
