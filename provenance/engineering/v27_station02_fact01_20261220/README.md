# Station-02 · the same word was more likely to win in an inner position

**21 Dec 2026 · original Mistral-7B-Instruct-v0.3 · 640 new + 640 reused.**
For 128 direct questions, Workspace answered **82** correctly with the
target on the outside and **123** with it on the inside. Inline scored
**117** in each position. The additional inner advantage in Workspace
was **41/128 = 32.03 percentage points**. This is a position sensitivity
result, **not** a 32-point improvement over inline.

[Literal comparisons](READING.md) · [22 pilot losses](PILOT_LOSSES.md) ·
[All contributions](CONTRIBUTIONS.tsv) · [Printed cells and frames](CELLS.md) ·
[Replay](REPLAY.md) · [Implications for X2](NEXT.md)

## Matched experiment

In the [pilot](../v27_station02_pilot01_20261219/README.md), all 22 direct
losses from inline to Workspace were outer words. The two fact rows were
then exchanged as whole lines. The train lines, platform IDs, words within
each line, question, requested ordinal and answer did not change. For
`a, b` above `c, d`, *outer* means a,d and *inner* means b,c. These
labels describe four printed word slots, not consecutive token offsets.
Each of 32 logs supplied 2 link, 4 direct and 4 composed questions.
Each had two orders and two independent views: inline, and native
Workspace (record encoded separately; cut 4). No training, filtering,
new judge, prompt tuning, masking or retries.

[Pre-observation contrast](../v27_station02_pilot01_20261219/NEXT.md) ·
[fixed delta](FACT_DELTA.json) · [pilot-only analysis](BEFORE.md).
For each word question, score **inner minus outer**, then subtract the
inline difference from the Workspace difference. Bare means the requested
word alone in either allowed spelling, followed by EOS. Below, 01 is wrong
outside and right inside, 10 the reverse; 00 means wrong in both positions.

| Task | View | n | 00 | 01 | 10 | 11 | Outer right | Inner right |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | Inline | 128 | 1 | 10 | 10 | 107 | 117 | 117 |
| Direct | Workspace | 128 | 5 | **41** | **0** | 82 | 82 | 123 |
| Composed | Inline | 128 | 19 | 27 | 11 | 71 | 82 | 98 |
| Composed | Workspace | 128 | 8 | 56 | 1 | 63 | 64 | 119 |

For direct questions, 2 paired contributions were −1, 88 zero, 33 +1,
5 +2. No −2. In **chronological** order Workspace fixed 26 direct answers
and lost 15, not 41 and zero. The losses all moved from inner to outer.
At fixed outer positions the inline → Workspace comparison was 0 gains
and 35 losses; at inner positions 9 gains and 3 losses.

| Direct stratum | n | Inline 01 / 10 | Workspace 01 / 10 | Additional inner advantage |
|---|---:|---:|---:|---:|
| Outer in pilot | 64 | 7 / 6 | 26 / 0 | +25/64 |
| Inner in pilot | 64 | 3 / 4 | 15 / 0 | +16/64 |
| Requested first | 64 | 2 / 8 | 11 / 0 | +17/64 |
| Requested second | 64 | 8 / 2 | 30 / 0 | +24/64 |
| Four distinct words | 32 | 1 / 0 | 5 / 0 | +4/32 |

The contrast was positive in each of the four ID sets (+9, +10, +7, +15
out of 32), **also within each direction in each set**, and for each
target word. Some words have other valid source locations. The signal
persists in the four-distinct-word slice but is smaller. These overlapping
strata are not replications. [All transitions and aliases](SCORES.json).

## Movement versus reliable choice

Of the **22 fixed pilot direct losses**, moving the requested word inside
increased both logit margins on all 22. Its mean first-token mass rose from
11.35% to 91.55%. These are selected failures, not an unbiased effect size.
Twenty became correct, but two questions per platform tell a more useful story:

| Pilot → reversed, Workspace | n | Example, first / second request |
|---|---:|---|
| Both now correct | 17 | G, `moon, stone`: `moon / moon` → `moon / stone` |
| Repeated the new inner word | 3 | W, `fish, moon`: `moon / moon` → `fish / fish` |
| Kept repeating the old word | 2 | W, `stone, tree`: `Tree / Tree` → `Tree / Tree` |

All five four-distinct-word losses were in the first group. In
`s2.2.01101001`, when asked for G's second word, mass on stone + Stone
rose from **22.51% to 98.54%**. Asking for the first word still elicited
`moon`. See also `s2.3.11011000` and `s2.3.11011101` for the other outcomes.

