"""Print paired count tables from the verified JSON. No scoring or learner calls."""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PATHS = ("inline", "workspace")
MODELS = ("O", "I", "W")
DIRECTIONS = ("O_to_I", "O_to_W", "I_to_W")
KINDS = ("link", "direct", "composed")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def tables(address, forms, ordinals, limits):
    output = []
    add = output.append

    def row(*values):
        add("| " + " | ".join(map(str, values)) + " |")

    def columns(*values):
        add("")
        row(*values)
        row(*["---"] * len(values))

    def section(s):
        add("")
        add("## " + s)
        add("")

    def changes(t):
        return f"+{t['gain']} / −{t['loss']}"

    def triple(fn):
        return " / ".join(str(fn(m)) for m in MODELS)

    add("# Paired counts · Booth-01")
    add("")
    add(
        "O is original, I and W are **teaching** paths. Read paths are spelled out. "
        "Counts are matched within a row. Subsets and diagnostics "
        "overlap; never add them as trials. "
        "Each +/− cell is gains and losses of the destination relative to the source."
    )
    section("Eight answers, sixteen answers and stronger controls")
    add(
        "Bare = the requested word in either permitted spelling, alone and ended. "
        "The first two rows per read require two edited and six stable answers respectively. "
        "Assignment pairs require two complete units, one "
        "per mapping. 34, 9 and 523 are fixed by O."
    )
    columns("Read", "Event", "n", "O / I / W", "O → I", "O → W", "I → W")
    c = address["edits"]["composed"]["bare"]
    first = address["edits"]["composed"]["first"]
    edges = address["exchanges"]
    direct = address["edits"]["direct"]["bare"]
    for r in PATHS:
        for name, stat in (
            ("Edited targets", c["target"]),
            ("Stable answers", c["protected"]),
            ("All eight", c["joint"]),
            ("All sixteen", c["double"]),
            ("All eight · fixed", c["original_24"]["1"]),
            ("All sixteen · fixed", c["original_48"]["1"]),
            ("All eight starts", first["joint"]),
            ("All sixteen starts", first["double"]),
            ("Single question · both assignments", edges["all"]["bare"]),
            ("Single question · fixed", edges["fixed_eligible"]["bare"]),
            (
                "Single question · all four layouts",
                address["decisions"]["composed"]["all_four"]["bare"],
            ),
            ("Direct · eight", direct["joint"]),
            ("Direct · sixteen", direct["double"]),
        ):
            cell = stat[r]
            row(
                r,
                name,
                stat["n"],
                triple(cell["counts"].get),
                *(changes(cell["flows"][d]) for d in DIRECTIONS),
            )
    add("")
    add(
        "Control coverage after training is reported separately. "
        "It does not redefine the rows above."
    )
    columns("Complete controls", "n", "O / I / W", "O → I", "O → W", "I → W")
    for test, stat in address["coverage"].items():
        row(
            test + " questions",
            stat["n"],
            triple(stat["totals"].get),
            *(changes(stat["flows"][d]) for d in DIRECTIONS),
        )
    row(
        "Single exchange",
        1024,
        triple(
            lambda m: (
                edges["coverage"]["O_to_I"]["reference"]
                if m == "O"
                else edges["coverage"]["O_to_" + m]["comparison"]
            )
        ),
        *(changes(edges["coverage"][d]) for d in DIRECTIONS),
    )
    section("Direction, vocabulary and order")
    add(
        "Each cell is O / I / W. Group 0: Alice and David; group 1: Lucy and Henry. "
        "Assignment is the visitor-to-letter mapping. Order "
        "bits: name and fact reversal, respectively. "
        "Every row except the last two is the same eight-answer test on a subset."
    )
    columns("Subset", "n", "Inline", "Workspace", "W−I interaction, count")
    for tag, key in (
        ("Group", "by_group"),
        ("Assignment", "by_assignment"),
        ("Order", "by_orders"),
        ("Sixteen · group", "by_group_double"),
    ):
        for val, rec in c[key].items():
            row(
                tag + " " + val,
                rec["n"],
                *(triple(rec[r]["counts"].get) for r in PATHS),
                rec["I_to_W_interaction"]["net"],
            )
    section("Ordinal pairs on the same display")
    add(
        "Each row shows O / I / W. The layout is the row of the visitor followed by the row "
        "of the requested booth, upper 0 and lower 1. Q1 and Q2 ask for the first and second word. "
        "The weaker margin is the lesser of the two log-summed "
        "spelling gaps against the adjacent word. "
        "A positive gap need not win the whole vocabulary."
    )
    columns(
        "Read",
        "Layout",
        "n",
        "Q1 bare",
        "Q2 bare",
        "Both bare",
        "Both starts",
        "Same first ID",
        "Median weaker gap",
    )
    for r in PATHS:
        rec = ordinals[r]["composed"]
        for layout, tab in [("all", rec["all"]), *rec["by_layout"].items()]:

            def total(m, q):
                key = "O_to_" + m if m != "O" else "O_to_I"
                return tab["bare"][key][q]["reference" if m == "O" else "comparison"]

            row(
                r,
                layout,
                tab["counts"]["O"]["n"],
                triple(lambda m: total(m, "Q1")),
                triple(lambda m: total(m, "Q2")),
                *(
                    triple(lambda m: tab["counts"][m][k])
                    for k in ("both_bare", "both_first", "same_id")
                ),
                triple(lambda m: round(tab["counts"][m]["median_weaker"], 3)),
            )
    add("")
    add(
        "Q1 +/− with Q2 protected counts only 01→11 and 11→01; "
        "Q2 protected means correct on both. "
        "Trade counts 01→10 / 10→01, separately. Last column includes **all** Q2 losses. "
        "The full 4×4 transitions including unchanged wrong "
        "pairs are in [ORDINAL](analysis/ORDINAL.json)."
    )
    columns(
        "Read",
        "Layout",
        "Pair",
        "Q1 +/−, Q2 protected",
        "Q2 +/−, Q1 protected",
        "Trade",
        "All Q2 losses",
    )
    for r in PATHS:
        for layout, tab in ordinals[r]["composed"]["by_layout"].items():
            for d in DIRECTIONS:
                t = tab["bare"][d]
                row(
                    r,
                    layout,
                    d.replace("_to_", " → "),
                    f"+{t['Q1_repaired_Q2_preserved']} / −{t['Q1_lost_Q2_preserved']}",
                    f"+{t['Q2_repaired_Q1_preserved']} / −{t['Q2_lost_Q1_preserved']}",
                    f"{t['Q1_repaired_Q2_lost']} / {t['Q2_repaired_Q1_lost']}",
                    t["Q2"]["loss"],
                )
    section("From a correct first ID to an answer that stops")
    add(
        "Printed means the exact case in the register. Immediate stops are shown with their "
        "own denominators: all non-EOS starts and actual right starts. Ties are retained. "
        "A capped reply is a miss, with eventual stopping unknown."
    )
    columns(
        "Read",
        "Task",
        "Body",
        "n",
        "Right start",
        "Printed start",
        "Bare",
        "Printed bare",
        "EOS / starts",
        "EOS / right",
        "Ties",
        "Caps",
    )
    for r in PATHS:
        for kind in KINDS:
            for m in MODELS:
                t = forms[r][kind]["all"][m]
                hit = t["hits"]
                row(
                    r,
                    kind,
                    m,
                    t["n"],
                    hit["first"],
                    hit["exact_first"],
                    hit["bare"],
                    hit["exact"],
                    f"{t['immediate_eos']}/{t['non_eos_first']}",
                    f"{t['after_target_immediate']}/{hit['first']}",
                    t["ties"],
                    t["cap"],
                )
    add("")
    add(
        "Counts below are at fixed read path. Stable right starts means **both** bodies started "
        "on the right word in either case. Bare gains or losses within this set describe changes "
        "after a correct start, not an intervention that fixes the first ID."
    )
    columns(
        "Read",
        "Task",
        "Pair",
        "Start +/−",
        "Bare +/−",
        "Stable right starts",
        "Bare +/− in set",
        "Text changed",
    )
    for r in PATHS:
        for kind in KINDS:
            for d in DIRECTIONS:
                cell = forms[r][kind]["all"][d]
                stable = cell["after_correct_starts"]
                row(
                    r,
                    kind,
                    d.replace("_to_", " → "),
                    changes(cell["first"]),
                    changes(cell["bare"]),
                    stable["n"],
                    changes(stable),
                    cell["text_changed"],
                )
    section("Visitor lookup")
    add(
        "Each cell is O / I / W, out of 128. Upper and lower "
        "mean the visitor line, not the fact line."
    )
    columns("Visitor", "Row", "Inline start", "Inline bare", "Workspace start", "Workspace bare")
    for name in ("Alice", "David", "Lucy", "Henry"):
        for i in (0, 1):

            def three(r, f):
                rows = forms[r]["link"]["name_by_row"][f"{name}/{i}"]
                return triple(lambda m: rows[m]["hits"][f])

            row(
                name,
                ("upper", "lower")[i],
                *(three(r, f) for r in PATHS for f in ("first", "bare")),
            )
    section("Why the first word can be wrong")
    add(
        "Composed first-word questions only. O / I / W, out of 256 per row. ‘Sibling’ is the "
        "right booth but slot two; ‘other booth’ includes "
        "both slots. Name and letter are starts "
        "outside the four words. The off-pair mass includes these and **all** other vocabulary IDs "
        "except the two words of the target booth in both cases."
    )
    columns(
        "Read",
        "Layout",
        "Target",
        "Sibling",
        "Other booth",
        "Name",
        "Letter",
        "Remaining",
        "Mean off-pair",
    )
    for r in PATHS:
        for layout in ("00", "01", "10", "11"):
            slots = forms[r]["composed"]["layout_ordinal"][layout + "0"]

            def hits(*names):
                return triple(lambda m: sum(slots[m]["resolved"].get(n, 0) for n in names))

            row(
                r,
                layout,
                hits("target"),
                hits("sibling"),
                hits("other_same", "other_crossed"),
                hits("asked_name", "other_name"),
                hits("assigned_letter", "other_letter"),
                hits("unclassified"),
                triple(lambda m: round(slots[m]["mean_off_pair"], 4)),
            )
    section("Same-body arithmetic · no extra generation")
    add(
        "The four selector columns use observed correctness in hindsight. They choose one of the "
        "two recorded replies per entire unit, display, repeated "
        "visitor–ordinal query or individual reply. "
        "The last column instead counts units with at least "
        "one error shared by both first-ID choices "
        "(not necessarily the same wrong ID)."
    )
    columns(
        "Body",
        "Bare test",
        "n",
        "Inline",
        "Workspace",
        "Unit",
        "Display",
        "Query",
        "Reply",
        "Start impossible",
    )
    for m in MODELS:
        q = limits["bodies"][m]
        for field in ("edit", "assignment"):
            for cut in ("all", "controlled"):
                t = q[field][cut]
                row(
                    m,
                    field + " · " + cut,
                    t["n"],
                    *(
                        t["bare"][key]
                        for key in ("inline", "workspace", "unit", "display", "question", "reply")
                    ),
                    t["n"] - t["first"]["reply"],
                )
    add("")
    add(
        "The arithmetic mean uses all first logits, not labels. It is not a recorded answer "
        "and has no continuation. New means both existing paths missed, but the mean was right. "
        "Each +/− column compares the mean to the named path, at fixed weights."
    )
    columns(
        "Body",
        "Question",
        "n",
        "Inline",
        "Workspace",
        "Mean",
        "New",
        "vs inline",
        "vs Workspace",
        "Mean ties",
    )
    for m in MODELS:
        b = limits["bodies"][m]
        for task in KINDS:
            seen = b["rows"][task]["all"]["first"]
            t = b["mean"][task]["all"]

            def change(r):
                x = t["vs_route"][r]
                return f"+{x['gains']} / −{x['losses']}"

            row(
                m,
                task,
                t["n"],
                seen["inline"],
                seen["workspace"],
                t["hits"],
                t["first_state"]["00"]["hits"],
                *(change(r) for r in PATHS),
                t["tie"],
            )
    add("")
    add(
        "Sources: [Address](analysis/ADDRESS.json) · [Ordinal](analysis/ORDINAL.json) · "
        "[Forms](analysis/FORMS.json) · [Route limits](bounds/ROUTE_LIMITS.json) · "
        "[Definitions](REPLAY.md). Old FAIL · winner: none · non_regression: NOT_ESTABLISHED."
    )
    return ("\n".join(output) + "\n").encode()


def generate():
    folder = HERE / "analysis"
    pins = read(folder / "VERIFIED.json")
    limits = read(HERE / "bounds/ROUTE_LIMITS.json")
    if (
        digest(HERE / "compact/READBACK.json") != limits["readback"]
        or limits["readback"] != pins["input_sha256"]
        or any(digest(folder / f) != v for f, v in pins["outputs"].items())
    ):
        raise ValueError("input drift")
    return tables(
        read(folder / "ADDRESS.json"),
        read(folder / "FORMS.json"),
        read(folder / "ORDINAL.json"),
        limits,
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    output = generate()
    dst = HERE / "TABLES.md"
    if args.write:
        with dst.open("xb") as f:
            f.write(output)
    if output != dst.read_bytes():
        raise ValueError("table mismatch")
    print(digest(dst))
