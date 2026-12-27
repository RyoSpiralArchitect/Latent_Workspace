# X2-FT03 · when a moving logit is not a robust answer

[Run and custody](README.md) · [Frozen interpretation](../../../docs/v27/X2_FT_01.md) ·
[X2 bank](../v27_ft_address02_20261218/X.jsonl) · [Per-row observations](CELLS.json.gz) ·
[Summary](PASSIVE.json) · [Paired tables](PAIRED_DIAGNOSTICS.json)

Both paths shifted preference toward the edited word in **64/64** layouts.
But the edited question was right on both versions of the record in only
50/64 layouts for I and 39/64 for W. The largest descriptive difference
appears when the wrong word fits *two different mistakes*. This is a reason
to test address and ordinal separately, not to assume which field was read.

## What was observed

The [witness](../../../scripts/v27_x2_witness.py) stored the full-vocabulary
first ID and the EOS choice after the **supplied correct word**. Each of 32
windows contains two questions (edited cargo and unchanged cargo), before
and after one edit, in two line orders. All eight use the same pre-update
weights within an arm. Across windows both the weights and examples change.
I uses inline and W uses Workspace for these rows. Their difference here
mixes teaching history and current read path. These are not held-out replies
or measurements of the step-32 bodies.

| Event | n | I | W | Both | I only | W only | Neither |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Correct first word, either case | 256 | 235 | 205 | 195 | 40 | 10 | 11 |
| Lowercase correct + forced-context EOS | 256 | 217 | 191 | 179 | 38 | 12 | 27 |
| Edited cargo right before and after | 64 | 50 | 39 | 35 | 15 | 4 | 10 |
| Stable cargo right before and after | 64 | 58 | 49 | 47 | 11 | 2 | 4 |
| All four first words, one layout | 64 | 49 | 32 | 28 | 21 | 4 | 11 |
| All four lowercase + forced-context EOS | 64 | 45 | 28 | 25 | 20 | 3 | 16 |
| All eight first words, both layouts | 32 | 20 | 11 | 10 | 10 | 1 | 11 |
| All eight lowercase + forced-context EOS | 32 | 18 | 10 | 9 | 9 | 1 | 13 |

EOS won 256/256 after the gold word on each side. That does not measure
stopping after an actual generated token. Of ten W-only first-word hits,
eight were edited questions and two stable; the 40 I-only hits split 25/15.
The four recurring identifier sets scored 62/54/57/62 (I) versus
55/47/44/59 (W), each out of 64. Nested views are not independent trials.

## What moved and what broke

Use log-summed lower/title scores to form new minus old. Take its change
across the two records on the edited question and separately on the stable
question. The latter is the bystander movement. Neither is an optimizer delta.

| Across 64 layouts | I | W |
| --- | ---: | ---: |
| Mean edited / bystander movement | +22.01 / −0.35 | +16.72 / +2.77 |
| Edited movement greater than bystander | 64 | 63 |
| Edited first word right, before / after | 60 / 54 | 51 / 46 |
| Stable first word right, before / after | 60 / 61 | 53 / 55 |
| Stable right → wrong / wrong → right | 2 / 3 | 4 / 6 |
| Stable right → new edited word | 1 | 3 |
| Four correct in layout 0 / 1 (each of 32) | 23 / 26 | 16 / 16 |

The [word NLL decomposition](../../../src/latent_workspace/palette_cost.py)
separates case, choice against the other slot, remaining directions and
outside-palette cost. Means over 256 rows in that order were
0.2629 + 0.3383 + 0.0111 + 0.0048 ≈ 0.6171 for I and
0.1940 + 0.5826 + 0.0550 + 0.0108 ≈ 0.8424 for W.
W paid less for case, more for choosing the direction. Lower case cost
does not compensate for selecting the wrong word.

## Reversing line order

Each pair keeps the same question, edit side, target and ordinal. Both
cargo links and locker facts reverse at once, so the responsible line
cannot be identified here. N is the other slot of the requested locker;
O here is the requested slot of the other locker. A collision means N and
O contain the same wrong direction. T is the target and D the diagonal.
Each of N=O alone, N=O plus T=D, T=D alone and four distinct values occurs
64 times among the 256 exposures.

