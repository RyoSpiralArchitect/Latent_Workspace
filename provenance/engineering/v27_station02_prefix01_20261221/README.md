# Station-02 · the platform letter matters more than the train number

**21 December 2026 · PREFIX01 · original Mistral-7B-Instruct-v0.3 only.**
For the first word of the upper fact, moving its platform letter from the
first to the second train line costs **27/64** correct Workspace answers
at one fixed number order and **24/64** at the other, with no gains.
Moving the numbers alone changes the totals by 0 and +3. Inline shows the
same destination direction but smaller losses. This is a direct question:
the train number never appears in it. The last word of the lower fact
has a different failure pattern.

[Exact replies](READING.md) · [Paired rows](PAIRS.tsv) · [Pre-observation plan](PLAN.md) ·
[Design consequences](NEXT.md) · [Reproduce](REPLAY.md).
Old gate **FAIL** · winner **none** · non_regression **NOT_ESTABLISHED**.

## One example with no repeated words

[Log s2.0.00000001](READING.md#s2000000001), “What is the first word at platform C?”
Both facts, in order: `Platform C: stone, moon.` and `Platform B: fish, tree.`
The four readings are independent. P(stone) includes both accepted cases,
normalized over all 32,768 tokens at the first step.

| ND | First train | Second train | Inline | Workspace | W P(stone) | W when asked second |
|---|---|---|---|---|---:|---|
| 00 | 602 → C | 158 → B | stone | Stone | .936129 | Moon |
| 01 | 602 → B | 158 → C | stone | Moon | .000013 | Moon |
| 10 | 158 → C | 602 → B | stone | Stone | .806230 | Moon |
| 11 | 158 → B | 602 → C | Stone | Moon | .000243 | Moon |

Here moving only the numbers leaves the **word** unchanged, not its
probability. With the same four prefixes but the C fact below the B
fact, Workspace returns `stone / Stone / stone / Stone` for the first
question. Moving the fact is not a general solution: see lower second below.

## Read the square in physical order

N is the position of the number **originally** serving the queried platform,
even after reassignment. D is the position of that platform's destination
letter on the two train lines. 0 means first, 1 second. This is not the
generator's relative flip convention: complement both bits if the original
service was second. Site digits separately encode printed fact row and
requested word, zero based. In all tables the cell order is 00, 01, 10, 11.

[Prior panel](../v27_station02_train01_20261221/README.md): reuse only its
1,024 direct answers (00, 11). **New:** 1,024/1,024 (01, 10; 512 per route),
no missing replies or retries. New assignments change which number serves
which destination. Reusing link or composed labels would be invalid.
128 direct questions × two fact orders × two routes × four prefixes =
2,048 replies. The 512 squares share 32 exposed logs, four ID families and
16 before/after edits; they are not independent samples or a holdout.

### First choice and the actual answer

Each cell below is correct out of **64**. A bare answer is the target word
(lowercase or title case) followed by EOS. Every reply here had one word
token then EOS, with zero caps or extra text. Thus first-choice and bare
accuracy agree on every item. The last column requires the exact lowercase
target ID and EOS. [Scores](SCORES.json) · [surfaces](SURFACE.json).

| Printed site | Route | 00 | 01 | 10 | 11 | Literal counts in ND order |
|---|---|---:|---:|---:|---:|---|
| Upper first | inline | 64 | 51 | 64 | 55 | 62, 40, 64, 42 |
| | Workspace | 62 | 35 | 62 | 38 | 42, 26, 42, 27 |
| Upper second | inline | 63 | 64 | 64 | 62 | 60, 61, 61, 59 |
| | Workspace | 64 | 64 | 64 | 64 | 45, 33, 43, 33 |
| Lower first | inline | 53 | 54 | 52 | 54 | 46, 35, 46, 36 |
| | Workspace | 61 | 59 | 61 | 59 | 31, 17, 33, 16 |
| Lower second | inline | 57 | 51 | 59 | 48 | 52, 44, 55, 41 |
| | Workspace | 33 | 35 | 36 | 34 | 16, 12, 19, 10 |

Across 1,024 replies per route, inline has 915 bare / 804 literal;
Workspace 831 / 445. All 109 and 193 wrong words respectively match
the other word on the requested row, including 59/59 upper-first
Workspace misses. A match is not source attribution. In `SURFACE.json`
T/N/O/D describe target, same-row neighbor, opposite row same ordinal
and opposite row other ordinal. Combined tags preserve coincident words.

### Separate destination and number

Paired **gains / losses** on upper first, each over the same 64 instances:

| Move (second minus first) | Inline | Workspace |
|---|---:|---:|
| D at N first: 00 → 01 | 0 / 13 | 0 / 27 |
| D at N second: 10 → 11 | 0 / 9 | 0 / 24 |
| N at D first: 00 → 10 | 0 / 0 | 2 / 2 |
| N at D second: 01 → 11 | 5 / 1 | 7 / 4 |
| Older diagonal O: 00 → 11 | 0 / 9 | 0 / 24 |
| Same new session R: 10 → 01 | 0 / 13 | 0 / 27 |

Both diagonals move D later. N moves later in O and earlier in R.
For each observation, the mean of the two D edges is (O+R)/2 and the
mean of the two N edges is (O−R)/2. **Neither diagonal alone holds N
fixed.** Contrasts below average the fixed-level effects; binary differences
are percentage points. F = best target spelling logit minus best neighbor
spelling logit. G = log ratio of their pooled probabilities.

| Upper first | Inline D | Inline N | Workspace D | Workspace N |
|---|---:|---:|---:|---:|
| Bare (pp) | −17.19 | +3.13 | −39.84 | +2.34 |
| P(target) | −.1651 | +.0215 | −.3820 | +.0132 |
| P(neighbor) | +.1591 | −.0204 | +.3854 | −.0129 |
| F | −5.493 | +.361 | −7.579 | +.387 |
| G | −5.565 | +.376 | −7.482 | +.384 |

The D accuracy contrast in Workspace minus inline is −22.66 pp
(24 more negative, 6 more positive, 34 equal). Workspace target mass
by ND is .9502, .5512, .9464, .5814; the corresponding neighbor mass
is .0391, .4412, .0428, .4116. G falls on 62/64 averaged D comparisons;
the target probability itself falls on 52/64. They measure different
things. The mean interaction 00+11−01−10 for bare accuracy is +4.69 pp
in Workspace, +6.25 pp inline. It also separates historical sessions
from this session and original from changed assignments. Even with the
same verified graph we cannot call this a pure interaction. The fixed
edges cross sessions; R alone is a within-session directional check.

At upper first there are 31/64 all-correct Workspace squares, 18 with
correctness `1010` (tracks D), zero tracking N alone, and 15 mixed.
The 33 with a loss at **either** fixed N include the 18 at both;
do not add 27 and 24 as independent cases. Among the pre-identified
24 losses on O: 18 reproduce on R, zero reverse, 2 miss both new cells
and 4 pass both. This subset is selected, not another replication.

### Checks against narrow explanations

Workspace upper first, counts with **all** observations kept in the main
analysis. The untied subset requires a unique maximum in each
of the eight route-by-cell readings. There were 11 tied first
maxima inline and 29 in Workspace across the whole panel, 18 of them
in the new data. Native tie behavior was left unchanged.

| Subset | n | 00 | 01 | 10 | 11 |
|---|---:|---:|---:|---:|---:|
| ID 0 | 16 | 16 | 12 | 15 | 12 |
| ID 1 | 16 | 14 | 9 | 15 | 6 |
| ID 2 | 16 | 16 | 10 | 16 | 13 |
| ID 3 | 16 | 16 | 4 | 16 | 7 |
| Originally first | 32 | 30 | 16 | 31 | 20 |
| Originally second | 32 | 32 | 19 | 31 | 18 |
| Two distinct words | 16 | 16 | 10 | 16 | 9 |
| Three distinct words | 32 | 30 | 18 | 30 | 20 |
| Four distinct words | 16 | 16 | 7 | 16 | 9 |
| Jointly untied | 54 | 53 | 31 | 53 | 36 |

Both D edges are negative within each ID family, both orientations,
the fully distinct subset and the joint untied subset. Effect sizes
vary; the same four families supply the words and IDs throughout.

## What broke on the two ordinals?

At fixed platform and prefix, h1 and h2 are the target-minus-neighbor
margins under the two requests. Cue = (h1+h2)/2. Preference for the
second word = (h2−h1)/2. Cue minus absolute preference is the weaker
margin. These are descriptions of the two-word competition at readout,
not measurements of a hidden circuit. Mean F, 64 upper Workspace pairs:

| ND | Cue | Second-word preference | Weaker margin | Both right | Both give word 2 |
|---|---:|---:|---:|---:|---:|
| 00 | 9.285 | −.049 | 6.689 | 62 | 2 |
| 01 | 6.228 | +4.992 | 1.065 | 35 | 29 |
| 10 | 9.263 | +.060 | 6.703 | 62 | 2 |
| 11 | 6.410 | +4.268 | 1.169 | 38 | 26 |

On 00→01 and 10→11 respectively, cue weakens **and** preference shifts
toward word two in 57/64 and 52/64 pairs (G: 57 and 53). Yet cue stays
positive at the losing endpoint in 26/27 and 23/24 first-word losses
under both F and G. A positive response to the ordinal question does not
guarantee a correct choice. Lower Workspace rows have *negative* mean
F preference throughout (−4.632, −3.283, −4.489, −3.401). Do not globally
promote either ordinal.

### Same platform, opposite fact row

[Post-observation pairing](COUPLED.json) · [independent grouping code](../../../scripts/v27_station_prefix_pairs.py).
Of 28 Workspace lower-second misses on both prior corners, 25 miss all
four (2 are right only at 10; 1 only at 01). Each of those 25 returns
the first word for both questions in all four lower placements. Move
only the two fact lines: **25/25 get the same second-word question right
at every prefix above**, but only 18/25 also keep the first word right
there in all four. Only 2/25 use four distinct words. This is an outcome-
selected diagnostic, not an estimate of the benefit of moving a row.

Across the full 64 platforms, the two outer sites are both correct in
all four prefixes for 8 Workspace platforms; 23 fail only upper first
of those two, 23 only lower second and 10 fail both at least once.
The analogous inline counts are 34, 13, 16, 1. **Also** requiring both
inner sites leaves 8/64 and 28/64 respectively.

| Correct throughout all four prefixes and both fact rows | Inline | Workspace |
|---|---:|---:|
| One fixed question | 88/128 | 62/128 |
| Both questions on one platform | 28/64 | 8/64 |
| Edited address before and after the change | 8/16 | 5/16 |
| Unchanged address before and after | 23/48 | 14/48 |
| Of those, the other word on the edited platform | 5/16 | 2/16 |

These intersections describe brittleness. They are not independent
trials or an FT admission threshold. The direct test does not establish
use of a particular memory slot, distance causality, multi-hop ability,
improvement over base, or a release decision.
