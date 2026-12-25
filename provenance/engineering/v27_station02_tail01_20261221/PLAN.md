# Station-02 TAIL01 · fix the prefix, vary the question

21 December 2026. Diagnostic follow-up to RELAY01, defined before any
new inference. Original Mistral-7B-Instruct-v0.3 only, native Workspace,
cut 4. This is a conditional completion test, **never** answer credit.
Prior terminal: `b17de12b894febe2ee098f73f823c99f584a043336b262178e880f22ebcb8db9`.

## Freeze the complete square

Retain all 80 earlier blocks (ten platform/log identities in eight logs,
two printed positions, four ND layouts), both gap layouts and both
questions. A puts a blank line between trains, B before the platform
facts. Use the identical input ledger SHA-256
`d9abe69a6d7a87ace9e21be8c532af26a902b73354411db2ea6af6ce0bc0f468`
and grouping hash
`7fc7c675323e58f76582c2d747874afc7940a0ae9e9651fd3bf12a1b2a60cd7d`.
No new bank, held-out data, inline rerun, model update or judge.

For each layout and printed word (one or two), append the single token
for that exact word, lowercase or title case, to the original question
after [/INST]. This is a prefix supplied to the model, not a prediction.
Cross with requesting first or second: **160 × 2 × 2 × 2 = 1,280**
independent greedy decodes, **640** paired contrasts. The unit of
comparison is the layout, not a decode. Both members of each contrast
have identical memory and forced token, and differ only at question
position 22 (1675 vs 2444). Iterate blocks in RELAY01 order, gap A/B,
word one/two, lower/title, question one/two.

Do not inject hidden states or reuse tails. No KV cache. Same original
BF16 eager model, seed 47, greedy, stop at EOS 2, 24 tokens **including**
the fixed ID. Capture the next unrestricted 32,768-way vector and the
entire emitted path. Replay every prior (prompt, initial ID) owner:
625 exact historical continuations, including the unaltered prompts'
320 original choices. Require stepwise vector hashes, IDs, stop and text
to match. 655 combinations were not observed before. Do not silently
replace old measurements. One execution attempt, no retry or repair of
missing cells. Use the inherited admission window, source/weight checks,
per-step guards and terminal audit.

## Contrasts

- Primary: for each fixed word and case compare P(EOS next) when asked
  second minus asked first; also report the word-by-question interaction
  (word one's difference minus word two's). Average forms within layout
  before averaging layouts. Show both cases separately and count all
  directions of the paired stop and continuation transitions. No inference
  from the signs alone. Retain full-vocabulary ties, capped replies and
  the matched distributions, not only means.
- Record EOS, period (29491), newline (781), open parenthesis with or
  without leading space (1093 and 29500 separately and summed), and the
  remainder. Distinguish immediate EOS, period then EOS, more text ending
  at EOS, and cap. Extension means the latter two; a cap is censored.
  Show literal replies. Do not infer a correction from an explanation.
- Report the previously matched 91 and unmatched 69 separately, in
  particular all 20 previously unmatched lower losses in B, paired with
  their A layouts. Repeat the original matched-form restriction as a
  control, not as the primary estimate. Inspect upper vs lower, both gaps,
  first-word identity, repetition on the other platform, ND, ties and
  concentration across logs. Repeated variants are not independent.
- The prior panel is exposed and outcome-selected. Spelling, words and
  layouts may interact. Changing the ordinal also changes whether a
  particular forced word is correct. This design tests the question
  contrast conditional on that word, not general intelligence, truth
  awareness, a KV mechanism, or unconditional performance. Keep calibration
  and FT on hold. Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
