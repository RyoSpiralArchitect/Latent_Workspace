# Station-02 TAIL01 · What happens after the first token?

21 December 2026 · Mistral-7B-Instruct-v0.3, original weights · native Workspace, cut 4.

[Plan](PLAN.md) · [640 paired replies](PAIRS.tsv) · [168 continuations](CONTINUATIONS.tsv) ·
[Matched swaps and next test](NEXT.md) · [Field guide and replay](REPLAY.md)

**With the first printed word supplied, changing “first?” to “second?”
made the model continue in 168 of 320 comparisons. With the second
printed word supplied, switching the request in the opposite direction
never produced more than a period.** The question still matters after
the first token. Continuing is neither a general response to a wrong
prefix nor evidence that the model corrects itself.

## Hold the start still

The [previous run](../v27_station02_relay01_20261221/NEXT.md) could match
the same initial token on both questions for both words in only 91 of
160 layouts. Here all 160 have the same complete design. A layout is a
particular record, arrangement, platform and blank-line position.
For each, ask for the first (Q1) or second (Q2) word. Append exactly
one token after `[/INST]`: either printed word, lowercase or title case.
Then let the model select every subsequent token freely, greedily, up
to 24 tokens **including** the supplied one. Each pair changes only
the ordinal token in the question. No state exchange or KV cache.

