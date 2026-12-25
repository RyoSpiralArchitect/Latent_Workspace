# Station-02 / TRAIN01: complete only the train-line complement

Decision before collection. “Train” is a railway service, **not** fine-tuning.
Exposed engineering data on the original Mistral-7B-Instruct-v0.3 only.

[Four presentations](../v27_x2_design01_20261219/STATION_ORDERS.json) ·
[exact delta](TRAIN_DELTA.json) · [earlier fact delta](../v27_station02_fact01_20261220/FACT_DELTA.json)

## What is fixed

Keep 640 pilot and 640 fact-reversed answers exactly as recorded. Acquire
only 1,280 distinct, previously missing prompt keys (per route: 128 link,
256 direct, 256 composed). The two service lines exchange places, at
both fact orders. Questions, words, platform references, train links,
native cut 4, body, tokenizer, BF16, template and greedy cap 24 are
unchanged. One sequence at a time, no intervention, forced stop, label
input, provider, update, checkpoint or retry. If incomplete retain missing
cells, do not substitute a different assay. Gate: same source, window,
resource and independent readback requirements. Do not pool sessions
unless prompt, program invariants, hardware/runtime, graph, decode and
body equality pass. Equal receipts do not eliminate session confounding.

For each of 320 invariant questions per route define A (pilot), B (fact
lines reversed), C (train lines reversed) and D (both reversed), relative
to the pilot record. A and B are two earlier sessions; C and D share a
new one. This is not the absolute nominal-ID order in STATION_ORDERS.
Distinguish the **associated** train being first/second: for a direct
platform query this is the train serving it, not part of the question.
Orient fact position by the target word: outer = first word on the upper
fact or second word on the lower fact. The other two sites are inner.

## Paired readout and interpretation

- Primary comparison: direct inner minus outer at fixed train lines (A/B
  and C/D separately), Workspace minus inline, with gains and losses, all
  128 questions, both directions, ID family, ordinal, echo, shape and tie
  visibility. Also align by printed associated-train position. Check the
  two ordinal cue contrasts against word preference under F (best spelling)
  and G (two-case log-sum-exp) in both fact positions, not cue sign alone.
- Hold fact order fixed to measure the train-only change (A/C and B/D).
  Compare 256 direct and 256 composed pairs per route and 128 train links.
  Report first token, bare word + EOS (case allowed), literal canonical +
  EOS separately. Include full-vocabulary target and neighbor mass; positive
  pairwise margins are not free-answer successes. Count ties, capitalization,
  explanations and capped replies. Track the original 22 losses and eight
  exposed continuations individually; these are selected, not fresh tests.
- Preserve both ordinal answers on the same line over all four layouts
  (64 lines per kind); track train links and direct controls in both routes
  on every order, plus the outside stratum. Re-score the complete order
  and edited/stable controls. Compare single-axis and joint reversals:
  the latter can hide an intermediate error. Do not treat repeated cells
  as independent draws or tune on success-selected examples.
- If the direct penalty follows fact position in both orders, prioritize
  balanced ordinal selection; if merely swapping train lines changes direct
  choices, protect against global context sensitivity too. Stable direct
  answers with fragile composition favor a separate routing test. Localized
  suffixes warrant a separate stopping test. No inference of mediation,
  training effect, new threshold, criterion change or FT admission. Retain
  old FAIL / winner none / non_regression NOT_ESTABLISHED.
