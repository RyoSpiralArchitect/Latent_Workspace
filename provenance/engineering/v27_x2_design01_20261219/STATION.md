# Station 02 · address checks before any X2 learner

**Proposed development instrument. No Mistral answers, no calibration verdict,
no launch approval.** The [earlier hold](../../../docs/v27/FT_BRIDGE_01.md)
is unchanged. This is an input and scoring contract for a new, related task,
not a replacement for an old negative result or a protected test.

## A concrete edit

Keep the train links fixed. For four records, independently choose the
other word at C and the echoed word at B. For each record compare
the two sides; never show one side's response to the other.

```text
Train 602 stops at platform C.
Train 158 stops at platform B.
Platform C: tree, moon.
Platform B: fish, tree.
```

Change only the first word at C from `tree` to `stone`. The first word for
train 602 must change. Its second word and **both** words for train 158
must stay correct. Also ask which platform each train reaches and both
word positions by platform, without a train. Ten separate prompts per log.
Passing the link question does not imply that the composed answer used it.

| Old vs new echo at B | Stable answer echoed at C? | C (before → after) | B |
|---|---|---|---|
| old | no | tree, moon → stone, moon | fish, tree |
| new | no | tree, moon → stone, moon | fish, stone |
| old | yes | tree, fish → stone, fish | fish, tree |
| new | yes | tree, fish → stone, fish | fish, stone |

This fills both missing corners of [the X2 input audit](INPUTS.json) with
**identical old and new words**. Each change below is one matched text
comparison, not an autoregressive conversation. The names, labels and
words here are distinct from X1/X2; this remains a two-entity schema.

## Budget and eligibility

- [Proposed pilot](STATION_02.json): only 32 logs = 4 ID sets × 4 echo
  cells × 2 sides. Per route, 64 link + 128 direct + 128 composed = 320.
  Both evaluation routes on the unmodified original would cost 640 replies.
  No filtering on confidence. The assignment, row and slot orders are fixed
  **within** each ID set here. Pilot results could establish readability
  or reveal a floor, not identify an order or assignment effect.
- Full development grid (not the default pilot): within each ID set cross
  the two route assignments of trains to platforms, platform tags on facts,
  fact-line order, slot order at each platform, both echoes, and edit side.
  4 × 2⁸ = 1,024 logical logs. Exactly 512 logs appear once and 256 twice:
  when the stable answer is also echoed, swapping the two logical roles can
  yield the same printed record. There are **768 physical logs** per route
  and **512 distinct unordered edit pairs**, 128 per echo cell. Reuse only
  the exact input on the same body/route and count it once in the physical
  census. Show logical paired comparisons separately; they share endpoints.

- Full = 1,536 link + 3,072 direct + 3,072 composed = 7,680 unique
  prompts per route. The pilot is a subset, not a bonus 640. A sorted
  bag of all input tokens can index at most 1,280/3,072 correct composed
  labels per route on this set. This is a lookup ceiling, **not** model
  performance. All labels and case variants have one token; the edit itself
  changes exactly one input token, as does the requested ordinal. In the
  Workspace lane a record change never edits the question.
- Physical axes: per route 1,536 composed ordinal pairs, 1,536 target
  order pairs (answer changes), 1,536 bystander order pairs and 1,536
  fact-line reversals (answer stable). For each of train, train-to-platform
  assignment and fact-tag swaps, 1,216 pairs should change and 320 should
  stay put. Shared labels do not identify the platform. Do not multiply
  apparent sample size by the number of contrasts.
- The candidate inherits the Station 01 log style and four nouns, but uses
  different train numbers, platform letters, edit design and de-duplication.
  The Station 01 draft manifest SHA-256 is
  `6cce73a295a7a3cc1fe4b9e04150d005598e3acffca31f73a01d914f50e8f198`.
  No held-out panels were used. No model calls are part of this document.

### The row-order check is separate

