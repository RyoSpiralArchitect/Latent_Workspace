"""Station-02 pilot counterexamples made from its answer key, never model inputs or replies."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import score_v27_station as score  # noqa: E402
from v27_station_rectangle import HERE, ROUTES, need, physical, sha, tokenizer  # noqa: E402

SCENARIOS = (
    "key",
    "case_only",
    "opposite_address",
    "opposite_slot",
    "opposite_both",
    "wrong_link",
    "replay_before",
    "write_everywhere",
    "missing_composed",
    "correct_then_cap",
)


def fixture(labels, scenario):
    need(scenario in SCENARIOS, "unknown synthetic rule")
    logical, records = score.records(True)
    lut = {(x["route"], *score.at(x)): x for x in labels.values()}
    rows = []
    for key, lab in labels.items():
        rec, kind, j, s = score.at(lab)
        r = records[rec]

        def token(rid=rec, entity=j, pos=s, field="answer_id"):
            return lut[lab["route"], rid, kind, entity, pos][field]

        winner = token()
        if scenario == "case_only":
            winner = token(field="alternate_id")
        if scenario == "wrong_link" and kind == "link":
            winner = token(entity=j ^ 1)
        if kind == "composed":
            if scenario == "opposite_address":
                winner = token(entity=j ^ 1)
            if scenario == "opposite_slot":
                winner = token(pos=s ^ 1)
            if scenario == "opposite_both":
                winner = token(entity=j ^ 1, pos=s ^ 1)
            if scenario == "replay_before" and r["after"]:
                before = logical[score.bank.twin(r["key"], "after")]
                winner = token(rid=physical(before))
            if scenario == "write_everywhere":
                winner = token(entity=r["links"] ^ r["tags"], pos=r["changed_slot"])
            if scenario == "missing_composed":
                continue
        capped = scenario == "correct_then_cap" and kind == "composed"
        rows.append(
            dict(
                key=key,
                token_ids=[winner] * score.CAP if capped else [winner, 2],
                stop_reason="length" if capped else "eos",
            )
        )
    return rows


def compact(x):
    c = x["unique"]["composed"]
    e = x["edits"]["all"]
    return dict(
        planned=c["planned"],
        missing=c["missing"],
        caps=c["cap"],
        first=c["first"],
        bare=c["bare"],
        literal=c["literal"],
        triple=x["triples"]["all"]["joint"]["bare"],
        change=e["composed_change"]["bare"],
        stable=e["composed_stable"]["bare"],
        whole=e["composed_whole"]["bare"],
        whole_observed=e["composed_whole"]["observed"],
        all_components=e["all_components"]["bare"],
    )


def stress(labels, tok):
    data = {}
    for scenario in SCENARIOS:
        result = score.report(labels, fixture(labels, scenario), tok, True)
        left, right = (compact(result["routes"][k]) for k in ROUTES)
        need(left == right, "constructed rules should match between views")
        data[scenario] = left
    return dict(
        status="ANSWER_KEY_COUNTEREXAMPLES_ONLY",
        model_calls=0,
        calibration="NOT_RUN",
        per_route=data,
        driver=sha(Path(__file__).read_bytes()),
        scorer=sha(Path(score.__file__).read_bytes()),
        cell_reader=sha(Path(score.cells.__file__).read_bytes()),
        pilot=sha((HERE / "STATION_02.json").read_bytes()),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--labels", type=Path, required=True)
    p.add_argument("--tokenizer", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    data = stress(score.read_labels(args.labels, True), tokenizer(args.tokenizer))
    with args.out.open("x") as f:
        f.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(data["status"], len(data["per_route"]))
