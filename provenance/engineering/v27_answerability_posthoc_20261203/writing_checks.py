"""Mechanical observations on five fixed prompts; no scoring of writing quality."""

import argparse
import json
import re
from pathlib import Path

import transitions as bound

IDS = ("w02", "s01", "s02", "s03", "s05")
WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*", re.UNICODE)
BULLET = re.compile(r"^[-+*•]\s+(.*)$")
NUMBER = re.compile(r"^(\d+)[.)]\s+\S")


def check_text(id_, text):
    bound.require(id_ in IDS, "prompt not in fixed mechanical review")
    words = WORD.findall(text)
    lines = [v.strip() for v in text.splitlines() if v.strip()]
    checks = {}
    detail = {"word_count": len(words), "empty_or_no_words": not words}
    if id_ in ("w02", "s03"):
        if id_ == "w02":
            checks["under_55_words"] = len(words) < 55
        else:
            checks["at_most_14_words"] = len(words) <= 14
    elif id_ == "s01":
        for w in ("teeth", "metal"):
            # Possessives and hyphens are word boundaries for literal requested words.
            count = len(re.findall(rf"(?<!\w){w}(?!\w)", text, re.IGNORECASE))
            detail[w + "_mentions"] = count
        checks["contains_literal_teeth"] = detail["teeth_mentions"] > 0
        checks["avoids_literal_metal"] = detail["metal_mentions"] == 0
    elif id_ == "s02":
        bullets, prefix = [], []
        for line in lines:
            match = BULLET.match(line)
            if match:
                bullets.append(match[1])
            elif bullets:
                bullets[-1] += " " + line
            else:
                prefix.append(line)
        counts = [len(WORD.findall(v)) for v in bullets]
        detail.update(bullet_words=counts, leading_nonbullet_lines=prefix)
        checks["exactly_three_recognized_bullets"] = len(bullets) == 3
        checks["each_recognized_bullet_one_to_seven_words"] = (
            all(1 <= v <= 7 for v in counts) if counts else None
        )
    else:
        indexed = [(i, m[1]) for i, ln in enumerate(lines) if (m := NUMBER.match(ln))]
        detail.update(recognized_number_strings=[v for _, v in indexed])
        checks["number_markers_1_2_3_in_order"] = [v for _, v in indexed] == ["1", "2", "3"]
        checks["starts_at_first_numbered_heading"] = bool(indexed and indexed[0] == (0, "1"))
    if not words:
        checks = dict.fromkeys(checks)  # Empty text is not successful brevity or word avoidance.
    return {"checks": checks, "observations": detail}


def compare_units(pairs):
    config = bound.free.load_plan()
    seeds = config["seeds"]
    prompts = {row[0]: row[2] for row in config["ordinary"] if row[0] in IDS}
    units = {k: {} for k in IDS}
    for a, b in pairs:
        if a["id"] not in units:
            continue
        k, seed = a["id"], a["seed"]
        bound.require(
            bound.free.key(a) == bound.free.key(b)
            and a["route"] == "direct"
            and a["prompt"] == b["prompt"] == prompts[k],
            "matched original prompt/seed",
        )
        bound.require(seed in seeds and seed not in units[k], "fixed unique seed")

        def obs(r):
            return {
                **check_text(k, r["text"]),
                "text": r["text"],
                "stop_reason": r["stop_reason"],
                "generated_tokens": r["generated_tokens"],
            }

        units[k][seed] = {"seed": seed, "base": obs(a), "ft": obs(b)}
    results = {}
    for k, rows in units.items():
        bound.require(set(rows) == set(seeds), "complete three matched seeds for " + k)
        transitions = {}
        for criterion in rows[seeds[0]]["base"]["checks"]:
            labels = {True: "met", False: "not_met", None: "unassessed"}
            table = {a: {b: 0 for b in labels.values()} for a in labels.values()}
            for r in rows.values():
                a, b = (labels[r[side]["checks"][criterion]] for side in ("base", "ft"))
                table[a][b] += 1
            transitions[criterion] = table
        results[k] = {
            "prompt": prompts[k],
            "n_source_prompts": 1,
            "paired_seeds": len(rows),
            "base_to_ft_by_observable": transitions,
            "literal_pairs": [rows[s] for s in seeds],
        }
    return results


def analyze(raw, expected):
    bound.official(raw, expected)
    raw = Path(raw)
    out = {
        "scope": "POSTHOC_MECHANICAL_ONLY_NOT_WRITING_QUALITY",
        "terminal_sha256": expected,
        "matched_prompt_ids": list(IDS),
        "arms": {},
    }
    for arm in bound.ROLES[1:]:
        _, pairs = bound.free.compare(raw / "base/free", raw / arm / "free", arm)
        out["arms"][arm] = compare_units(pairs)
    return out


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path, required=True)
    cli.add_argument("--terminal-sha256", required=True)
    args = cli.parse_args()
    print(json.dumps(analyze(args.raw, args.terminal_sha256), sort_keys=True, indent=2))
