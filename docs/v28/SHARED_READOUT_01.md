# V28 direction · a reusable record, a revisable request

**Proposal, not an execution manifest.** Do not change the [V27 X2
pair](../v27/X2_FT_01.md), train a third body, or authorize acquisition
from this note. Use its *final* frozen bodies once qualified, plus the
same independent original, before learning any router. Keep the existing
native paths intact as controls. A failed or incomplete V27 run does
not supply a smaller substitute cohort.

## What should be shared?

Treat a record as something that stays available while the question
changes. Treat the request as something that may need a second look at
the record. The aim is for an edit to change **only what it should**,
with the answer following both the assignment and the requested slot.
The unit of integration is the live representation **before** the
full-vocabulary choice. The goal is not to emit two answers and decide
which one looked more fluent.

Two [original-only observations](../../provenance/engineering/v28_booth_route_bounds01_20261226/README.md)
suggest different tests:

- **David → J → first → star:** competing wrong winners can hide a
  common useful alternative. A fixed mean repairs 18/312 composed joint
  misses but loses 174 starts relative to W while gaining 73. Test
  selection against *all* vocabulary competitors and preserve existing
  hits, including second words.
- **Alice → J → second → gold:** both paths answer `rain` despite
  reading J and its second word correctly in isolation. A scalar mixture
  cannot dislodge a shared winner in exact arithmetic. On the original,
  33/120 shared second-word misses have both exact-question constituents
  bare on both routes. This is a useful falsifier, not a new denominator
  for optimization. Neither case proves where the information resides.

The two failures need not coexist on a trained body. If they disappear,
do not keep tuning to the exposed examples. The [forced suffix](../../provenance/engineering/v27_station02_tail01_20261221/README.md)
and [separator](../../provenance/engineering/v27_station02_separator01_20261225/README.md)
observations are secondary: conditioning on a token is not choosing it.

## Step 0 · separate teaching from reading

On a separately approved readout, bind each body to its hash, architecture,
tokenizer, template, cut, dtype, attention, output head and generation
contract. Use **one body at a time**, matched prompts and a clean state
per reply. Score the two existing read paths × O, I-trained and W-trained.
Only reuse O where the execution and inputs match. Training trajectories
and teacher-forced stops cannot substitute for these cells.

First report the frozen V27 contrasts (including each trained body
minus O at each read path). Then on each body repeat the same upper
bounds and the fixed mean with no tuning. Preserve every crossed gain
and loss. Keep the O-defined stratum and report its new coverage, not
a stratum selected on the new bodies. Keep double failures explicit.
A route advantage in one cell is not a V28 result.

## Step 1 · identify one useful state transition with frozen weights

The [native graph](../../src/latent_workspace/native_memory.py) already
offers a natural boundary through [the host interface](../../src/latent_workspace/host.py):
encode the record and query separately, pack, then use the remaining
host and its normal head. With no memory the graph bypasses the split.
The [inline prompt](../../scripts/prepare_v27_selectivity_inputs.py)
puts the record **inside** the instruction template. Its tokens, local
positions and order are not the packed prefix. Mixing these tensors
by array offset would confound content, formatting and position.

Start with *one* fixed physical layout: the existing W record IDs M,
then the existing W query IDs Q. Do not add a new marker or duplicate
a BOS. Freeze the same cut as V27. Define two **matched** question
states on this layout:

1. **S:** form R and U from independent M and Q streams to the cut.
   Decode [R,U] as the exact W reference.
2. **J:** early access on the same token sequence. Encode [M,Q]
   jointly to the cut. Extract the query columns V. Read [R,V] with
   the same decoder. This is a joint-access control on the W layout,
   **not** the native inline prompt. Also run the true packed joint
   control to measure any difference from replacing its prefix with R.
   Account for causal prefix invariance, padding, positional origin and
   numeric variation before attributing a difference to early access.
3. **Bridge:** keep R and all earlier U columns. Replace only the
   current final valid query state by its same-input V counterpart.
   This tests an early-context request with the independent record and
   request history retained. The complementary intervention replaces
   only earlier query columns. Test neither, last, earlier, both. Use
   the original dtype and an exact column selection, not a blend with
   rounding at the endpoints. No layer search.

