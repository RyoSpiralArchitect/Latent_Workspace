# Station-02 SEP01 · does an assigned boundary expose the requested fact?

25 December 2026 · diagnostic only. Frozen before acquisition on the
previously exposed TAIL01 development panel. No training or inline run.

## Fixed support

Use the original 320-entry prompt ledger (SHA-256
`d9abe69a6d7a87ace9e21be8c532af26a902b73354411db2ea6af6ce0bc0f468`).
Select exactly its 128 entries on the two logs with both R and T
queried and second words exchanged (TAIL01 layouts 16–79, zero based).
Require 16 exact memory backgrounds after masking only positions 31/39.
Each supports both assignments of fish/stone to R/T. Each assignment
supports both addresses (only query ID 26 changes) and both ordinals
(only ID 22). On both lines the first word is moon. Use ascending TAIL01
layout, then `moon` (12143), `Moon` (15397), then comma (29493),
space + open parenthesis (1093), newline (781), then Q1, Q2.
Both initial IDs are supplied. No separator resampling, free-prefix
selection, extension of EOS controls, rewriting or result-dependent pruning.

16 backgrounds × 2 assignments × 2 addresses × 2 ordinals × 2 cases ×
3 separators = **768 clean conditional completions**, one attempt.
The first free decision is token three. Preserve the **24 total** cap
including both given IDs (22 free steps), EOS 2, original Mistral-7B-
Instruct-v0.3, native Workspace cut 4, no pulse or cache, BF16 eager,
greedy temperature 0, top-p 1, seed 47. Keep the audited source, body,
input, runtime and per-step resource checks unchanged. Five passing
samples over at least 60 seconds before dispatch. No retry or replacement
of missing paths. No other questions, weights, judges or external calls.

## Old support and validation

TAIL01 report `cab1b061b3d24571c93bc732654bd28a53732dee`,
terminal `99413e23737cd2805c88e7c04fed3fc51825d257d95b3474b5e6fbda2b5a9769`.
All 256 prior one-ID controls remain, including 152 stops (Q1:128,
Q2:24). For the 104 where the second ID was freely selected (all Q2;
10 commas, 86 parentheses, eight newlines), require equality of
tokens, literal text, stop and every remaining decision including
vector digests (1,513 decisions). Do not copy these tails. Replays are
part of the 768, not independent replications. Keep the other 664
and all old EOS controls distinct. A mismatch blocks interpretation.

## Analysis before looking

- At the first free step measure the unconstrained 32,768-way winner,
  ties, EOS, rank (one plus number of higher scores than the better
  spelling), both spelling-summed word probabilities, combined mass
  M and H = log P(stone) − log P(fish). Candidate IDs use a leading
  space in both cases; disclose this limitation for newline and bracket.
  Report literal text and later whole-word mentions separately. Capped
  paths are censored. Neither supplied token is a model decision.
- For each separator and ordinal, hold the question including platform
  fixed and swap only the two second words. Each of 64 pairs per cell
  has two first-free decisions. Count how often **both** greedily
  follow the assigned second word, whether H has the appropriate signs
  and how the mass moves. Also re-pair at identical memory across R/T.
  These are two views of the same crossed cells. For Q1 these words
  are **not** the answer; they diagnose list continuation.
- Primary question: does Q2 increase the count of pairs following
  the exchange compared with Q1 under an identical assigned boundary?
  Show both discordant directions, H separation (stone-side H minus
  fish-side H) and its Q2−Q1 change, changes in mass, case, gap, row,
  address, ties and concentration by background. Compare comma with
  each alternative on matched cells. Use the 16 equally weighted
  backgrounds, not independent generations, as the descriptive unit.
  Keep naturally reached boundaries separate from newly imposed ones.
- Fixed IDs that agree with Q2 but not Q1 previously do not provide
  randomized evidence of a separator's role. Separate relative signal,
  usable mass, actual next choice, later mentions and stopping. A
  supplied separator precludes an unmodified one-word answer. No repair
  credit, truth-awareness, generalization or training claim, no
  calibration or threshold change. Old FAIL · winner: none ·
  non_regression: NOT_ESTABLISHED.
