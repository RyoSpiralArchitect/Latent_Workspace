# When does X2 actually present an incompatible answer?

**Frozen input arithmetic, not an FT outcome or replacement schedule.**
[Recompute](../../../scripts/v27_x2_exposure.py) · [exact tables](TIME_AUDIT.json)
· [original material](../v27_ft_address02_20261218/DESIGN.md).

An eight-row trailer is two subjects × one edit (before/after) × two
presentations. Each update therefore confronts the same weights with
different queries on the same record and different records for the same
query. But the two link assignments, the two locker-tag assignments and
the two requested ordinals **do not** meet in that update. All three
contrasts are guaranteed over the bank; none is guaranteed at a fixed
parameter state by that fact alone.

| Twin, other fields fixed | Pairs | Frozen gap in updates | Time-only illustration: mean (range) |
|---|---:|---:|---:|
| Queried cargo |128|0|0|
| One edited field (64 changed, 64 stable answers) |128|0|0|
| Presentation (both line pairs reversed together) |128|0|0|
| Link sentences: cargo → locker |128|16|9 (4–16)|
| Locker tags on fact rows |128|8|9 (4–16)|
| First vs second, identical facts on the reference side |64|4|10 (4–16)|

A gap is the difference of the two update indices. There are no such
ordinal twins on the edited side. The pairs and fields reuse rows; this is
not a sample of 640 independent trials.

## Probe a shortcut, without pretending it was learned

Give a lookup table the chosen input projection and a coarse clock:
integer division of the zero-based update index by a chosen bin length.
In each class always predict its majority lower-case answer. Sum the maxima.
These are **in-sample ceilings out of 256**, not measured accuracy or a
simulation of the optimizer. A clock is not fed to the model; the extra
index makes explicit which contradictions depend on tying a rule across
different parameter states. Moving bin boundaries could change the result.

| Visible except... | Per step | 8-step bins | 16-step bins | All 32 |
|---|---:|---:|---:|---:|
| Frozen: cargo name in question |128|128|128|128|
| Frozen: link sentences |256|256|256|128|
| Frozen: tags in facts |256|256|128|128|
| Frozen: requested ordinal |256|192|192|192|
| Frozen: unordered native tokens (I or W) |256|256|128|128|
| Illustration: link sentences |256|224|160|128|
| Illustration: tags in facts |256|224|160|128|
| Illustration: requested ordinal |256|224|224|192|
| Illustration: unordered native tokens (I or W) |256|192|128|128|

One step has coefficient 1/N_C per X token, using that step's **old**
CE target count. For the archived ledger, 16/N_C ranges from 1.60%
to 3.12%, averaging 2.53%. These are ratios of nominal loss weights,
not norms, learning rates or fractions of parameter changes. Replacing
row counts in the majority rule with per-word coefficients 1/N_C gives
frozen 32-step ceilings 55.39% without links, 55.78% without fact tags
and 77.23% without ordinal. Equal counts alone do not guarantee equal
pressure. Both training routes would see the **same** coefficients.

## How much can order help without breaking the eight-row unit?

Each of four clusters has one fixed position in every four-step block.
The three binary axes form a cube, one vertex per block. For a single
cluster we can check all 8! placements. Mean lag per axis uses its four
edges (each replicated for rows under the same material rule). Minimum
sum of the three axis means is 28 updates; at that minimum the largest
axis mean cannot be below 16. Minimizing the largest mean instead gives
10/10/10 but some matched pair must then be at least 20 updates apart.
This is a statement about this particular schedule constraint.

To vary which axis is slow across clusters, keep the group intact, the
cluster order fixed, and permute only the three block bits independently
in each cluster (6⁴ = 1,296 possibilities). This preserves the maximum
lag of 16 and sum of means of 28. Minimize the largest cluster-averaged
axis gap (10, 162 ties), then maximize the smallest (9, 72 ties). Break
ties by fewer moved groups, shorter mean link distance, then lexicographic
order of the mappings. Fourteen trailers would change their time index.
No cue, model outcome or loss entered the choice. It is an illustrative
bound, not a new bank, an executable permutation or a training selection.

**Decision:** retain the registered X2 order. The illustration helps the
link-only shortcut at 16-step resolution but weakens the ordinal witness
and changes the match to legacy batch sizes. A schedule change would
need a separate sealed proposal. Read passive same-window measures only
for subject, edit, and joint presentation. Use fixed-body evaluation for
a link-only or ordinal-only assertion. The common-world comparisons in
[Station](STATION.md) ask the same weights to resolve both sides;
no evidence here shows the learner actually exploits any clock.
