"""Score exported Station-02 replies offline. Model provenance must be verified separately."""

import argparse
import json
import sys
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v27_station_rectangle as bank  # noqa: E402
import v27_x2_cells as cells  # noqa: E402
from v27_station_rectangle import CAP, HERE, ROUTES, need, physical, sha  # noqa: E402

SLOTS = tuple(product(range(2), repeat=2))


def index(rows, field="key"):
    result = {}
    for r in rows:
        k = r[field]
        need(k not in result, "duplicate response")
        result[k] = r
    return result


def read_labels(path, small):
    blob = path.read_bytes()
    pin = json.loads((HERE / "STATION_02.json").read_bytes())
    need(sha(Path(bank.__file__).read_bytes()) == pin["generator"], "generator drift")
    plan = pin["pilot"] if small else pin
    need(sha(blob) == plan["answer_key"], "answer key drift")
    labels = index(map(json.loads, blob.splitlines()))
    need(len(labels) == plan["unique_prompts"], "label budget")
    return labels


def parse(row, lab, tok):
    ids = row["token_ids"]
    stop = row["stop_reason"]
    need(
        set(row) == {"key", "token_ids", "stop_reason"}
        and row["key"] == lab["key"]
        and type(ids) is list
        and 0 < len(ids) <= CAP
        and all(type(i) is int and 0 <= i < 32768 for i in ids)
        and 2 not in ids[:-1]
        and (
            (stop == "eos" and ids[-1] == 2)
            or (stop == "length" and len(ids) == CAP and ids[-1] != 2)
        ),
        "raw stop or identity",
    )
    text = tok.decode(ids[:-1] if stop == "eos" else ids, skip_special_tokens=False)
    alt = lab["answer"].lower() if lab["kind"] == "link" else lab["answer"].title()

    return dict(
        first=ids[0] in (lab["answer_id"], lab["alternate_id"]),
        bare=stop == "eos" and text in (lab["answer"], alt),
        literal=ids == [lab["answer_id"], 2],
        cap=stop == "length",
        text=text,
        first_id=ids[0],
    )


def at(lab):
    return lab["record"], lab["kind"], lab["entity"], lab["slot"]


def triple(r, j, s):
    key = physical(r)
    return (key, "link", j, None), (key, "direct", j ^ r["links"], s), (key, "composed", j, s)


