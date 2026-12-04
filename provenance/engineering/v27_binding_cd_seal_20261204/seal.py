"""Make/replay two prospectively disjoint, input-only binding panels. No inference."""

import argparse
import json
import re
import sys
from collections import Counter
from itertools import product
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE.parent / "v27_binding_dev_bank_20261204"
sys.path.insert(0, str(DEV))
import intersections  # noqa: E402
import prepare as fmt  # noqa: E402
import revisions  # noqa: E402

form = fmt.form
need = form.need
COLORS = ("blue", "black", "green", "red")
NAMES = {
    "revisions": ("Alden Beryl", "Corin Dahlia", "Evren Freya", "Galen Helga"),
    "intersections": ("Ansel Bruna", "Clem Daria", "Emile Frida", "Giles Hilda"),
}
LOGS = ("FU", "MT", "NY", "VX")
CROSS = tuple(product(range(2), repeat=2))
ORD = ("first", "second")


def rev_world(g, a, b, names, palette):
    x, y, stable, stale = palette
    logs = LOGS[g]
    log_for = {name: logs[i ^ a ^ (g % 2)] for i, name in enumerate(names)}
    numeric = ((g + 2, g + 9), (g + 4, g + 7))
    log_values = {}
    log_lines = []
    for i, log in enumerate(logs):
        low, high = numeric[i]
        pair = [(low, x), (high, y)] if i == 0 else [(low, stale), (high, stable)]
        if i == 0 and b:
            pair = [(high, x), (low, y)]
        # Vary unrelated-log orientation independently of the edited-log orientation.
        if (i == 0 and g in (1, 2)) or (i == 1 and g in (0, 2)):
            pair.reverse()
        log_values[log] = dict(pair)
        log_lines.append([f"Log {log} revision {n}: {code}." for n, code in pair])
    bindings = [f"{n} uses log {log_for[n]}." for n in names]
    if g in (1, 3):
        log_lines.reverse()
    if g in (0, 3):
        bindings.reverse()
    record = " ".join([revisions._RULE, *bindings, *(s for pair in log_lines for s in pair)])
    direct = {}
    binding = {}
    for name in names:
        log = log_for[name]
        refs = []
        for n, code in sorted(log_values[log].items()):
            addr = f"{log}-{n}"
            refs.append(addr)
            direct[addr] = (name, f"Which code is printed beside revision {n} in log {log}?", code)
        gold = (x if b else y) if log == logs[0] else stable
        binding[name] = (f"What is the current code for {name}?", gold, refs)
    return record, binding, direct


def int_world(g, a, b, twin, names, palette):
    x, y, z, other = palette
    owner = g % 2
    spare_filler = other if g in (1, 2) else y
    deck = {}
    for i, name in enumerate(names):
        if i == owner:
            permit = [x, z if a else y]
            current = [y, z] if b else [x, other]
            spare = [z, spare_filler]
            if twin:
                need((a, b) == (1, 0), "twin anchor")
                current[0], spare[0] = spare[0], current[0]
        else:
            permit = [other, y if g % 2 else x]
            current = [z, other]
            spare = [x, z] if g in (0, 2) else [y, other]
        for k, arr in enumerate((permit, current, spare)):
            if (g + i + k) % 2:
                arr.reverse()
        deck[name] = {"permit": permit, "current pass": current, "spare pass": spare}
    ordered = list(names[:: -1 if g in (1, 2) else 1])
    slots = [(n, "permit") for n in ordered]
    for i, n in enumerate(ordered[:: -1 if g % 2 else 1]):
        kinds = ("current pass", "spare pass")
        slots += [(n, k) for k in (kinds[::-1] if (g + i) % 2 else kinds)]
    record = "\n".join(f"{n}'s {k}: {', '.join(deck[n][k])}." for n, k in slots)
    binding = {}
    direct = {}
    for i, n in enumerate(names):
        refs = []
        for kind in ("permit", "current pass"):
            for j, pos in enumerate(ORD):
                addr = f"{n}-{kind.split()[0]}-{j}"
                refs.append(addr)
                direct[addr] = (
                    n,
                    f"What is the {pos} code printed on {n}'s {kind}?",
                    deck[n][kind][j],
                )
        gold = other if i != owner else z if twin or (a and b) else y if b else x
        binding[n] = (f"Which code is on both {n}'s permit and current pass?", gold, refs)
    return record, binding, direct


def solve_direct(record, question):
    m = re.fullmatch(r"Which code is printed beside revision (\d+) in log ([A-Z])\?", question)
    if m:
        matches = re.findall(rf"\bLog {m[2]} revision {m[1]}: (\w+)\.", record)
    else:
        m = re.fullmatch(
            r"What is the (first|second) code printed on (\w+)'s (permit|current pass)\?", question
        )
        need(m is not None, "unknown direct question")
        cards = re.findall(rf"^{m[2]}'s {m[3]}: (\w+), (\w+)\.$", record, re.M)
        matches = [card[ORD.index(m[1])] for card in cards]
    need(len(matches) == 1 and matches[0] in COLORS, "nonunique direct answer")
    return matches[0]


