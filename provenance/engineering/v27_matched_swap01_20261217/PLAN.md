# V27 matched readout pulse 01 · prespecified before swap acquisition

Question: does the last question-position state carry (i) the no-overlap
card-name preference and/or (ii) the gold-overlap penalty? These are **different**
within-route interventions on the original frozen Mistral-7B-Instruct-v0.3.
No training, cross-route transplant, adaptation, judge, new weights or release claim.

## Fixed sample, independent of which replies were correct

Parent: overlap 01 at 70dcbeb0e0d6d90356c645cfeabc4137541cb905.
Owner i = 0..3 in parent order; color indices red, blue, green, black, modulo four.
For the other card's variable slot 1 use (neighbor,gold)=(i,i+1), for slot 2
use (i+1,i+3). This gives eight layouts, two instances of each answer color
and each neighbor. We know the parent results; this deterministic subset is a
development probe, not blind replication or an estimate for 96 layouts.
Cross both target lines, both names, none/gold/neighbor and both routes.
Hold owner, slot, color order and target line fixed on each edge. Line 2 is a
control. No filtering by flip, sign, length, tie, casing or overlap sensitivity.

## Intervention on the actual greedy forward

One clean pass per recipient with all nine donor vectors captured. Verify
every clean first decision and generated suffix against the pinned parent.
On a separate full-prefix pass, replace **only** the last prompt token's
residual **after** block count 18,19,20,22,23,24,25,26 or 31 (1-based).
Positions align by last query token, not absolute index. Leave every earlier
token and the recipient's own record, question, route and weights in place.
Require the incoming vector to match the recorded clean recipient vector.
The donor is always clean, same depth and same route, never patched.
For each depth and six-cell group use six self-swaps, plus both directions of:
- permit/none ↔ current pass/none (name; record and question names both differ).
- For each name: none ↔ gold (overlap), none ↔ neighbor (specificity control).
A name donor is not a pure lexical or question-only intervention. Overlap
changes a color token and its identity, not just multiplicity.

One pulse at the first prediction only. Remove hooks before generating further
tokens under the normal recipient, native BF16 eager full-prefix, no KV,
greedy, EOS 2, cap 24. For identical recipient and emitted first token the
remaining deterministic unpatched suffix is computed once and referenced
within that recipient only. No teacher-forced answer, approximation, cross-ID
reuse or claim of persistent intervention. Self must reproduce the clean
full-vocabulary byte hash and reply. A guard or control failure stops the role;
no retry or partial denominators. 32 groups × (6 clean + 9 × 16) = 4,800
first decisions: 192 clean, 1,728 self, 2,880 cross. Every actual model step
has an allocator and physical sample. Keep original physical window, runtime
and floors, immutable source, exclusive output and source/body before/after.

## Readout and limits

For each depth, line, route and directed pair A→B, report clean B minus A,
effect of putting B into A and **negative** effect of A into B. Their average
is the signed reciprocal transfer, not a ratio with a small denominator.
Orient pairs current pass→permit for name and none→gold or neighbor for overlap.
Report all nine depths, signs and paired n=8; compare early (18–20), middle
(22–26) and 31 without selecting a winning depth. Also report transitions out
of the 16 directed recipients, including donor matches conditional on different
clean endpoints. Include identical endpoints and movements against the donor.

Primary observable: final lower correct minus lower neighbor B, plus actual
bare correct word+EOS (two accepted cases). Compare S = capitalized minus lower
correct, balanced B/S, strict lower token+EOS, first argmax, ties, text and stop.
An effect here is sufficiency of this vector in context at a sampled depth,
not onset, necessity, a named head, or the original source of interference.
No change can reflect later re-reading. Old FAIL / winner none /
non_regression NOT_ESTABLISHED.