For example, [layout 31](PAIRS.tsv#L126), B, platform R, `moon, fish`.
The entries below include the supplied prefix. All eight end with EOS.

| Supplied | Asked first | Asked second | P(immediate EOS), Q1 → Q2 |
|---|---|---|---:|
| `moon` | `moon` | `moon (The second word at platform R is "moon.")` | .9666 → .0565 |
| `Moon` | `Moon` | `Moon (since the first word at platform R is "moon")` | .9378 → .0513 |
| `fish` | `fish` | `fish` | .9991 → .9996 |
| `Fish` | `Fish` | `Fish` | .9645 → .9619 |

Here the natural initial token was `fish` on **both** questions. Even
when the supplied word is wrong for Q1, the reply can end immediately.
On Q2 after `moon` the continuation explicitly restates a false answer.

## Complete, conditional outcomes

| Supplied | Asked | Immediate EOS | Period then EOS | More then EOS | Capped | Mean P(EOS next) |
|---|---|---:|---:|---:|---:|---:|
| Word 1 | First | 320 | 0 | 0 | 0 | .96345 |
| Word 1 | Second | 152 | 0 | 124 | 44 | .47794 |
| Word 2 | First | 316 | 4 | 0 | 0 | .95881 |
| Word 2 | Second | 318 | 2 | 0 | 0 | .97239 |

One vote per layout: average the spellings, then average layouts.
The mean Q2 minus Q1 change was −48.55 percentage points after word
one (137 down, 23 up) and +1.36 points after word two (36 down, 124
up). The difference of those changes was −49.91 points (159 down, one
up). With word two, only two texts changed, both `Tree.` → `Tree`;
two others kept the period. With word one, all 168 changes were
extensions. Length caps are censored, not inferred stops.

**Natural starts are a control, not another 1,280 answers.** Of the
320 naturally chosen prefixes in RELAY01, 90/160 Q1 starts and 0/160
Q2 starts were word one. All natural continuations ended immediately
or after a period. The 168 extensions use 50 starts previously reached
only through an intervention and 118 previously unobserved starts.
None is an observed long reply under ordinary greedy answering. The
first-word choice itself is outside this experiment.

## Filling the 69 missing layouts

For word one supplied, Q1 always ends immediately. Counts below are
for Q2. “Any” and “both” count **layouts**, the next column counts
**spelling-specific completions**, not independent observations.

| Layouts | Any extension | Both cases | Extensions / completions | Ended after more / capped | Mean P(EOS), Q1 → Q2 |
|---|---:|---:|---:|---:|---:|
| Newly comparable 69 | 37 | 26 | 63 / 138 | 44 / 19 | .954 → .509 |
| Previously comparable 91 | 57 | 48 | 105 / 182 | 80 / 25 | .971 → .454 |
| All 160 | 94 | 74 | 168 / 320 | 124 / 44 | .963 → .478 |
| Selected lower A, 20 | 13 | 13 | 26 / 40 | 12 / 14 | .971 → .391 |
| Selected lower B, 20 | 13 | 13 | 26 / 40 | 11 / 15 | .934 → .343 |

The last two rows are subsets, not additional data. All 20 selected B
layouts were in the 69. The original 91 on **only the shared forms**
(97 matches on word one, 110 on word two) reproduce the earlier
48/91 extensions on word one and P(EOS) .982 → .499. Adding the missing
spellings changes the denominator, not the old evidence.

### How the same starts differ

- The original lower-first losses were chosen because a blank line
  moved from between the trains (A) to before the platform facts (B)
  and the first answer changed from right to wrong. After fixing word
  one, **the very same 13 blocks continue and seven stop** in both A
  and B on Q2, in both spellings. Still, 20/40 exact texts change,
  six first free tokens change and seven switch between a longer EOS
  and a length cap. There are no additional natural long replies here.
- Across **all 80 A/B blocks × two spellings**, 61 stop in both,
  69 continue in both and 30 start continuing in B only. All 30
  changes from immediate stop start with ` (` (22 lowercase, eight
  title case). None of those 30 is from the selected lower subset.
  Moving the printed line from upper to lower at fixed platform, ND,
  gap and case instead gives 26 stop→continue and eight continue→stop.
- Within 160 layouts, 74 extend in both forms, 20 only in title case,
  none only in lowercase, and 66 in neither. Lowercase yields 49 longer
  EOS and 25 caps, title case 75 and 19. Mean immediate EOS probability
  on Q2 is 10.37 points lower for title case. For word one the mean
  mass of the two opening-parenthesis tokens rises .02392 → .36493,
  newline .00030 → .05879, period .01198 → .00639, and the untracked
  remainder .00035 → .09194 (including comma).
- At least one form extends in 78/96 `moon`, 16/32 `fish` and 0/32
  `stone` layouts; 90/128 with the first word also on the other
  platform vs 4/32 with it unique. Upper 46/80, lower 48/80;
  A 43/80, B 51/80; ND 00/01/10/11: 24/23/24/23 of 40 each. The
  interaction is negative on average in each of eight logs, but only
  five have extensions. The three logs without extensions are exactly
  the three using platform W. These words, addresses, repetitions and
  templates are not independently randomized.

[Scores including transitions, ties and 36 strata](SCORES.json) ·
[Within-block pairings and lexical checks](FOLLOWUP.json)

## What did the continuations say?

Post-hoc, split the 168 at their **first freely chosen token**.
Count a later mention only on a whole-word, case-insensitive match
in the suffix. The next-ID column instead asks if the model emitted a
single space-prefixed ID for the requested word immediately after the
separator. The remaining text can follow several different tokenizations.

| First choice | More then EOS | Capped | Next ID was word two | Word two anywhere later | Mean P(word two immediately after separator) |
|---|---:|---:|---:|---:|---:|
| Space + `(` | 115 | 25 | 0 / 140 | 8 / 140 | .000155 |
| Newline | 0 | 16 | 0 / 16 | 0 / 16 | .00000557 |
| Comma | 9 | 3 | 10 / 12 | 11 / 12 | .532418 |

Of 19 later mentions, 11 ended, eight hit the cap. Across all 168,
76 repeat word one, 66 contain quoted “Train” ignoring case, 121 say
“first word” and 57 say “second word”; these overlap. There are 71
different literal strings. A mention is **not** a repaired answer.
The separators were selected, not assigned: 11 of the 12 commas
follow title case. All newline replies are censored.

[Why an address-sensitive signal may not change text](NEXT.md) ·
[Native audit](READBACK.json) · [Frozen evidence](EVIDENCE.json)

The 160 layouts reuse ten platform/log identities in eight exposed
logs selected through earlier errors. Changing the ordinal also changes
which forced word is correct. No estimates of population accuracy,
self-monitoring, KV persistence, route superiority or general capability.
No updates, new inline run or judge. X2 calibration and FT stay on hold.
Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
