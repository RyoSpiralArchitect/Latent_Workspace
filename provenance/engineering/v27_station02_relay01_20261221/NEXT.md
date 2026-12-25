# After the first token · what is still in the question?

[Results](README.md) · [Exact tail pairs](TAILS.tsv) · [Denominators](CONTEXT.json) ·
[Layer paths](PATHS.json) · [X2 design](../../../docs/v27/X2_ADDRESS_01.md)

The following comparisons were added **after** observation. They use
only existing recipient continuations. They neither force missing
prefixes nor measure internal state persistence across decode steps.

## Same first token, different requested ordinal

Take [block 15](READING.md), record A, platform R: `moon, fish`.
The model sees exactly the same record. The questions differ in one
token, first vs second. Compare continuations only after **the identical
emitted token ID**. The state exchange was removed before the next step.
These four first IDs were observed; the off-diagonal ones resulted from
interventions, not ordinary answers.

| First ID | Asked first: actual reply | Asked second: actual reply | P(EOS next), first → second |
|---|---|---|---|
| 12143 | `moon` | `moon (The second word at platform R is "moon.")` | .9901 → .1888 |
| 8774 | `fish` | `fish` | .9991 → .9996 |

The explanation is **incorrect**. This is not a successful self-correction.
The diagnostic point is that choosing the same initial ID did not determine
the answer's form. The original question was still in the input. No cache
survives from the pulse. The `moon` pair uses tail refs 2340 and 2365;
the `fish` pair uses 2348 and 2341. Titlecase `Fish` is a separate
match, not silently counted as the same first ID.

## Three denominators

1. **12,480 decisions.** 12,427 reached EOS and 53 reached the 24-token
   cap. The 53 are 38 ask_rest and 15 ask_end events, all on second
   requests starting with word one. No cap occurred in the planned gap
   repair comparisons. Repeated use of the same continuation is not
   extra evidence.
2. **625 distinct (recipient, first ID) continuations.** Each was run
   once. The 53 cap events resolve to 16 distinct continuations of 14
   recipient prompts. For second requests starting with word one, 47/97
   stopped immediately, 34 added text before EOS, 16 hit the cap.
   For first requests starting with word two, 195/199 stopped immediately
   and four appended a period. This comparison alone mixes layouts.
3. **91 of 160 block × gap layouts with both words matched**. For each
   printed word require at least one identical first ID observed on both
   questions at this layout. This gives 97 word-one and 110 word-two
   ID matches in the intersection. For each word average matched forms
   within layout, then weight layouts equally. Stop categories agreed
   across matched forms within each layout. The other 69 layouts have
   no shared word-one ID. They remain missing, including **all 20 index
   B layouts**: the second request chose word two in all 780 conditions.
   Thus the contrast below does not explain what B would do if forced to
   emit word one on the second request.

| Printed word emitted | P(EOS next), asked first | P(EOS next), asked second | Exact endings on the two requests |
|---|---:|---:|---|
| One | .982 | .499 | 43 both stop; 34 stop vs more text then EOS; 14 stop vs cap |
| Two | .956 | .973 | 89 both stop; two both append a period |

The 48 extensions for word one are not uniform: 41/60 layouts with
`moon`, 7/19 with `fish`, 0/12 with `stone`; 44/66 when word one also
occurs on the other platform, 4/25 when unique. These are overlapping
counts from eight logs, conditional on observed IDs. This cannot isolate
spelling, duplication, position, correctness, or a model's awareness of an error.

## Next discriminating comparison, not executed here

- **Complete the missing square first.** At fixed memory, vary only
  the ordinal and condition the clean model on each printed first token,
  in both spellings. Cross A and B and both printed positions. The first
  measurement is the next-step EOS, period, newline and open-parenthesis
  probabilities and unrestricted continuation. Keep naturally observed
  prefixes as exact reproduction checks. Mark forced prefixes separately;
  never count forced completions as answers or repairs.
- **Separate lexical and address effects.** On a fresh frozen panel rotate
  the same words between slots, balance first-word repetition on the other
  platform against unique forms, preserve ND and both gap layouts and
  include inline on the same weights. Does extension track the word,
  ordinal mismatch, repetition or their interaction? Use complete matched
  squares as units, not the number of forwards. Retain ties and caps.
- **For X2**, compare the two-query response and shared preference, actual
  paired bare answers, literal form, and collateral losses when the same
  record moves. If an ordinal effect is present but both queries emit the
  same word, check the shared preference before adding another cue loss.
  If the token is right and the answer still runs on, measure stopping
  separately. Do not use a layer chosen on these failures as an objective,
  reward a fixed word, increase EOS globally or train on these logs.

The original comparison design, held-out separation, single candidate and
calibration hold stay in force. Old FAIL · winner: none · non_regression:
NOT_ESTABLISHED.
