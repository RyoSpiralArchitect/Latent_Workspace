# What to change in V27’s readout design

[Four-order findings](README.md) · [corner evidence](CORNERS.json) ·
[current X2 learner](../../../docs/v27/X2_ADDRESS_01.md)

**Keep the X2 learner fixed. Change what a “stable read” means in evaluation.**
Nothing here starts a run or alters a threshold. This is an exposed
original-model failure analysis, not evidence for an FT effect.

## Two checks with different remedies

| Fixed target | If the associated train moves from first to second | Next measurement |
|---|---|---|
| Upper first | Direct Workspace 62 → 38. The other ordinal stays 64 → 64. | Measure which part of the prefix changes the response while both fact rows and the question stay fixed. Count losses and gains. |
| Lower second | Direct Workspace 33 → 34; 28 miss both. | Separately measure persistent mistakes when the platform is moved up, and whether both ordinals on that same platform survive. |
| Upper second and lower first | Direct Workspace 64 → 64 and 61 → 59. | Preserve the originally correct counterpart, not just the repaired word. |
| Link and composed | Correct links do not imply correct composition. | Include bystanders, direct controls and the full outside stratum. Retain alternate spellings, caps and late text. |

For each fixed body and both evaluation routes record the unconstrained
first choice, target mass, F/G, case gap, bare and literal + EOS on both
ordinals. Keep two signed quantities: cue = (h1+h2)/2; preference for
word two = (h2−h1)/2. Their difference in magnitude, cue − |preference|,
is the worse of the two target margins. A positive cue alone can leave
both queries returning the same word. A positive worse margin is still
not an EOS, full-vocabulary or unambiguous-source check.

Evaluate a complete layout square. Score every single-axis edge, the
two diagonals **and** the intersection. For example, A and D agree on
[the first word of platform C](READING.md#s2000000001) but C fails.
For each repair report whether the other slot, the unchanged object and
all formerly correct corners stay correct. Record the coverage of each
component; 0/64 composed Workspace eight-answer passes is a floor for that
intersection, not a reason to discard its partial scores. A learned route
that merely changes capitalization, suppresses explanations or trades a
correct second word for a correct first word does not fix selection.

## Next identification step: split the prefix, not the loss

The [input-only audit](PREFIX_SPLIT.json) and [builder](../../../scripts/v27_station_prefix_split.py)
do not dispatch inference. Example with **unchanged** platform facts
`C: stone, moon` and `B: fish, tree`. Direct platform questions only.
Two bits are relative to the pilot train lines, at either fact order:

| Bits | Train line 1 | Train line 2 | Observation |
|---|---|---|---|
| 00 | 602 → C | 158 → B | already A or B |
| 10 | 158 → C | 602 → B | number-only, missing |
| 01 | 602 → B | 158 → C | destination-only, missing |
| 11 | 158 → B | 602 → C | already C or D |

The off-diagonals **change which service serves which platform**. They
preserve direct answers; do not reuse composed or link labels. At each
fact order and route the four versions have identical token inventories
and lengths, the same direct question, and identical fact rows. Use all
128 direct questions, not the 24 selected failures. Across two fact
orders and two routes this yields 512 squares: 1,024 observed diagonal
keys and **1,024 unobserved** keys (128 per route and site). This is a
design budget, not an authorization. Reuse diagonal data only on exact
original-body and runtime parity. Never count missing predictions as errors.

- Compare 00→01 and 10→11 at fixed number order, orienting by the train
  serving the target platform. If both moves follow printed destinations,
  prioritize platform-to-word selection under prefix changes. This still
  couples service position to the local repeated letter: in the upper
  case a second serving train creates `platform C. / Platform C:`.
  A separate matched boundary/spacing control would be needed to name
  adjacency as the cause.
- Compare 00→10 and 01→11 at fixed destination order. If the outcome
  tracks the digits, counterbalance train-ID context before blaming a
  missing ordinal. Retain an interaction as a mixed result. New acquisition
  confined to off-diagonals would itself confound session with the
  interaction. A clean confirmation needs a separately frozen, fresh
  balanced panel with all corners collected together.
- If direct answers stabilize but composition still fails with correct
  controls, test address binding separately. If the correct word wins
  but the answer continues, test stopping on an independent panel. Never
  force a stop or mask logits in this readout.

## Learner boundary

The [X2 receipt reader](../../../scripts/v27_x2_position_pairs.py) observes
128 joint-reversal pairs at fixed weights within the existing schedule,
not a four-corner intervention. Keep those pairs, the 32 windows per
arm, the original two independent starts, ordinary loss and prior
resource/safety guards. Do not infer a fixed-body ordinal effect by
subtracting two different updates. No layer-specific patch, new loss,
new input to training or preference for a particular slot follows from
these data.

Before any FT, preserve the [existing hold](../../../docs/v27/FT_BRIDGE_01.md).
Independent evaluation, matched original / X2-I / X2-W bodies crossed
with both routes, separate admission, resource checks and update and
fresh-process resume parity remain necessary. No winner, release or
non-regression claim follows from the exposed logs.