def projection(r, label):
    rec = r["record"]
    if label == "target_number_blind":
        log = re.search(rf"\b{r['subject']} uses log ([A-Z])\.", rec)[1]
        rec = re.sub(rf"(\bLog {log} revision )\d+:", r"\1#:", rec)
    elif label in ("target_permit_blind", "target_current_blind"):
        field = "permit" if label == "target_permit_blind" else "current pass"
        rec, n = re.subn(
            rf"^{r['subject']}'s {field}: [^\n]+\.$",
            f"{r['subject']}'s {field}: #.",
            rec,
            flags=re.M,
        )
        need(n == 1, "field not singly addressable")
    elif label == "question_plus_bag":
        rec = fmt.wordbag(rec)
    else:
        raise ValueError("unknown projection")
    return form.canonical([r["question"], rec])


def pack_row(tok, **r):
    m, qi, qw, target = fmt.route_view(tok, r)
    r["input_ids_sha256"] = {
        k: form.sha(form.canonical(v))
        for k, v in (("workspace_memory", m), ("inline_query", qi), ("workspace_query", qw))
    }
    r["lengths"] = {"workspace_memory": len(m), "inline_query": len(qi), "workspace_query": len(qw)}
    r["target_ids"] = target
    r["target_ids_sha256"] = form.sha(form.canonical(target))
    return r


def make_group(tok, split, family, g):
    gi = g % 2
    group = f"{split}-{family}-{gi + 1}"
    names = NAMES[family][g].split()
    k = (g + (family == "intersections") * 2) % 4
    pal = COLORS[k:] + COLORS[:k]
    if g in (1, 3):
        pal = (pal[0], pal[2], pal[1], pal[3])
    specs = [(f"w{a}{b}", a, b, False) for a, b in CROSS]
    if family == "intersections":
        specs.append(("wt", 1, 0, True))
    rows = []
    lookup = {}
    for wid, a, b, twin in specs:
        record, binds, direct = (
            rev_world(g, a, b, names, pal)
            if family == "revisions"
            else int_world(g, a, b, twin, names, pal)
        )
        world = f"{group}/{wid}"
        meta = {
            "split": split,
            "family": family,
            "group_id": group,
            "world_id": world,
            "record": record,
        }
        for addr, (subject, question, gold) in direct.items():
            need(solve_direct(record, question) == gold, "direct solver disagrees")
            rows.append(
                pack_row(
                    tok,
                    **meta,
                    id=f"{world}/d/{addr}",
                    kind="direct",
                    subject=subject,
                    question=question,
                    gold=gold,
                )
            )
        for subject, (question, gold, refs) in binds.items():
            mod = revisions if family == "revisions" else intersections
            need(mod.solve(record, question) == gold, "binding solver disagrees")
            row = pack_row(
                tok,
                **meta,
                id=f"{world}/q/{subject}",
                kind="binding",
                subject=subject,
                question=question,
                gold=gold,
                direct_ids=[f"{world}/d/{ref}" for ref in refs],
            )
            rows.append(row)
            lookup[wid, subject] = row
    if family == "revisions":
        specs = [
            (f"w{a}0", f"w{a}1", names[a ^ gi], ["target_number_blind", "question_plus_bag"])
            for a in range(2)
        ]
    else:
        name = names[gi]
        specs = [
            ("w00", "w01", name, ["target_current_blind"]),
            ("w10", "w11", name, ["target_current_blind"]),
            ("w01", "w11", name, ["target_permit_blind"]),
            ("w10", "wt", name, ["question_plus_bag"]),
        ]
    all_rows = {r["id"]: r for r in rows}
    edges = []
    for left, right, name, views in specs:
        natural = [lookup[w, name] for w in (left, right)]
        bystander = [lookup[w, next(n for n in names if n != name)] for w in (left, right)]
        need(
            natural[0]["gold"] != natural[1]["gold"]
            and bystander[0]["gold"] == bystander[1]["gold"]
            and bystander[0]["gold"] not in {r["gold"] for r in natural},
            "bad directed edge",
        )
        proof = {}
        for v in views:
            a, b = (projection(r, v) for r in natural)
            need(a == b, "not an equal restricted input")
            proof[v] = form.sha(a)
        for x, y in zip(natural, bystander, strict=True):
            need(x["record"] == y["record"], "different bystander record")
            for r in (x, y):
                need(
                    len(set(r["direct_ids"])) == (2 if family == "revisions" else 4),
                    "wrong direct denominator",
                )
                ds = [all_rows[i] for i in r["direct_ids"]]
                need(
                    all(
                        d["world_id"] == r["world_id"]
                        and d["subject"] == r["subject"]
                        and d["kind"] == "direct"
                        and d["record"] == r["record"]
                        for d in ds
                    ),
                    "nonlocal direct controls",
                )
                need(len({d["gold"] for d in ds}) >= 2, "constant direct answer shortcut")
        edges.append(
            dict(
                id=f"{group}:{left}->{right}",
                group_id=group,
                family=family,
                target=[r["id"] for r in natural],
                stable=[r["id"] for r in bystander],
                equal_projection_sha256=proof,
                direct_ids_by_binding={r["id"]: r["direct_ids"] for r in natural + bystander},
            )
        )
    return rows, edges


