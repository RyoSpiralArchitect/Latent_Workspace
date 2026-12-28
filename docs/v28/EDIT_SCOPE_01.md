# V28 · Where does an edit stop?

**Decision note · 28 December 2026 · design, not a run.** Starting point:
[V27 results at 60b35e3b](https://github.com/RyoSpiralArchitect/Latent_Workspace/tree/60b35e3bc32fd621da420239990773cc7599aee7/docs/v27).
No V28 activations, fitted reader, new test prompts or deployment approval
are implied. The historical gate is **FAIL / winner: none /
non_regression: NOT_ESTABLISHED**. The earlier B hold and closed C/D
instruments [remain closed](../v27/X2_FT_01.md).

> When one part of a world changes, can the model reconstruct, internally
> and for the question at hand, which consequences should change?

A good system should be able to notice a change and **not use it** for a
particular question. After a visitor changes booths, the very same fact
can become relevant to someone else. Holding all answers fixed fails this
test as surely as rewriting all of them.

## What we are bringing back

The [project's account of V4](../v20/SCOPE.md#where-the-flip-test-came-from) asks whether a
model can use its own causal hidden states to do additional work **before
speaking**. Its original package predates this repository. Keep that
ambition, not a requirement to revive its exact vocabulary residual.
[V9](../../configs/v9_reference/MATRIX.json) narrowed the test: form one
record before seeing future questions, reuse it, change a local fact
and demand both the intended flips and preservation elsewhere.

Here the record `R` stays reusable. A temporary state `s` belongs to
one request. It can revisit `R`, change what is selected and then
disappear. A new question resets `s`; an edit invalidates the old `R`.
No shared state may retain a previous question's answer. A successful
swap establishes a possible route, not that a trained model uses it.
A good one-step reader establishes access, not deliberation.

## Why this question now

| Evidence | Decision and limits |
|---|---|
| 26 Dec · [original-only bounds](../../provenance/engineering/v28_booth_route_bounds01_20261226/README.md) | Choosing between existing replies, even in hindsight, gave 11/128 complete exchanges. Keep both real read paths and the fixed first-vector mean as controls. [The initial proposal](SHARED_READOUT_01.md) preceded the fitted results. |
| 27–28 Dec · [two independent fits](../../provenance/engineering/v27_x2_ft03_20261227/README.md), [crossed readout](../../provenance/engineering/v27_booth01_pair01_20261228/README.md) | The predicted training × reading interaction was +21/256. I-trained → W-trained was 106 → 116 on Workspace but 76 → 65 inline. At both assignments W/Workspace was only 18/128; the O-qualified 34 gave 19 → 19 on Workspace. One fit each. Keep both directions and the original O; no winner. |
| 28 Dec · [post hoc protection](../../provenance/engineering/v27_booth01_stability01_20261228/README.md) | Ten of eleven new eight-answer successes had the edited answers right already. Five repaired a first word, five removed a period. One loss. Only two first-word gains remain on the joint 184-unit tie-free restricted slice. Never reduce the main population to that slice. |
| 28 Dec · [ORDER](../../provenance/engineering/v27_booth01_pair01_20261228/ORDER.md) | In 69/1,825 eligible W questions the two routes had the same wrong, strict first maximum. In 68 it was the adjacent word. The David example was chosen after inspection. Move the intervention **before** choice; do not treat selected failures as a new test set. |

For any rival `v` to that shared winner `w`, each route gap
`z[w] − z[v]` is strictly positive. With finite logits and scalar
weights `a,b ≥ 0`, `a+b > 0`, the combined gap is
`a·gap_inline + b·gap_workspace > 0` in exact arithmetic. Even
question-specific scalar weighting cannot fix those first choices.
This is not a theorem about per-token gates, nonlinear readers, all
questions or the rest of generation. Log rounding-induced ties separately.

## Sequence and decision rights

1. **[ORDER · locate the useful computation](ORDER_BRIDGE_01.md).**
   First verify the unchanged S path and the placement of the query.
   Then test cut-4 early access separately from a transfer after first
   contact. A frozen word donor has to survive a change of answer.
2. **[Scope · follow all four consequences](SCOPE_MATRIX_01.md).**
   Keep the pre-edit question literally identical. Separate limited
   spread, narrowing at contact and a decision that withstands pressure.
   Test all three even if the last-position hypothesis fails.
3. **[Learning · make the next read depend on the last](READER_01.md).**
   Choose the smallest mechanism supported by the preceding contrasts.
   Test one read, feedback, and equally many useful reads without
   feedback. Only then consider another controlled full update.

The first deliverable after this plan is **an offline identity fixture
and a costed, independently reviewed run card**, not a training launch.
Machine identity, access to saved bodies, capacity, model hashes, prompts,
shapes, code, arms, roles, seeds, coverage, hard budgets, thresholds and
failure handling must be pinned separately before acquisition.

## What would change our minds?

If a simpler native read matches the gains, use it. If a word rather
than the receiver's assignment travels, return to binding. If only
stopping moves, study output form separately. Broken identity, missing
evidence and a well-measured negative are three different outcomes.
A cheap exploratory result can justify a sharper test without clearing
a release gate. A new hypothesis gets its own inputs and decision record.

Design lenses, **not evidence**: the BetweenField and TranslationDrive
ideas suggest testing what a transfer preserves, what changes in the
receiving context and whether the reverse transfer is asymmetric.
ThresholdField and DriftDrive suggest separating a continuous shift
from crossing a choice boundary and checking cancellation. The assays
below use explicit interventions and output quantities, not a field
score or a sum of changes across layers. No plugin is needed to replay
the checks.

## Inspect the plan without a model

From the repository root, run the [design check](check_design.py):

```sh
python3 -I -B docs/v28/check_design.py
python3 -I -B docs/v28/check_design.py --tokenizer "$V27_TOKENIZER"
```

The first command uses only the standard library, the pinned public W
decisions and anonymous permutations. The optional second command
requires the local [original tokenizer](../../scripts/prepare_v27_selectivity_inputs.py)
and the tokenizers package. It verifies the V27 prompt keys, 80 aligned
composed inputs (the union of donor and recipient displays), question
offsets and the exploratory margin-support check. Without that local
file the token check is `NOT_RUN`. No weights, held-out files, network,
new prompts for a model, generation or dispatch. These checks validate
the **design**, not capture hooks or a behavioral improvement.
