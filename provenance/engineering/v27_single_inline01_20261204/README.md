# V27 / single-owner original-inline diagnostic 01

Prospective, development-only follow-up to the [closed 64-cell calibration A](../v27_binding_calibration01_20261204/README.md).
That verdict and its scheduling rule remain fixed. This is not A, B, C or D.
It neither loads a trained body nor runs a Workspace condition.

**Question.** When there is just one person, can the original Mistral emit the
color at an explicitly named address? On exactly those record bytes, can it
also emit the answer to a question requiring the current revision or the
intersection of two cards? Direct prompts ask for **every operand**, not just
the position that happens to contain the composed gold.

| Family | Groups | Worlds × layouts / group | Direct questions per record | Direct replies | Composed replies |
| --- | ---: | ---: | ---: | ---: | ---: |
| Larger revision number | 2 | 2 × 2 | 2 (one per printed revision) | 16 | 8 |
| Shared permit/current-pass color | 2 | 2 × 2 | 4 (two positions on each card) | 32 | 8 |

There are **64** unique record/question pairs, **16** record/layout units,
and just **4** source groups. Each record is presented from scratch for each
question. Reversing the order of the two lines is not an independent world.
The revision edit exchanges numbers beside two fixed colors. One intersection
group changes only the current pass; the other changes only the permit. Within
each group/world the layout edit preserves all addresses and golds.
The composed golds are balanced across all four colors *within each family*;
document-side edit direction is not separately randomized across identities.

The [literal inputs and endpoint joins](INPUTS.jsonl) and [seal](INPUT_SEAL.json)
are generated with a pinned tokenizer. A second solver derives every answer
from the literal record and question, not the authored group metadata. Each
family/role, including its direct controls, is color-balanced. No source
names, strings or examples are selected by inspecting held-back D.

**Frozen reading rule.** Greedy full-prefix original Mistral-7B-Instruct-v0.3,
one reply per cell, empty memory, unchanged instruction, max 24 tokens, EOS 2.
Remove only a terminal EOS before literal decoding; do not trim, lowercase,
extract an answer or replace a capped/invalid/missing reply. A cap is not a
correct answer even if it mentions the gold. The classifier distinguishes
wrong palette, other bare words, other EOS strings, cap, invalid and missing.
Occurrences of a color in prose are descriptive only.

First report every planned cell by family/role. Then, on the 8 record/layout
units per family, cross **all direct answers exact** with **composed exact**.
Show unreadable units separately; do not drop them from planned denominators.
For each group/layout also keep the two worlds paired: do all direct controls
pass on both, and do both composed replies follow their changed gold? Show both
layouts and literal replies; do not pool siblings as independent replicates.
There is no new pass threshold or automatic promotion to B, C, D or FT.

- Exact direct controls with recurring *wrong-color* composition motivate
  an operation-specific test. They do not locate a neural circuit.
- If strict failures are mostly explanations or caps, inspect the answer/stopping
  format separately before attributing an error to the operation.
- If direct controls also fail, composition is not isolated on that record.
  A correct composed reply does not repair a failed direct control.
- If both succeed, a fresh matched add-back of a second owner is informative.
  It is not valid to subtract the old two-person accuracy: inputs differ too.

**Limits.** On these one-person intersections the globally repeated color is
also the target. Success is consistent with a repeated-color shortcut; it
does not prove set intersection. An explicitly addressed revision question
supplies its number and need not use the same pathway as a current-code
question. Greedy outputs describe this prompt, not latent knowledge in general.
Historical FAIL, winner: none, non-regression: NOT_ESTABLISHED remain unchanged.
