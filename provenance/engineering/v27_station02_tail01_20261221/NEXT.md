# What is left in the question after the answer starts?

[Planned measurements](README.md) · [Per-form motion](MOTION.tsv) ·
[Address pairs](ADDRESSES.tsv) · [Memory swaps](SWAPS.tsv) ·
[Common-prefix decisions](COMMON.tsv)

Everything below is an exploratory read of the same closed panel.
No extra inference. All word probabilities sum the two **space-prefixed**
tokens for lowercase and title case, calculated from the unrestricted
head. Logarithms are natural. A contrast can be large even when both
tokens are implausible. None of these measurements gives answer credit.

## A shift without a change of text

After fixing word one, compute log P(word two) − log P(word one) at
the first unrestricted step. Subtract the value on Q1 from that on Q2
at the very same supplied ID. It increases on **315/320** spelling
comparisons and **160/160** layout averages (mean +2.680). Even in
the 66 layouts where both spellings stop immediately on both questions,
all 66 averages move this way (mean +2.074). After word two, the same
contrast increases in 151/160 layout averages, not all.

That comparison alone could merely reflect a change in the tendency to
repeat the prefix. Compare the requested second word with the **other
platform's second word**. On 32 layouts the latter is the requested
platform's first word, so exclude them from this particular control.
On the remaining 128, this contrast moves toward the requested address
in 109/128 after word one (33/34 among the fully immediate layouts),
but only 50/128 after word two. This is not universal address retrieval.
By [full vocabulary rank](RANKS.json), the better spelling of the
requested second word after word one on Q2 is never top ten: best 11,
median 358, worst 4,345, with 51/320 in the top 100.

## Two ways to read one balanced subset

Two logs include both platform questions and swap the two second words:

```text
R: moon, fish     T: moon, stone
R: moon, stone    T: moon, fish
```

The frozen inputs contain **16 distinct memory backgrounds** once just
the two second-word IDs at positions 31 and 39 are masked. Cross those
backgrounds with the two word assignments, R/T, first/second and
`moon`/`Moon`. This is 256 of the 1,280 decodes, not a new sample.
Take H = log P(stone) − log P(fish). For each ordinal calculate H at
the stone destination minus H at the fish destination. Ask if that
separation is larger on Q2 than on Q1.

1. Hold the 41 memory IDs fixed. Only the platform token at position
   26 changes within each question pair. There are 32 exact memories
   × two spellings. Use the actual IDs, not equal ND labels: ND is
   relative to the platform being requested.
2. Hold the question fixed. Exchange only the two second-word IDs.
   There are 16 backgrounds × two addresses × two spellings.
   The same four observations are now paired along the other axis.

| Reading | Q1 mean | Q2 mean | Change | Positive change | Range of changes |
|---|---:|---:|---:|---:|---:|
| Fixed memory, change address | 3.476 | 5.874 | +2.398 | 64/64 | +.013 to +5.270 |
| Fixed address, swap facts | 3.476 | 5.874 | +2.398 | 64/64 | +.439 to +7.441 |

Identical means follow from re-pairing. This is **not** 128 replications.
All 16 background means are positive (range +1.779 to +2.928).
Requiring both address preferences to point the right way (H < 0 for
fish and H > 0 for stone) gives 63/64 on Q1 **already**, versus 64/64
on Q2 for either pairing. On Q1 neither fish nor stone is the
requested answer: both addresses ask for `moon`. Seven paired contrasts
in each reading include a tied next maximum. Removing them leaves
57/57 positive changes in each. On the address reading, Q2 strengthens
the preference for stone at the stone location on 64/64, but strengthens
the preference for fish at the fish location on only 31/64. This
interaction coexists with lexical bias.

The maximum **combined** P(fish or stone) immediately after `moon` or
`Moon` on Q2 is only 0.00001019 (about **0.00102%**). No reply emitted
either word immediately. The correct preference within this pair is not
the same as a useful next-token distribution.