def layout_hist(rows):
    """Joint descriptive histogram on binding cells (not independent replications)."""
    counts = Counter()
    for r in rows:
        if r["kind"] != "binding":
            continue
        rec, name = r["record"], r["subject"]
        if r["family"] == "revisions":
            binds = re.findall(r"\b(\w+) uses log ([A-Z])\.", rec)
            log = dict(binds)[name]
            colors = re.findall(rf"\bLog {log} revision \d+: (\w+)\.", rec)
            src = [n for n, _ in binds].index(name)
            pos = f"latest_slot{colors.index(r['gold'])}"
        else:
            src = re.findall(r"^(\w+)'s permit:", rec, re.M).index(name)
            ps = []
            for k in ("permit", "current pass"):
                vals = re.search(rf"^{name}'s {k}: (\w+), (\w+)\.", rec, re.M).groups()
                ps.append(vals.index(r["gold"]))
            pos = f"permit_slot{ps[0]}_current_slot{ps[1]}"
        counts[f"subject_slot{src}_{pos}_gold_{r['gold']}"] += 1
    return dict(sorted(counts.items()))


def build(tok):
    data, info, scopes = {}, {}, {}
    old_text = [
        json.loads(line)
        for f in ("CALIBRATION.jsonl", "PRIMARY.jsonl")
        for line in (DEV / f).read_bytes().splitlines()
    ]
    old_questions = {r["question"] for r in old_text}
    old_records = {r["record"] for r in old_text}
    for split, start in (("C", 0), ("D", 2)):
        rows, edges = [], []
        for family, i in product(NAMES, range(2)):
            r, e = make_group(tok, split, family, start + i)
            rows += r
            edges += e
        rows.sort(key=lambda r: r["id"])
        edges.sort(key=lambda e: e["id"])
        unique = lambda field: {r[field] for r in rows}  # noqa: E731
        kinds = Counter(r["kind"] for r in rows)
        need(
            len(rows) == len(unique("id")) == 148 and kinds == {"binding": 36, "direct": 112},
            "incorrect cell census",
        )
        need(
            len(unique("world_id")) == 18 and len(unique("group_id")) == 4 and len(edges) == 12,
            "incorrect cluster census",
        )
        need(len({(r["record"], r["question"]) for r in rows}) == 148, "duplicate visible cell")
        scopes[split] = {k: unique(k) for k in ("subject", "world_id", "record", "question", "id")}
        need(
            not (old_records & unique("record") or old_questions & unique("question")),
            "old bank overlap",
        )
        need(not (unique("subject") & {"Vale", "Quill"}), "public witness overlap")
        data[f"{split}.jsonl"] = b"".join(form.canonical(r) + b"\n" for r in rows)
        data[f"{split}_EDGES.json"] = fmt.pretty(edges)
        info[split] = dict(
            rows=len(rows),
            world_count=18,
            group_count=4,
            directed_edges=len(edges),
            kind_counts=dict(kinds),
            per_group=[
                dict(
                    group_id=group,
                    row_count=len(part),
                    binding_layout_and_gold=layout_hist(part),
                    gold_by_kind={
                        kind: dict(Counter(r["gold"] for r in part if r["kind"] == kind))
                        for kind in ("binding", "direct")
                    },
                    target_subject_edge_counts=dict(
                        Counter(
                            e["target"][0].rsplit("/", 1)[-1]
                            for e in edges
                            if e["group_id"] == group
                        )
                    ),
                    rendered_worlds=len({r["world_id"] for r in part}),
                )
                for group in sorted(unique("group_id"))
                for part in [[r for r in rows if r["group_id"] == group]]
            ],
        )
    for k in scopes["C"]:
        need(scopes["C"][k].isdisjoint(scopes["D"][k]), f"split overlap: {k}")
    receipt = dict(
        status="PRE_ACQUISITION_INPUT_ONLY",
        recipe_sha256=form.sha(Path(__file__).read_bytes()),
        source_template_sha256=form.TEMPLATE_HASH,
        tokenizer_sha256=form.TOKENIZER_HASH,
        instruction=fmt.INSTRUCTION,
        max_new_tokens=fmt.CAP,
        model_calls=0,
        planned_routes={"C": 2, "D": 6},
        splits=info,
        data_sha256={k: form.sha(v) for k, v in data.items()},
    )
    data["SEAL.json"] = fmt.pretty(receipt)
    return data


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=["write", "verify"])
    p.add_argument("--tokenizer", required=True, type=Path)
    a = p.parse_args()
    out = build(form.tokenizer(a.tokenizer))
    if a.mode == "write":
        need(not any((HERE / k).exists() for k in out), "refuse to replace sealed file")
    for key, raw in out.items():
        if a.mode == "write":
            with (HERE / key).open("xb") as f:
                f.write(raw)
        else:
            need((HERE / key).read_bytes() == raw, f"failed replay: {key}")
        print(form.sha(raw), key)


if __name__ == "__main__":
    main()
