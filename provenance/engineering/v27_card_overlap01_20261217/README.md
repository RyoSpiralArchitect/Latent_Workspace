# Repeating the answer on the other card

[Prospective protocol](PLAN.md) · [Inline inputs](INLINE.jsonl) · [Workspace inputs](WORKSPACE.jsonl) · [Responses and receipts](public/)

On original Mistral-7B-Instruct-v0.3, the more vulnerable first-line
question changes with the route. The requested line, question and answer
stay fixed within a triple. Only one color on the other line changes.
The columns count bare target words (lower or title case, then EOS)
**out of 96 each**; these are 384 matched triples per route, not
independent samples. All 1,152 + 1,152 replies are present.

| Line | Card | Route | Neither repeated | Target repeated | Neighbor repeated |
|---|---|---|---:|---:|---:|
| 1 | current pass | inline | 96 | 94 | 89 |
| 1 | current pass | Workspace | 85 | 33 | 76 |
| 1 | permit | inline | 94 | 29 | 74 |
| 1 | permit | Workspace | 96 | 77 | 96 |
| 2 | current pass | inline | 96 | 96 | 96 |
| 2 | current pass | Workspace | 96 | 95 | 96 |
| 2 | permit | inline | 96 | 96 | 96 |
| 2 | permit | Workspace | 96 | 96 | 92 |

For example, on `ov0.02.n1l0a0.gold` the requested current pass says
`red, green`. The other card now also contains green. Inline gives
`green`; Workspace gives `Red`. This is not just capitalization. But
pooled bare totals (1,052 vs 1,034) also obscure how strongly casing
moves: exact lowercase + EOS is 1,052 vs 177. Changing the repeated word
also changes lexical identity. The eight cells do not isolate a circuit.

Run `python -I -B provenance/engineering/v27_card_overlap01_20261217/recount.py`
from the root. This checks fixed input and output hashes and recounts the
table from recorded text and token IDs. The full [offline audit](../../../scripts/read_v27_card_overlap.py)
was replayed at `70dcbeb0e0d6d90356c645cfeabc4137541cb905`; its paired report
matched byte for byte. The public extract excludes machine telemetry,
the tokenizer and weights; the recount cannot revalidate the hardware or
decode the IDs independently. A disk hold preceded acquisition; it yielded
no rows. No updates. Historical FAIL · winner: none · non_regression: NOT_ESTABLISHED.