def loaded(labels, rows, tok):
    """The key, not a record index or array order, joins a single observation."""
    obs = index(rows)
    need(obs.keys() <= labels.keys(), "foreign answer")
    table = {}
    truth = {}
    for route in ROUTES:
        gold = {at(lab): lab for lab in labels.values() if lab["route"] == route}
        need(len(gold) == len(labels) // 2, "physical census")
        table[route] = {k: parse(obs[v["key"]], v, tok) for k, v in gold.items() if v["key"] in obs}
        truth[route] = {k: v["answer"] for k, v in gold.items()}
    need(truth["inline"] == truth["workspace"], "same gold on both routes")
    return truth["inline"], table


def tally(sets, obs, fields=("first", "bare", "literal")):
    units = list(sets)
    scored = [x for x in units if all(k in obs for k in x)]
    return dict(
        planned=len(units),
        observed=len(scored),
        missing=len(units) - len(scored),
        **{name: sum(all(obs[k][name] for k in x) for x in scored) for name in fields},
    )


def flat(gold, obs):
    out = {}
    for kind in ("link", "direct", "composed"):
        keys = [k for k in gold if k[1] == kind]
        out[kind] = dict(
            **tally([(k,) for k in keys], obs), cap=sum(obs[k]["cap"] for k in keys if k in obs)
        )
    return out


def records(small):
    logical = {r["key"]: r for r in bank.records() if not small or bank.pilot(r)}
    physicals = {physical(r): r for r in logical.values()}
    need(len(physicals) == (32 if small else 768), "scope")
    return logical, physicals


def triples(physicals, gold, obs):
    items = []
    roles = defaultdict(list)
    for r in physicals.values():
        for j, s in SLOTS:
            link, direct, c = triple(r, j, s)
            alt = triple(r, j ^ 1, s)[-1]
            neighbor = triple(r, j, s ^ 1)[-1]
            need(gold[direct] == gold[c] != gold[neighbor], "triple targets")
            shared = (
                "shared_target"
                if gold[c] == gold[alt]
                else "shared_wrong"
                if gold[alt] == gold[neighbor]
                else "distinct"
            )
            roles[shared].append((link, direct, c))
            items.append((link, direct, c))

    def summary(group):
        ok = [
            c
            for link, d, c in group
            if link in obs and d in obs and obs[link]["bare"] and obs[d]["bare"]
        ]
        wrong = Counter()
        for _, _, c in group:
            if c not in obs or obs[c]["bare"]:
                continue
            k, kind, j, s = c
            alt, other = gold[k, kind, j ^ 1, s], gold[k, kind, j, s ^ 1]
            reply = obs[c]["text"]
            word = (
                reply.lower()
                if not obs[c]["cap"] and reply in (reply.lower(), reply.title())
                else None
            )
            role = (
                "shared_wrong"
                if word == alt == other
                else "other_address"
                if word == alt
                else "other_slot"
                if word == other
                else "other_or_format"
            )
            wrong[role] += 1
        return dict(
            joint=tally(group, obs),
            composed=tally([(c,) for _, _, c in group], obs),
            directly_eligible=len(ok),
            conditional=tally([(k,) for k in ok], obs),
            wrong=dict(wrong),
        )

    return dict(all=summary(items), **{k: summary(v) for k, v in roles.items()})


def edits(logical, gold):
    for key, r in logical.items():
        if r["after"]:
            continue
        b = logical[bank.twin(key, "after")]
        ci = r["links"] ^ r["tags"]
        t = r["changed_slot"]
        group = f"{r['repeat_new']}{r['stable_echo']}"
        order = [(ci, t), (ci, t ^ 1), (ci ^ 1, t), (ci ^ 1, t ^ 1)]
        pairs = [(triple(r, j, s), triple(b, j, s)) for j, s in order]
        need(
            [gold[a[2]] != gold[z[2]] for a, z in pairs] == [True, False, False, False],
            "one target edit",
        )
        yield group, r["group"], pairs


def edit_table(logical, gold, obs):
    buckets = defaultdict(lambda: defaultdict(list))
    for group, g, pairs in edits(logical, gold):
        for label in ("all", "echo/" + group, "ids/" + str(g)):
            col = buckets[label]
            for kind, i in (("composed", 2), ("direct", 1)):
                units = [(old[i], new[i]) for old, new in pairs]
                col[kind + "_change"].append(units[0])
                col[kind + "_stable"].extend(units[1:])
                col[kind + "_whole"].append(tuple(k for u in units for k in u))
            col["all_components"].append(
                tuple({k for pair in pairs for triple in pair for k in triple})
            )
            for name, (old, new) in zip(
                (
                    "changed",
                    "same_address_other_slot",
                    "other_address_same_slot",
                    "other_address_other_slot",
                ),
                pairs,
                strict=True,
            ):
                col[name].append((old[2], new[2]))

    def report(groups):
        scores = {k: tally(v, obs) for k, v in groups.items()}
        for name in (
            "changed",
            "same_address_other_slot",
            "other_address_same_slot",
            "other_address_other_slot",
        ):
            complete = [(obs[a], obs[b]) for a, b in groups[name] if a in obs and b in obs]

            scores[name].update(
                text_switch=sum(a["text"] != b["text"] for a, b in complete),
                was_correct=sum(a["bare"] for a, _ in complete),
                lost=sum(a["bare"] and not b["bare"] for a, b in complete),
                gained=sum(not a["bare"] and b["bare"] for a, b in complete),
            )
        return scores

    return {name: report(groups) for name, groups in buckets.items()}


def axes(logical, gold, obs):
    categories = defaultdict(set)
    for key, r in logical.items():
        for j, s in SLOTS:
            current = triple(r, j, s)[2]
            choices = dict(ordinal=triple(r, j, s ^ 1)[2], train=triple(r, j ^ 1, s)[2])
            which = j ^ r["links"] ^ r["tags"]
            for field in ("links", "tags", "line", "changed_slot", "stable_slot"):
                twin = bank.twin(key, field)
                if twin not in logical:
                    continue
                name = field
                if field.endswith("_slot"):
                    name = (
                        "target_order"
                        if int(field == "stable_slot") == which
                        else "bystander_order"
                    )
                choices[name] = triple(logical[twin], j, s)[2]

            for name, tgt in choices.items():
                pair = tuple(sorted((current, tgt)))
                category = "different" if gold[current] != gold[tgt] else "same"
                categories[name + ":" + category].add(pair)
    return {name: tally(items, obs) for name, items in sorted(categories.items())}


def evaluate(logical, physicals, gold, obs):
    return dict(
        unique=flat(gold, obs),
        triples=triples(physicals, gold, obs),
        source_cells=cells.station(gold, obs),
        edits=edit_table(logical, gold, obs),
        physical_pairs=axes(logical, gold, obs),
        missing_keys=sorted(k for k in gold if k not in obs),
    )


def compare(physicals, left, right):
    """Fixed, same-key bodies/routes only; include excluded components in the output."""
    items = [triple(r, j, s) for r in physicals.values() for j, s in SLOTS]

    def eligible(trip):
        return all(k in o and o[k]["bare"] for o in (left, right) for k in trip[:2])

    def score(rows):
        ids = [c for _, _, c in rows if c in left and c in right]
        return dict(
            planned=len(rows),
            both_present=len(ids),
            missing_either=len(rows) - len(ids),
            repairs=sum(not left[k]["bare"] and right[k]["bare"] for k in ids),
            damage=sum(left[k]["bare"] and not right[k]["bare"] for k in ids),
            both_right=sum(left[k]["bare"] and right[k]["bare"] for k in ids),
            both_wrong=sum(not left[k]["bare"] and not right[k]["bare"] for k in ids),
        )

    return dict(
        all=score(items),
        both_controls_correct=score([t for t in items if eligible(t)]),
        outside=score([t for t in items if not eligible(t)]),
    )


def report(labels, rows, tok, small):
    logical, physicals = records(small)
    truth, answers = loaded(labels, rows, tok)
    need(len(truth) == len(physicals) * 10, "unique scope")
    return dict(
        planned=len(labels),
        observed=len(rows),
        status="INCOMPLETE" if len(rows) < len(labels) else "SCORING_ONLY_NO_PROVENANCE_VERDICT",
        routes={route: evaluate(logical, physicals, truth, out) for route, out in answers.items()},
        inline_to_workspace=compare(physicals, answers["inline"], answers["workspace"]),
        old_gate="FAIL",
        winner="none",
        non_regression="NOT_ESTABLISHED",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("tokenizer", "labels", "answers", "out"):
        p.add_argument("--" + key, type=Path, required=True)
    p.add_argument("--pilot", action="store_true")
    p.add_argument("--answers-sha256", required=True)
    args = p.parse_args()
    blob = args.answers.read_bytes()
    need(sha(blob) == args.answers_sha256, "answer file")
    data = report(
        read_labels(args.labels, args.pilot),
        list(map(json.loads, blob.splitlines())),
        bank.tokenizer(args.tokenizer),
        args.pilot,
    )
    data.update(
        answers_sha256=sha(blob), key_sha256=sha(args.labels.read_bytes()), pilot=args.pilot
    )
    with args.out.open("x") as f:
        f.write(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n")
    print(data["observed"], "/", data["planned"], data["status"])
