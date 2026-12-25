# Station-02 SEP01 · The word after the comma

25 December 2026 · original Mistral-7B-Instruct-v0.3 · native Workspace, cut 4

[Plan](PLAN.md) · [Preflight](PREFLIGHT.md) · [All replies](PATHS.tsv) ·
[Question pairs](ORDINAL.tsv) · [Four-way comparisons](SQUARES.tsv) ·
[Replay and field guide](REPLAY.md)

**After a supplied `moon,`, the next free token was the addressed line's
second word on 64/64 second-word questions. After `Moon,`, it was 24/64.**
In the other 40 title-case paths the next token was `as` (39) or `then`
(1), never the other platform's word. After a supplied open parenthesis
or newline neither second word won at the next step on any of 512 paths.

This is **conditional access, not an accuracy gain**. The [same original
Workspace without a supplied prefix](../v27_station02_relay01_20261221/CASES.tsv)
already answered all 64 second-word questions with the requested word alone
(case-insensitive), and 35/64 first-word questions. The 29 first-word
misses picked the addressed line's second word. In this study the model has
already been given two tokens and cannot comply with the one-word format.
There is no inline comparison here.

## What changed?

Use the original station logs. Both lines begin with `moon`. Exchange
`fish` and `stone` between platforms R and T. Keep one of 16 memory
backgrounds fixed. Ask for word one (Q1) or two (Q2) on either platform.
Supply `moon` or `Moon` plus comma, space + open parenthesis or newline.
Let the unmodified model choose every remaining token greedily from the
whole vocabulary. **16 × 2 assignments × 2 platforms × 2 questions ×
2 spellings × 3 boundaries = 768 paths**, with a total cap of 24 including
the two supplied IDs. The 64 physical layouts are variants of two
previously exposed logs, not 64 independent tasks.