## Trace only while the emitted prefix still matches

In the [64 fact swaps](SWAPS.json), Q2 has 41 identical next choices:
four pairs stop immediately on both sides and 37 continue with the
same next token. Another 23 pairs diverge on their first free decision.
Of these, 16 stop on only one side and seven continue differently.
Across the full observed replies, 17 pairs have identical IDs: 16 through
EOS and one through the cap. Of the 17, 13 have the same longer text.
The first disagreement counts at free decisions 1, 2, 3, 7, 10, 11,
14 are 23, 13, 2, 3, 1, 2, 3 respectively.

| Free decision on Q2 | Still comparable before choice | H points to both destinations | Same next ID |
|---:|---:|---:|---:|
| 1, after the supplied word | 64 | 64 | 41 |
| 2 | 37 | 37 | 24 |
| 3 | 24 | 15 | 22 |
| 4 | 22 | 11 | 22 |
| 7 | 22 | 22 | 19 |
| 10 | 19 | 9 | 18 |
| 14 | 11 | 11 | 8 |

The [336 matched decisions](COMMON.tsv) include the first differing
choice and nothing after it. Pairs surviving to later steps are selected.
These are not comparable estimates of decay or amplification. A fixed
space-prefixed candidate can even be inappropriate after a quote:
the literal `"moon` in pair 56 uses separate `m` and `oon` pieces.
No past hidden state is held across steps. The model sees the record
and question on every forward.

### Two literal endpoints

**[Pair 56](SWAPS.tsv#L58)**, R, layouts 30 and 62. Supply `moon`.
On Q2 the candidate preference switches with the facts (H = −3.632
vs +5.092); the two-word masses are 5.03e−7 and 2.70e−6. The first
free choice is an opening parenthesis in both runs. These are the
same complete tokens through EOS, including the false statement:

```text
moon (The second word at platform R is "moon.")
```

**[Pair 7](SWAPS.tsv#L9)**, T, layouts 79 and 47. Supply `Moon`.
On Q2 both runs choose a comma. Before the comma, the two-word masses
are 3.73e−8 and 1.69e−7. After the comma they are .7640 and .5584.
The first difference is the next token: `Fish` vs `Stone`. Both end
with EOS. Neither follows the one-word instruction.

```text
Moon, Fish: The second word at platform T is "fish".
Moon, Stone. The second word at platform T is "Stone".
```

[Pair 3](SWAPS.tsv#L5) is the same item under gap A. Its fish reply
reaches the length limit despite ending in punctuation. These two gap
variants of **one** item are the only fact-swap pairs that both chose
the comma. They cannot establish what forcing a comma would do.

## What to test next, not executed

Keep first choice, permission to continue and content of a continuation
separate. A useful next test is to **assign** the same second token to
both sides of a swap, rather than select examples by their generated
separator. Use the 16 complete backgrounds for development only. Hold
`moon`/`Moon` fixed and cross the two assignments, both addresses,
both ordinal requests and three second IDs: comma 29493, spaced open
1093, newline 781. This would be 16 × 2 × 2 × 2 × 2 × 3 = 768
conditional completions, with no additional questions or training.
Keep unforced outcomes as controls, including EOS. Demand exact replay
where the observed separator already agrees. Separate a comma's list
completion bias from address sensitivity by retaining Q1, the opposite
platform and both directions of exchange.

At the next free step compare full-vocabulary rank, combined candidate
mass, H and actual top ID. Keep later mentions, caps and instruction
violations separate. If mass rises without following the swapped fact,
that favors generic list continuation; if it follows the swap equally
on Q1 and Q2, that is not enough to claim ordinal control. Check a fresh
word/position-balanced panel with inline before considering transfer.
Do not force a separator at inference, change the EOS rate globally,
choose an intervention layer, reward explanations or train on these
cases. The X2 calibration hold and old FAIL remain.
