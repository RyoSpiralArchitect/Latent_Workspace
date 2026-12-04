"""Post-closure transcription only. Never normalize, grade, change gold, or issue calls."""

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
END = "a9e46da338cdf88b4386e688df20797c61e775985073ee6d36789a48c888c21a"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def lines(path):
    return [json.loads(s) for s in path.read_bytes().splitlines()]


def literal(text):
    # A JSON string inside a Markdown code span preserves case, whitespace and quotes.
    # Our frozen panel contains no literal pipe/backtick in these fields.
    if any(c in text for c in "|`"):
        raise ValueError("needs explicit Markdown escaping")
    return "`" + json.dumps(text, ensure_ascii=False) + "`"


def render():
    f = HERE / "furnace"
    terminal = json.loads((f / "FINISHED.json").read_bytes())
    seal = json.loads((HERE / "INPUT_SEAL.json").read_bytes())
    report = json.loads((HERE / "REPORT.json").read_bytes())
    if not (
        digest(f / "FINISHED.json") == report["terminal_sha256"] == END
        and digest(f / "ROWS.jsonl") == terminal["files"]["ROWS.jsonl"]["sha256"]
        and digest(HERE / "INPUT_SEAL.json") == terminal["input_seal_sha256"]
        and digest(HERE / "INPUTS.jsonl") == seal["input_sha256"]
    ):
        raise ValueError("input or recovered bytes differ")
    given, obs = lines(HERE / "INPUTS.jsonl"), lines(f / "ROWS.jsonl")
    if not (
        [r["id"] for r in given] == [o["id"] for o in obs] == seal["row_order"] and len(obs) == 64
    ):
        raise ValueError("order or census mismatch")
    outs = {o["id"]: o for o in obs}
    text = [
        "# All 64 literal replies: original Mistral, inline",
        "",
        "Each row shows the sealed gold and the actual decoded suffix as JSON strings. "
        "A direct and a composed question share exactly the record printed above them. "
        "Every stop was EOS; only this final EOS is omitted. This view does not change the "
        "[registered score](REPORT.json). [Source token IDs](furnace/ROWS.jsonl).",
    ]
    for u in report["units"]:
        members = [r for r in given if r["unit"] == u["unit"]]
        if [r["id"] for r in members] != u["required_direct"] + [u["id"]]:
            raise ValueError("operand join mismatch")
        text.extend(
            [
                "",
                "## " + u["unit"],
                "",
                "```text",
                members[0]["record"],
                "```",
                "",
                "| Address | Question | Gold | Literal reply | Strict class |",
                "| --- | --- | --- | --- | --- |",
            ]
        )
        for row, strict in zip(members, [*u["direct"], u["composed"]], strict=True):
            o = outs[row["id"]]
            if o["stop_reason"] != "eos" or o["token_ids"][-1] != 2:
                raise ValueError("stop needs explicit annotation")
            text.append(
                "| "
                + " | ".join(
                    [
                        row["address"],
                        row["question"],
                        literal(row["gold"]),
                        literal(o["text"]),
                        strict,
                    ]
                )
                + " |"
            )
    return "\n".join(text) + "\n"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=["write", "verify"])
    a = p.parse_args()
    target = HERE / "LITERAL_PANEL.md"
    result = render()
    if a.action == "write":
        with target.open("x") as f:
            f.write(result)
    if target.read_bytes() != result.encode():
        raise ValueError("literal transcription differs")
    print(digest(target))