| First word by order pair | Pairs | I: both / one / neither | W: both / one / neither |
| --- | ---: | ---: | ---: |
| N=O | 64 | 54 / 7 / 3 | 33 / 26 / 5 |
| N≠O | 64 | 57 / 6 / 1 | 51 / 11 / 2 |
| Total | 128 | 111 / 13 / 4 | 84 / 37 / 7 |

[Pair check](test_paired_readout.py). Both arms survived both orders on
80 pairs; I alone on 31, W alone on four, and neither on 13. Of 21 I errors,
7 matched N only, 1 O only and 13 both. Of 51 W errors the split was
11 / 4 / 36. Thus 23 of the 30 extra errors are the **net** difference
on ambiguous rows. The [curriculum](../../../docs/v27/X2_ADDRESS_01.md)
couples repetition, edit direction and exposure time: this does not
estimate a causal repetition penalty.

| Cargo line / locker line | First ordinal I / W | Second ordinal I / W |
| --- | ---: | ---: |
| 1 / 1 | 32 / 32 | 28 / 25 |
| 1 / 2 | 30 / 24 | 28 / 21 |
| 2 / 1 | 29 / 24 | 28 / 28 |
| 2 / 2 | 31 / 28 | 29 / 23 |

Each entry counts first-word hits out of 32 per arm. W was nearly flat
by cargo line (102 vs 103 of 128), but not by fact line (109 vs 96)
or requested ordinal (108 vs 97). I gave 118 vs 117, 117 vs 118 and
122 vs 113 respectively. The three W misses in windows 12–14 all put
the requested cargo second; that local pattern does not generalize to
the aggregate.

## All four strict crossovers among 128 pairs

One arm alone was right in each order and the correct arm switched. These
are **not** the four W-only order-robust pairs above. The questions, record
lines and first-ID winners below are literal, not decoded continuations.

**Window 7 · x/cross/06/010 and x/cross/06/110**

For cargo 524, give the second direction listed for its locker.

| Layout | Link 1 | Link 2 | Fact 1 | Fact 2 | Target | I | W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Cargo 524 uses locker 935. | Cargo 525 uses locker 934. | Locker 935: north, south. | Locker 934: south, north. | south | north | south |
| 1 | Cargo 525 uses locker 934. | Cargo 524 uses locker 935. | Locker 934: south, north. | Locker 935: north, south. | south | south | north |

**Window 9 · x/cross/08/011 and x/cross/08/111**

What is the first direction in the locker used by cargo 521?

| Layout | Link 1 | Link 2 | Fact 1 | Fact 2 | Target | I | W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Cargo 520 uses locker 930. | Cargo 521 uses locker 931. | Locker 931: south, north. | Locker 930: north, south. | south | north | south |
| 1 | Cargo 521 uses locker 931. | Cargo 520 uses locker 930. | Locker 930: north, south. | Locker 931: south, north. | south | south | north |

**Window 11 · x/cross/10/010 and x/cross/10/110**

For cargo 524, give the first direction listed for its locker.

| Layout | Link 1 | Link 2 | Fact 1 | Fact 2 | Target | I | W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Cargo 524 uses locker 935. | Cargo 525 uses locker 934. | Locker 934: west, east. | Locker 935: south, north. | south | south | west |
| 1 | Cargo 525 uses locker 934. | Cargo 524 uses locker 935. | Locker 935: south, north. | Locker 934: west, east. | south | north | south |

**Window 19 · x/cross/18/001 and x/cross/18/101**

For cargo 525, give the first direction listed for its locker.

| Layout | Link 1 | Link 2 | Fact 1 | Fact 2 | Target | I | W |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | Cargo 524 uses locker 934. | Cargo 525 uses locker 935. | Locker 935: north, east. | Locker 934: south, north. | north | north | east |
| 1 | Cargo 525 uses locker 935. | Cargo 524 uses locker 934. | Locker 934: south, north. | Locker 935: north, east. | north | east | north |

