"""Verify the two published, CPU-only X2 fixture runs (no optimizer or model imports)."""

import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def need(test, why):
    if not test:
        raise ValueError(why)


def read(path, *, lines=False):
    raw = (HERE / path).read_bytes()
    need(hashlib.sha256(raw).hexdigest() == PINS[path], path)
    return [json.loads(line) for line in raw.splitlines()] if lines else json.loads(raw)


PINS = {
    "scratch4/inline.jsonl": "511b237fb5a08974ef5c4db19467e6782a568289c710aad9a152dd3ccac835d9",
    "scratch4/workspace.jsonl": "d288095431a6dca0fef53af8745d07d5b2429c88e197e82f69f93b193cc539eb",
    "scratch4/FINISHED.json": "65519a3816f74a6c9140f838a3327546f3e88a3dab87e3753cbfd688ee460e4a",
    "scratch8/inline.jsonl": "91e0c34bc716358dd36586d3839fcaf4f3588ae1db595ae06767aef0c85e65b4",
    "scratch8/workspace.jsonl": "5f161357226d9062d04c38cedb51f9733548a3a44372697a9f1621f3e29d5dbd",
    "scratch8/FINISHED.json": "5707d808537344094fbb57565aa00a355e7b1b11e8904704f91f4165f7d24d94",
}


def main():
    results = [read(f"scratch{w}/FINISHED.json") for w in (4, 8)]
    for w, result in zip((4, 8), results, strict=True):
        need(
            result["status"] == "TINY_LITERAL_X_PASSED"
            and result["meter_width"] == w
            and result["production_updates"] == 0
            and (result["material"], result["base"], result["legacy"])
            == ("x2", "random_fixture", "synthetic"),
            "fixture contract",
        )
        arms = result["arms"]
        need(arms["inline"]["initial"] == arms["workspace"]["initial"], "same initial body")
    for route in ("inline", "workspace"):
        seqs = [read(f"scratch{w}/{route}.jsonl", lines=True) for w in (4, 8)]
        for step, (a, b) in enumerate(zip(*seqs, strict=True), 1):
            need(a.pop("cost_hash") != b.pop("cost_hash"), "distinct observers")
            need(a == b and a["step"] == step, "step parity")
        x = [key for row in seqs[0] for key in row["x"]]
        need(len(seqs[0]) == 32 and len(set(x)) == len(x) == 256, "full X schedule")
        arms = [r["arms"][route] for r in results]
        for k in ("initial", "final", "at16", "at32"):
            need(arms[0][k] == arms[1][k], f"{route} parity: {k}")
        for arm in arms:
            need(arm["redo17"] == "exact_meter_off", "in-memory replay")
            need(arm["saved16"] == arm["at16"]["complete"], "payload identity")
            need(arm["final"] == seqs[0][-1]["native"], "last model")
        print(route, "32/32 core rows, model and step hashes; payloads at 16 and 32 match")


if __name__ == "__main__":
    main()
