# What exactly was exchanged?

[Results](README.md) · [Fixed plan](PLAN.md) · [Replay](REPLAY.md) · [Numerical record](EVIDENCE.json)

Only the original **Workspace** route is observed here. Each line in
[GROUPS](GROUPS.jsonl) identifies one block. Zero-based line indices in
[CASES](CASES.tsv) count from block 0. Within a block the order is
**A1 A2 B1 B2**. A = one extra newline between the train lines; B = the
same newline before the platform lines. The platform facts have identical
IDs at positions 26–40 (zero based). The prompts differ at question
position 22 only, first vs second. No labels are passed into the model.

- ND: physical positions of the original service number for this platform
  and of the platform letter in the train lines (0 first, 1 second).
  Preserve leading zeros. The two may be on different lines.
- Side: the platform facts are above (0) or below (1). A change of side
  moves the same facts, without swapping the order of their two words.
- `index`: every previous lower-first bare loss from A to B. `same_above`:
  those same (log, platform, ND) above. `other_lower`, `other_upper`:
  all remaining ND configurations of these platforms, separated by side.
  Each has 20 blocks; the second two are not independently sampled
  controls or necessarily distributed the same way by platform.

## Interpreting the rows

All spans are half-open in the packed state, **after** d complete blocks.
At d=4 the streams have just met; the first joint computation is block 5.
Except for the endpoint projection and clean runs, only the first decision
receives a transplant. No hook remains for the continuation.

| Site | Slice | Source relative to recipient |
|---|---|---|
| clean | none | unaltered native forward; depth 0 is a label here |
| self | [0,70) | exact copy of itself |
| memory | [0,41) | opposite gap, same question |
| service | [0,26) | as above; both trains and boundary, d=4 only |
| facts | [26,41) | as above; same printed tokens, d=4 only |
| query | [41,70) | opposite gap, same question |
| end | [69,70) | opposite gap, same question; final prompt position |
| ask_end | [69,70) | opposite ordinal, same gap |
| ask_rest | [41,69) | opposite ordinal, same gap; includes the ordinal token |

Replacing the full query in one direction and memory in the reverse
direction creates the **same** first-step hybrid. Likewise service/facts,
and ask_end/ask_rest on opposite ordinals. They are implementation checks,
not independent evidence. End is a subset of query, not the complement
of memory. At d=4 a full memory swap exactly reconstructs the donor; an
opposite-gap query or end swap changes nothing. Even when two hybrid
first vectors match, later answers need not: each continuation uses its
recipient's original record and question plus the emitted IDs.

## Files

[OBSERVATIONS](OBSERVATIONS.jsonl) is an ordered, lossless projection
for the quantities reported here, **not** full vocabulary vectors.
Each row is `[index, decision, ids, stop, tail_ref, owned_tail, lens]`.
Decode the index as `156 * block + offset`; the ordered operations are
[defined here](../../../scripts/v27_station_relay_probe.py). Each of
the four clean rows owns 33 lens vectors (embedding through block 32).
Every decision has columns as listed in [EVIDENCE](EVIDENCE.json):
unrestricted argmax ID, number of tied maxima, maximum logit,
full-vocabulary log normalizer, then 11 unnormalized logits. A tail
owner is the first occurrence of this (block, recipient, emitted ID);
other such decisions hold the same full reply and point back to its
global row. The continuation is greedy with no KV cache.

[CURVES](CURVES.tsv) has 312 rows: four cohorts × two recipient gaps
× 39 conditions. [LENS](LENS.tsv) has 264: four cohorts × two gaps ×
33 depths. This unrestricted application of the normal final norm and
head to the last prompt state is **descriptive** except at d=32. An
early projected winner is not a generated answer. In both tables:

- Suffixes 1,2 indicate the **requested** ordinal. `h` = log P(second)
  minus log P(first), pooling lowercase and titlecase via log-sum-exp.
  `C` is half the difference h2−h1, `P` half their sum. `weak` is the
  mean of **per-block** min(−h1,h2), not the minimum of two means.
  `positive_C` and `negative_C` count strict signs. `both_H` requires
  both pooled margins positive. `d`, `up_`, `down_` refer to changes
  against that recipient's clean condition. Counts are not percentages.
- `target`, `mass`, `peak` average probabilities on the full 32,768-way
  distribution: target, both words, and top token respectively.
  `gap` compares each word's best form, target minus neighbor; `case`
  is the lowercase minus titlecase **target** logit. `top`, `neighbor`,
  `other`, `lower` count the actual winner (lowercase target in the
  last case). `tie` counts questions with multiple maxima; ties retain
  the native greedy decision.
- `bare` means just the target in either spelling with EOS. `bare_wrong`
  means just the neighboring word and EOS. `literal` requires the exact
  lowercase token and EOS. `end2` counts EOS as token two regardless of
  correctness; `period` requires a period token then EOS after the first
  ID. `eos` and `dot` are mean probabilities at step two conditional on
  the emitted first ID and a second step (`next_n`). `cap` counts lengths.
- `both` requires both questions correct and `flip` both to give the
  sibling. `repair_keep` means first wrong → right **and** second right
  → right. `gain_pair` and `loss_pair` track both-correct transitions.
  `emitted_donor` counts first-ID matches even when recipient and donor
  already agreed. It does not count causal transfers. `changed_id`
  compares to the recipient.
- [SCORES](SCORES.json) lists the global denominators and gap contrasts.
  In `gap_contrast`, the other clean layout is measured against the
  named starting layout, not a hybrid. [CASES](CASES.tsv) contains all
  80 clean blocks plus every non-self intervention on the 20 index
  blocks, with both exact decoded answers as JSON strings (EOS excluded).
  Keep tabs as delimiters and parse the text fields as JSON, not CSV
  quote escaping. Every token ID remains available in the projection.