Window 11 makes the alternatives distinguishable: W's `west` in layout 0
matches only the other locker at the requested ordinal. I's `north` in
layout 1 matches only the adjacent slot. Window 19 instead shows the same
wrong neighbor (`east`) on opposite arms.

A contrasting shared failure is `x/cross/06/011`. The question was
“For cargo 525, give the second direction listed for its locker.”
In window 7 layout 0, the other locker (935) changed from `north, east`
to `north, south`. Locker 934 stayed `south, north`. Both I and W went
from the correct `north` to `south`. That word now fits both wrong
addresses, so the first token alone cannot identify its source.

## Time is not a controlled intervention

| Windows | Rows | First I / W | Lowercase + forced-context EOS I / W |
| --- | ---: | ---: | ---: |
| 1–8 | 64 | 55 / 49 | 38 / 35 |
| 9–16 | 64 | 57 / 44 | 56 / 44 |
| 17–24 | 64 | 60 / 54 | 60 / 54 |
| 25–32 | 64 | 63 / 58 | 63 / 58 |

- In window 9, I went from 3/4 to 4/4 across orders, W from 4/4 to
  0/4. All four W misses matched the second direction instead of the
  requested first; three also matched the other locker. In window 10,
  layout 1 asked for the second direction and W gave the first on
  three of four (I correct 3/4). A blanket preference for slot two
  would not explain both.
- I/W first hits were 24/21 of 24 in windows 12–14. In window 18 W
  scored 6/8 against I's 5/8, yet neither arm got both ends of the edit
  correct in either layout. W preserved both stable pairs; I preserved one.
- Windows 20–22 were perfect on both streams, but 20–27 gave 64/64
  versus 56/64. Window 32 alone was W-only on all eight (I 7/8).
  That forward preceded the final update.

## Fixed development rows: original versus step 32

[Paired computation](paired_readout.py) · [Raw receipts](TRAINING_RECEIPTS.json.gz)
· [Bucket means](TRAINING_REPLAY.json)

Both starts matched. Means weight positions; lower/higher counts compare
each row with its own start. There were no unchanged rows.

| Measure | Rows / positions | Original | I | W | Lower I / W | Higher I / W |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Supervised token NLL | 40 / 4,694 | 1.267038 | 1.091025 | 1.092842 | 40 / 40 | 0 / 0 |
| BoolQ teacher-to-student KL | 128 / 256 | 0.579385 | 0.100756 | 0.104813 | 46 / 43 | 82 / 85 |
| SQuAD teacher-to-student KL | 128 / 734 | 0.319581 | 0.095720 | 0.101293 | 113 / 112 | 15 / 16 |

BoolQ is the warning against reading only the average. The median change
in per-position KL per row was **+0.00209 / +0.00226**. The aggregate
fell despite most rows moving farther from the teacher. Neither this KL
nor lower gold-token NLL establishes accuracy, preservation or generality.

## Next discriminating comparison, not run

Follow the [frozen Booth plan](../../../docs/v27/X2_FT_01.md) in a separate
readout. Use I and W on **both** inference paths (20,480 new replies in
total); reuse the [original](../v27_booth01_original_20261226/README.md)
only under byte-compatible conditions. Compare W−I, W−original and
I−original at each fixed path, then the W−I interaction across paths.
No matched no-X fit exists to measure the effect of adding X itself.

- Report composed joint bare on 256 units per path together with 128
  paired assignment exchanges. For each repair or loss keep both edited
  targets, all six unchanged answers and the opposite eight. Keep the
  original 34/256 and 9/128 controls fixed and report coverage separately.
- Separate link and fact placement across all four layouts. For each of
  1,024 ordinal pairs, check whether one word is repaired without losing
  the other. Retain the lookup and direct controls, both vocabularies,
  off-pair choices, observed spelling, actual stopping and missingness.
- A more responsive edit margin without robust answers is insufficient.
  A gain solely from stopping is not address repair. A complementary
  pattern could motivate testing a shared reader later; hindsight
  selection of the correct route is not such a reader.

Old expression gate **FAIL** · winner: **none** · non_regression:
**NOT_ESTABLISHED**.