Now include **all 64 platforms**, not just pilot failures. The [four
margins](BEFORE.md) hold word order fixed. Cue positive in both rows
means changing the requested ordinal shifts the second-vs-first margin
toward the requested word in each presentation (C > |J|).
It need not change the greedy winner.

| Direct, 64 platforms | Inline | Workspace |
|---|---:|---:|
| Positive ordinal cue on both rows (F or G) | 64 | 58 |
| Both requests correct in pilot | 52 | 33 |
| Both requests correct in reversal | 54 | 44 |
| All four requests correct | 44 | **21** |
| Positive cue in both rows, but at least one failure | 20 | **37** |

The direct mean target mass was 90.20% outside / 90.38% inside for
inline and 63.81% / 95.24% for Workspace. Score F uses the better of two
spellings, G their log-sum-exp, both target minus same-line neighbor.
The additional inner advantage was +5.911 logits by F, +5.949 by G;
both differences were positive on 108/128 questions each. On the four
corners per line, mean F inner preference B was −0.078 vs +2.878, and
mean ordinal cue C was 9.631 vs 6.636, inline then Workspace. These
describe native scores, not causal interventions or expected training
gains. [First-step summaries](VECTORS.json).

## Composition and stopping are different questions

Links: **64/64 in each route and each order**, including exact + EOS.
For train → platform → word, split on whether the link and direct
controls both passed on both routes in both orders (eight bare checks).
This selects on outcomes, so keep the complement. First accepts either
target spelling at token one, even if generation continues.

| Composed cohort | n | First I 01/10 | First W 01/10 | Bare I 01/10 | Bare W 01/10 | Extra inner advantage, first → bare |
|---|---:|---:|---:|---:|---:|---:|
| All | 128 | 27/11 | 48/1 | 27/11 | 56/1 | 31/128 → 39/128 |
| Matched | 79 | 13/2 | 14/0 | 13/2 | 22/0 | **3/79 → 11/79** |
| Outside | 49 | 14/9 | 34/1 | 14/9 | 34/1 | 28/49 → 28/49 |

On the matched 79, all **eight** additional losses were correct first
words followed by explanations: Workspace only, reversed layout, upper
row, first word (five fish, three moon). Five eventually stopped at EOS;
three reached the cap of 24. For example, `s2.3.11011000` on train 326
changed from `moon` to `moon (Platform M: moon, stone)`. These are
instruction-following errors under the fixed rule, not eight wrong first
selections. No rescoring. On all 64 composed platforms both requests
survived both orders on 15 inline and 10 Workspace.

Requiring the **same composed question** right in both orders gives
71/128 correct first decisions per view (54 shared, 17 unique to each).
On bare answers this falls to 71 inline vs 63 Workspace. Within the
79 matched questions it is 58 vs 63 on first and **58 vs 55** on bare.
Do not conflate one question in two orders with both ordinals in both orders.

## Raw denominators, spelling and selectivity

Each entry below is **first / bare / canonical token + EOS**, out of 128.
No other first/bare disagreements. Fifteen native first decisions in the
new session had two tied maxima (9 inline, 6 Workspace), versus 13 in the
pilot (2, 11). Keep first-index tie resolution. No missing output.

| Task | Pilot inline | Pilot Workspace | Reversed inline | Reversed Workspace |
|---|---:|---:|---:|---:|
| Direct | 116/116/104 | 97/97/56 | 118/118/106 | 108/108/59 |
| Composed | 93/93/81 | 91/91/44 | 87/87/77 | 100/92/45 |

The composed bare total looks close (180 inline, 183 Workspace out of
256 across orders). But the canonical totals are 158 vs 89. Do not
turn the three extra bare answers into a claim about general competence.

An edit requires both the before and after response correct. Stable
questions target the other word on that line, the same slot on the
other line or its other word. Whole requires all four questions on
both sides. Below: **changed /16 · stable /48 · whole /16**, bare.

| Task | Pilot inline | Pilot Workspace | Reversed inline | Reversed Workspace |
|---|---:|---:|---:|---:|
| Direct | 14 · 38 · 7 | 13 · 29 · 0 | 15 · 39 · 6 | 10 · 36 · 3 |
| Composed | 11 · 28 · 0 | 12 · 24 · 0 | 9 · 27 · 0 | 9 · 32 · 1 |

Adding all controls leaves zero whole edits on both routes in both
orders. This is a poor single pass/fail instrument. Use the components
and [per-frame cell tables](CELLS.md).

**Scope.** One frozen original, two routes, two presentations of the
same exposed development logs. Session is coupled to the reversal.
Line context, distances and interference move together. No attribution
to one layer, hidden address, architecture or intrinsic lexical preference.
No train-row reversal, learned comparison or independent test here.
Old gate **FAIL** · winner **none** · non_regression **NOT_ESTABLISHED**.
