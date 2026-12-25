"""Recount the public endpoints only. No model, tokenizer or private runtime logs."""

import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PINS = {
    "inline": (
        "9da872e048acafccdaf5ecd2ccfffc3e3fbf87ef749d21d946d2fe3e281bb34a",
        "29cdfdf7bcd196ae19bc44f197eaef0e59ff23cb73c68d0b3984f98341c3a425",
    ),
    "workspace": (
        "96cb7b38cbb26331f91274c6d2fbb8d4b442fcbd8092a61c937a2ab39bf05fe8",
        "9e89c847e64cbafb96448696947cfda457e4db0e42c9137c41b891a9144274ef",
    ),
}


def checked(path, pin):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError(f"digest mismatch: {path.name}")
    return data


def rows(route):
    folder = ROOT / "public" / route
    terminal, material = PINS[route]
    receipt = json.loads(checked(folder / "FINISHED.json", terminal))
    for filename in ("ROWS.jsonl", "BODY.json"):
        content = checked(folder / filename, receipt["files"][filename]["sha256"])
        if filename == "ROWS.jsonl":
            observations = list(map(json.loads, content.splitlines()))
    inputs = checked(ROOT / f"{route.upper()}.jsonl", material)
    for raw, obs in zip(inputs.splitlines(), observations, strict=True):
        row = json.loads(raw)
        if any(row[k] != obs[k] for k in ("id", "query_ids", "memory_ids")):
            raise ValueError("input mismatch")
        yield row, obs


def main():
    meta = {row["id"]: row for row, _ in rows("inline")}
    for route in PINS:
        bare = Counter()
        exact = 0
        for row, obs in rows(route):
            item = meta[row["id"]]
            exact += item["target_ids"] == obs["token_ids"]
            cell = (item["line"], item["card"], item["overlap"])
            bare[cell] += obs["text"].lower() == item["gold"] and obs["stop_reason"] == "eos"
        print(route, "bare", sum(bare.values()), "strict", exact)
        for line in (1, 2):
            for card in ("current pass", "permit"):
                print(line, card, *(bare[line, card, k] for k in ("none", "gold", "neighbor")))


if __name__ == "__main__":
    main()