The reference may reset local positions for Q. Where the backend
supports it, isolate early cross-access with a joint-position,
blocked-attention control using identical IDs and positions; compare
it to S too. Require explicit mask verification and self-replay. If
unsupported, label access vs position **unresolved**. Never infer
a pure request vector from a last-position transfer: V already contains
context. Keep backend-specific positions, norm, packing and precision
inside a host adapter. No loss on a particular numbered Mistral layer.

### Controls that can kill the idea

- Hold the prompt, template, tokenization, requested position and
  number of active columns fixed when attributing a state difference.
  No algebra on unrelated row offsets or across checkpoints. Log
  pre- and post-cast differences, actual changed IDs and exact self
  transfers. A perturbation that disappears after the cast did not
  reach the reader. A failed no-op or both-columns endpoint check
  blocks the mechanism comparison on that backend.
- Run the same two pre-join encodings for each diagnostic cell, then
  replace nothing, a part, or all of the query. Include masked/dummy
  compute controls and charge both encodings even if the result
  could be cached. Report real token counts, FLOPs estimate, peak
  memory and latency alongside the two cheaper native baselines.
- First test the free initial choice. For a bounded suffix follow-up,
  predefine whether the exchange acts at the final **prompt** column
  alone or the current last column on every step. Keep first-only and
  repeated writes separate. Trace actual generated histories, EOS,
  overflow and no-answer prompts. Re-encoding a common future answer
  cannot demonstrate an improvement in free generation.
- Holding U fixed, replace R with the register from the other assignment
  or one-word edit. Holding R fixed, replace U with the other question
  (same visitor, opposite ordinal; same ordinal, different visitor).
  V carries record information: recompute V from the intended pair
  for a coherent run. Deliberately inconsistent R/V or U/V swaps are
  separate conflict diagnostics, not correct/incorrect tasks. Include
  same-input and irrelevant edits. Trace first-word, adjacent-word,
  other-record and outside scores; compare with actual free replies.
- Preserve the whole eight and sixteen: count target repairs with six
  unchanged answers protected, then require the opposite assignment.
  Report matched declines, both ordinals on the same record, constituent
  controls, case, ties, early stops, cap failures and missingness. Use
  exact output distributions, not just pairwise margin signs. A benefit
  that vanishes under reassignment may be following line order.

## Step 2 · only after the diagnostic

| Frozen-body finding | Next experiment, not a release decision |
|---|---|
| Stable repair from the final request, controls and protected rows intact | Test a small request update at the existing cut, with the record unchanged and a tied native head. Compare to J and an equally expensive no-op. |
| Only earlier columns or the full joint stream help | Test earlier context access or revise the encoding; do not prescribe a last-token adapter. |
| Both branches still make the same wrong choice despite readable components | Challenge the binding of record × ordinal before selecting an answer. Change assignments without changing facts; change questions without moving the register. |
| Correct starts survive but valid endings do not | Test a separate output-form intervention. Do not credit termination as better binding. |
| Improvements track format, position, numerical noise or additional compute | Keep the control as the explanation until a matched contrast separates it. |
| The simpler existing read path matches the improvement | Keep the simpler path; do not introduce a router for its own sake. |

If a learned mechanism is warranted, begin with a single residual read
`U' = U + g(U,R) · read(U,R)` on the last valid request. No future
tokens, teacher answers, visitor names or ordinal IDs as routing labels,
no gold row selection and no access to test correctness. Start from an
exact bypass, but verify that the trainable path has a nonzero gradient:
a zero gate *and* a zero update can permanently disconnect it. Hold
budget, initialization, data and exposure fixed; add a matched no-reader
arm. A learned update must beat the corresponding compute, layout and
output controls. A no-X control is a different comparison.

Reserve genuinely new identifiers, value sets, register sizes, orders,
distractors and tasks. Include unchanged, absent and contradictory
evidence, factual edits, a second request, and removal of the register.
State what stays fixed across turns, when to invalidate it and which
edits must be local. Track base-correct losses, exact copying, direct
versus rationale accuracy, ordinary writing and multi-turn behavior
separately; a shorter response or changed confidence is not a proxy for
improved general ability.

**Current ceiling.** This is a design, not a running reader or a
validated improvement. The [first engineering attempt](../../provenance/engineering/v27_x2_ft01_20261226/README.md)
stopped before a file was written. Its visible check update is not a
trained V27 comparison body. Old FAIL · winner: none · non_regression:
NOT_ESTABLISHED.