The 32 logs are NOT the [worksheet's four layouts](../../../docs/v27/BINDING_TRAINING_WORKSHEET.md).
The full grid above changes fact order but still holds train-line order
within each ID set. Before advancing an order-invariance claim, use the
[order extension](STATION_ORDERS.json) of those same pilot logs:
train lines in both orders × platform facts in both orders. Its
[builder and scorer](../../../scripts/v27_station_orders.py) verify the
same native token multiset, target, question and unchanged Workspace
query. Show each order first, only then all four jointly, including
256 train-only and 256 fact-only pairs per route. A log with one missing
layout is not fully observed. This does not cross every echo-grid cell
with the second train order.

This is an input budget, not authorization. The 2,560 views already
include the 640 pilot views, and share 1,280 with the full grid. The
union is **16,640 distinct prompts per body across both routes**, not
18,560. The pilot is a cheap readability question, not a default plan
to run the union. Only an identical, verified body, route and decoding
contract can reuse an answer. No policy for protected items changes.

## How to read it

Measure original inline and original Workspace separately on **all** planned
items. No cross-question KV, peer responses or access to the solution.
Keep original cut 4, native answer position, native greedy tie behavior,
EOS 2 and 24-token cap. A future run needs a separate verified caller,
configuration, receipts, capacity check and approval. Before learning,
read the pilot by ID set: are the two direct checks readable, can both
labels and both ordinals be produced, is there a ceiling/floor, is an
apparent direction carried by a single name, case or format?

Count a semantic first choice (canonical or opposite case), exact bare
decoded word with EOS (one of those two spellings), canonical token plus
EOS, and length caps. Missing is unobserved, never a success or a tie.
Score every link/direct/composed triple first, then count the direct-correct
subset and what was excluded. When comparing two views, use the same
physical questions with both component answers correct in **both** views
as a secondary contrast, and print its complement. For a later three-body
explanation intersect the controls across all bodies; do not compare
different eligible subsets. A flip between two wrong words is not a repair.

Of 128 composed questions in the pilot, 32 have an ambiguous correct
answer shared with the other platform, 32 share the wrong alternative
between wrong slot and wrong platform, 64 have separate rivals. The
respective counts are 640, 640 and 1,792 in the full physical set.
Separate the two types of alias. Report correct-before and correct-after
for a change, the three stable pairs separately, and all four together.
All components also require both link and all direct checks on both sides.
These are diagnostic counts, not an all-or-nothing new release threshold.

### What word could have come from which cell?

The previous three-way split compares two **single** errors. A separate
[four-cell check](../../../scripts/v27_x2_cells.py) also includes the
diagonal: **T** intended cell, **N** same object with wrong ordinal,
**O** other object at the requested ordinal, **D** other object at the
wrong ordinal. Equal letters in a group (e.g. TD) mean equal *words*,
not equal attention. A bare response can match multiple cells. The
reader counts the complete match set under `source_cells`, with missing
and other/format replies separate. This does not revise any old score.

| Equalities in the printed words | X2 /256 | Pilot /128 | Full /3,072 |
|---|---:|---:|---:|
| None |64|32|1,024|
| NO only |64|16|384|
| TD only |64|16|384|
| NO and TD |64|16|256|
| TO only |0|16|384|
| ND only |0|16|384|
| ND and TO |0|16|256|

These are physical questions per route for Station, not unique experiments.
Of the pilot's 64 cases with distinct T/N/O, only 32 have four distinct
words. Keep that subset visible without replacing the full denominator.
The rule “always D” can hit the correct word on 128 X2 items. In **0/64**
edited X2 pairs is the correct word unique on *both* sides, versus 32/64
stable pairs. Each edited pair has exactly one TD endpoint. This does not
let a constant diagonal rule pass a change pair: the opposite object's
other word stays put. [Exact census](CELLS.json); replay with
`python -I -B scripts/v27_x2_cells.py`. No model response is needed.

The single and double mistakes O and D have identical totals in the
constructed pilot table below, including triple counts (the two direct
checks are perfect by construction). Their correct sets are disjoint:
the other platform cannot repeat a word inside the same two-word line.
Do not infer a source cell from a correct answer or from total accuracy.

### Can the accounting be fooled?

[Constructed pilot replies](COUNTEREXAMPLES.json) from the answer key,
identical by design across routes. Never send these to a model. All scores
below are bare words per route.

| Rule | Composed /128 | Triple /128 | Changed /16 | Stable /48 | Whole /16 | All components /16 |
|---|---:|---:|---:|---:|---:|---:|
| Key |128|128|16|48|16|16|
| Reuse pre-edit answers |112|112|0|48|0|0|
| Emit edited field for every composed question |48|48|16|0|0|0|
| Always read opposite platform |32|32|0|8|0|0|
| Always read opposite slot |0|0|0|0|0|0|
| Always read opposite platform **and** opposite slot |32|32|0|8|0|0|
| Wrong links only |128|0|16|48|16|0|

All opposite-case replies pass bare matching but fail canonical spelling.
All correct prefixes followed by a length cap pass the first test only.
With all composed answers missing the whole-edit denominator remains 16,
but none are observed.

## Local replay only

The [builder](../../../scripts/v27_station_rectangle.py) exports only
opaque keys, route and input IDs in `prompts/`; `offline_only/` must never
be exposed to a learner or sent alongside model requests. `--pilot` selects
the prelisted subset. Both sets are about the original tokenizer. Supply
a previously absent export directory.

```sh
python -I -B scripts/v27_station_rectangle.py --tokenizer "$V27_TOKENIZER" --pilot --export "$FRESH_STATION"
python -I -B scripts/stress_v27_station.py --tokenizer "$V27_TOKENIZER" --labels "$FRESH_STATION/offline_only/rows.jsonl" --out "$FRESH_STRESS_JSON"
```

For later *verified* replies, the [offline reader](../../../scripts/score_v27_station.py)
takes one JSON line per observed prompt containing only `key`, `token_ids`
(including EOS if emitted) and `stop_reason` (`eos` or `length`), plus a
separate SHA-256. It rejects unknown and duplicate IDs, malformed stops
and a pilot/full label mix-up. It is not an admission check and does not
establish model provenance or real generation.

[Back to X2](../../../docs/v27/X2_ADDRESS_01.md). Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
