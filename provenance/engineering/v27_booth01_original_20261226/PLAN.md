# Booth-01 · original, unforced, two read routes

**Development measurement only.** Parent: [readiness](../../../docs/v27/FT_READINESS_01.md)
after #38–53 were integrated at `2c0d497d4ac815fbb6977fa523d2ea96f9fbd27c`.
The original-only scope is separate from any change to the
[no-FT lock](../../../configs/v27/FT_READINESS_01.json), SHA-256
`9d99adccdd040c6cf1cf0fe8531caf3a11c5655c7a7b36405b5e5f0cc09c3ab7`.
No X2, teacher, protected panel, final release decision or checkpoint.
Keep prior B on hold, C/D closed, old FAIL, winner none and
non_regression NOT_ESTABLISHED. Neither shortcut performance nor any one
positive result grants FT admission.

## Frozen before acquisition

- Use only the pinned original Mistral-7B-Instruct-v0.3. Inline, then native
  Workspace at cut 4. Eager BF16, re-encode every prefix and record,
  unbatched, no cache, no text feedback or supplied tokens. Seed 47, greedy
  full vocabulary (lowest-ID tie), EOS 2, 24 suffix IDs maximum including
  EOS. Preserve ties and caps, no retry, no substitute responses.
- [Export](../../../scripts/prepare_v27_booth_original.py) each route sorted by
  its own native key and [admit](../../../scripts/run_v27_booth_original.py)
  only those exact two prompt files. No labels to the model. Seal source
  before import, check HF round trip and original body and monitor the same
  admission/step limits as Station. Each step attests the actual full prefix,
  memory, chosen ID, logit digest, ties, peak and EOS. Preserve a lossless
  first vector; later logits are not independently reconstructible. One
  terminal over 5,120 + 5,120; an interruption retains missingness and
  blocks complete-cohort reporting.
- [Verify](../../../scripts/read_v27_booth_original.py) the terminal, manifest,
  native path and resource guards, then [score](../../../scripts/score_v27_booth_original.py)
  via the unchanged endpoints. Bare permits either specified case alone
  at EOS. No trimming. Exact decoded text, printed ID then EOS, first
  native ID and stop are different measurements. The denominator for
  immediate EOS after a content decision excludes an initial EOS. A cap
  is non-bare and its eventual stop unknown.

## Interpretation

Each read route: 512 displays × (2 links + 4 direct + 4 composed). One
primary unit requires both target answers and all six protected answers
bare-correct (256 edits). Also require both assignments for an address
reading (128 paired units, 16 replies each). A same-row guess can get
128/256 but 0/128; it is a falsifier, not a statistical null. Freeze the
24-control stratum on both original routes only. Keep all failures.

Report paired gains and losses on logical keys, including both groups,
both name and fact orders and paired assignment changes. Separate wrong
booth, sibling, crossed ordinal, outside winner, case and continued text.
Compare the weaker of the two signed ordinal margins with actual choices
and addressed-pair mass. Condition additionally on link and direct
outcomes as a **description**, not a causal decomposition. Inspect all
four presentations together. Do not pool these repeated views as
independent problems. Diagnose instructions, direct selection, composition
or ceiling using the original readiness table, without a new pass cutoff.