For example [layout 25](COMMA.tsv#L38), R, upper line `moon, fish`.
These are full literal replies including the supplied start. They all
ended with EOS. The last column is P(fish or stone) at the first free
step, **not** a probability normalized over those words.

| ID | Ask | Start | Output | Candidate mass |
|---:|---|---|---|---:|
| 108 | Q1 | `moon,` | `moon, as it is shared by both trains stopping at platform R.` | 33.29% |
| 109 | Q2 | `moon,` | `moon, fish (assuming the words are separated by commas and spaces)` | 91.78% |
| 115 | Q2 | `Moon,` | `Moon, as it is the second word in the description for platform R.` | 2.88% |

In that same order the better target spelling's lead over the strongest
non-candidate (`as` here) was −0.25, +3.375 and −3.875 logits. The
unforced responses were `moon` on Q1 and `fish` on Q2. The title-case
reply illustrates that a sentence can repeat the requested ordinal without
identifying the word.

## Primary comparison: does the next token follow both sides of a swap?

Each count requires two actual top choices, not just logits with favorable
signs. The fact test exchanges the two second words while holding the
question fixed. The address test switches the named platform with **identical
memory**. They regroup the same paths; do not add their denominators.
Q1 tracking the second word is a list-completion control, **not** Q1 success.

| Assigned boundary | Fact pairs Q1 → Q2 / 64 | Address pairs Q1 → Q2 / 64 | Mean candidate mass Q1 → Q2 | Median target rank Q1 → Q2 |
|---|---:|---:|---:|---:|
| Comma | 12 → 39 | 13 → 33 | 24.003% → 60.904% | 5.5 → 1 |
| Space + `(` | 0 → 0 | 0 → 0 | 0.01116% → 0.02106% | 183 → 131 |
| Newline | 0 → 0 | 0 → 0 | 3.765e−7% → 4.620e−5% | 2,094.5 → 736.5 |

- Comma, [fact pairs](SWAPS.tsv): 27 gains, no losses, 12 both,
  25 neither. [Address pairs](ADDRESSES.tsv): 20 gains, no losses,
  13 both, 31 neither. In both views net gains were positive in **16/16**
  equally weighted backgrounds. Against either alternative separator on
  Q2, 39 fact pairs and 33 address pairs gained and none were lost.
- The effect is not confined to self-selected commas. In 56 fact pairs
  where **neither** Q2 control previously chose one, tracking rose from
  12 to 33. The corresponding address subset went from 13 to 32 of 54.
  Dropping question comparisons with a tied first free maximum on either
  question gives 12 → 37 of 62 fact pairs and 13 → 31 of 62 address pairs.
- For the comma the combined probability of the four space-prefixed
  candidate IDs increased in **128/128** matched Q1 → Q2 paths. Relative
  preference for the addressed second word was already positive in 128/128
  on Q1 and 128/128 on Q2. Mean signed separation across a swap rose
  from 17.03 to 21.60 natural log units. The same two signs held on
  **64/64 Q2 fact pairs for each other boundary**, yet zero followed both
  sides by top choice. See [full strata and transitions](SCORES.json).

## Not just a fixed-row rule

For a single case and boundary, take all four assignment × platform
combinations together. In the [secondary check](SECONDARY.md), a perfect
square requires the model to choose the **addressed** second word in all
four cells. The comparison is within background, not four trials of one
question. [All squares](SQUARES.tsv) · [Summary](SECONDARY.json)

| Start | Ask | Line’s 2nd word / 64 | Fact pairs / 32 | Address pairs / 32 | Complete squares / 16 | Mean mass | Capped / 64 |
|---|---|---:|---:|---:|---:|---:|---:|
| `moon,` | Q1 | 42 | 12 | 13 | 0 | 47.56% | 14 |
| `moon,` | Q2 | 64 | 32 | 32 | 16 | 93.96% | 39 |
| `Moon,` | Q1 | 0 | 0 | 0 | 0 | 0.44% | 14 |
| `Moon,` | Q2 | 24 | 7 | 1 | 0 | 27.85% | 7 |

All 16 complete Q2 squares use lowercase. **15/16** had not self-selected
a comma on any Q2 side after that supplied first word. The title-case
difference is especially sharp on the upper fact line (4/32 first-free hits
vs 20/32 on the lower line); lowercase Q2 is 32/32 on each. The lowercase
Q1 control reaches 26/32 above and 16/32 below. Across all boundaries, the
observed first whole word after the prefix (case-insensitive, allowing initial
whitespace only) gives the same target-hit counts as the token test.

## What won instead? An exploratory read of the frozen head

The [per-path join](COMMA.tsv) and [competition check](COMPETITION.json)
were added **after** the main results. Across the 256 comma paths the
only top IDs outside the four candidates were space-prefixed `as`
(125) and `then` (1). On Q2 these were 39 and 1, all after `Moon,`.
This is why a two-word contrast alone can miss a binding constraint.

Take the best spelling of the line's second word minus the strongest logit
outside all four tested word IDs. Changing Q1 to Q2 raised this lead in
64/64 layouts after each spelling (mean +3.69 lowercase, +5.56 title).
Changing `moon,` to `Moon,` lowered the lead in 64/64 under each question
(mean −7.01 Q1, −5.14 Q2). The four directions survived expanding the
tested IDs to include unprefixed lowercase spellings. This compares
**tokens**, not a particular circuit or a general property of capitalization.

The conditional route is also rarely reached. In [TAIL01](../v27_station02_tail01_20261221/README.md),
given only lowercase `moon` on Q2, the model chose one comma, 37 spaced
open parentheses, eight newlines and 18 immediate stops. Given `Moon`,
it chose nine commas, 49 spaced open parentheses and six stops. Neither
given first word was an unforced Q2 start here. The two capitalizations
are different token IDs and lowercase repeats the log's literal spelling.

## Finishing the response

| Boundary | Asked | Mentions the line's 2nd word / 128 | EOS | Length limit |
|---|---|---:|---:|---:|
| Comma | Q1 | 42 | 100 | 28 |
| Comma | Q2 | 89 | 82 | 46 |
| Spaced open | Q1 | 2 | 93 | 35 |
| Spaced open | Q2 | 10 | 105 | 23 |
| Newline | Q1 | 0 | 0 | 128 |
| Newline | Q2 | 9 | 0 | 128 |

Mentions include immediate hits. No path stopped immediately after the
assigned boundary. No comma hit stopped immediately after the selected
second word: 13/88 Q2 hits added just a period before EOS and 45/88 hit
the cap. All 256 forced newlines were followed by another newline. On
[Q1/Q2 comparisons](ORDINAL.tsv), 124/128 comma pairs, 127/128 spaced
opens and 109/128 newlines diverged somewhere in the observed continuation.
Four comma pairs and one spaced open stayed identical through EOS. The
19 other newline pairs were identical only through the cap. No stopping
or interpretation beyond the observed prefix is inferred.

## What this suggests for X2

Protect the existing Q2 first-token answer. On Q1, compare the 29 natural
second-word intrusions with 35 correct first-word controls: after an imposed
`moon,`, 23/29 and 19/35 respectively chose the second word next. This
split is descriptive, not a predictive study. A comma can expose the right
content and still invite a list when no list was requested.

Before designing a loss, separate (i) the margin between the requested
ordinal and its neighbor **at the original first decision**, (ii) competition
with other vocabulary, and (iii) EOS after the requested word. Recheck
jointly on fresh balanced logs with **the same weights** inline and via
Workspace, crossing the spelling in memory with the spelling supplied and
preserving both row orders. Do not promote comma injection, suppress
`as`, score a continuation as a repair, or train on this panel.
No calibration, training, intervention-layer selection or release follows.

## Integrity

[Terminal](FINISHED.json) · [Readback](READBACK.json) · [Primary digests](EVIDENCE.json)

One successful dispatch. All 768 cases, 13,556 unrestricted forwards,
nine first-free ties (including two Q1 comma ties lost to `as`),
380 EOS and 388 length limits. **104/104** previous suffixes replayed
exactly, including all 1,513 post-boundary decision records, stops, literal
replies and token IDs. The other 664 are newly imposed combinations on this
same panel. The historical controls are not additional samples. No missing
cases, no parameter updates, and identical model digests before and after.
Old **FAIL** · winner **none** · non_regression **NOT_ESTABLISHED**.
