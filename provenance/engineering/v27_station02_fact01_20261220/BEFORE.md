# Before the fact-line reversal: a cue can move the distribution without winning

This page and all files under `prior/` are fixed **pilot-only** readings.
[640 original responses](../v27_station02_pilot01_20261219/README.md),
no new answers, no retraining. Of the 128 direct, 128 composed and 64 link
comparisons across orders, **zero** are observed here. The [planned contrast](PLAN.md)
is unavailable, not zero. Old gate **FAIL**; winner **none**;
non_regression **NOT_ESTABLISHED**.

## How often do both requests work?

A log has two platform lines: `a, b` and `c, d`. Call a,d outer and b,c
inner. Each of the 32 logs supplies two platforms per task. Each platform
gets two independent questions asking for its first and its second word.
Keep the same outer word and compare its first-token mass when requested
versus when its line mate was requested. Each mass sums the two allowed
spellings after a stable float64 softmax over all 32,768 native first logits.
No masking, binary renormalization, calibration or change to greedy decoding.

| Pilot, 64 lines per row | Mass rose when asked | Both words answered correctly | Bare correct out of 128 |
|---|---:|---:|---:|
| Platform named, inline | 64 | 52 | 116 |
| Platform named, Workspace | 61 | 33 | 97 |
| Train named, inline | 62 | 30 | 93 |
| Train named, Workspace | 59 | 27 | 91 |

The small **91 vs 93** gap is for composed questions only. It does not mean
direct retrieval is solved. The counts overlap and the questions share
logs; do not treat these as independent samples. [Mass and response summaries](prior/BASELINE.json).

## Follow all 22 direct losses, without selecting on the reversal

For all 22 where inline was bare correct and Workspace was not, the requested
word was outer and Workspace answered the other word on that platform.
Its two words together carried **at least 98.174%** of full-vocabulary
first-token mass (median 99.411%). The target's mass rose on 21 of 22
ordinal switches. Mean rise: 11.31 percentage points; median: **1.24**
points. Movement towards the target did not ensure selection. On the
target question the best-spelling margin F was negative on 19 and zero
on three. The pooled margin G was negative on **all 22**. Merging case
variants would not reverse this particular target/neighbor ordering.

For example, log `s2.2.01101001` contains `Platform G: moon, stone.`
Workspace emitted `moon` on both questions. Asking for the second word
instead of the first moved mass on stone + Stone from 0.0000399% to
22.5097%, with F = −1.375 on the second question. This is one case, not
the typical effect. [Every selected reply](prior/PILOT_LOSSES.md) ·
[both routes and exact numbers](prior/PILOT_LOSSES.json).

In nine of the 22 the neighbor occurs elsewhere too; in fourteen the target
does (these overlap). Five losses have four distinct words; even there
the two words together carried at least 98.263% and G was negative on
all five. [Aliases, literal values, keys and mass](prior/PILOT_ALIASES.json).
Concentration on these words cannot identify a hidden platform address,
whether a line was read, or an attention mechanism. This is an
outcome-selected development subset. The primary comparison remains
**all 128 direct questions**.

## What a paired reversal can separate

Keep the train lines, platform IDs, within-line ordering and question
unchanged. Reverse the two platform lines as wholes. For a platform
`moon, stone` printed last at baseline, these are *examples*, not new outputs:

| Two pilot replies | Two replies if printed first | Reading |
|---|---|---|
| moon / moon | stone / stone | Repeats the inner word, changes word |
| moon / moon | moon / moon | Keeps the word despite the position change |
| moon / moon | moon / stone | Answers both ordinals only when printed first |
| moon / stone | moon / stone | Answers both in both presentations |

An additional descriptive check is the [four-margin calculation](../../../scripts/v27_station_ordinal_square.py).
Fix the word orientation: h = second word score minus first word score,
using either F's maximum over cases or G's log-sum-exp. Let z be +1
for the upper line, −1 for the lower; q is +1 for a second-word request,
−1 for first. The four observations give the exact identity

    h(z,q) = A + B z + C q + J z q

where A averages h, B averages z·h, C averages q·h, J averages z·q·h.
A is a fixed second-word tendency (slot and word identity remain coupled);
B favors inner if positive; C measures ordinal response; J its change by
row. The smallest signed target margin is the smaller of
C + z·J − |A + z·B| over the two rows. Even a positive minimum only beats
the neighbor, not necessarily the vocabulary. First token, actual answers
and EOS are reported separately. A missing corner leaves the square
unobserved. This is not a decomposition of network internals. Session
and order change together. No threshold or training objective is changed.
