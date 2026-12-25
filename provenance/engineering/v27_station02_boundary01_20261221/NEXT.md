# V27 X2 · protect the requested slot when a fact moves

[Planned comparison and replies](README.md) · [X2 design](../../../docs/v27/X2_ADDRESS_01.md)
· [Existing FT hold](../../../docs/v27/FT_BRIDGE_01.md) · [Replay](REPLAY.md)

**Decision: keep the X2 candidate and its dose fixed. Add matched position,
sibling and response-form readouts to the evaluation design.** Neither gap
is a winner. The main upper-first comparison did not favor a selective
repair at the second destination. The most useful follow-up within these
existing data is to move the *same* named platform, keeping its prefix,
two words and question fixed. These are **post-plan descriptions**, not
a new qualification test.

## Row, relative preference and probability are different

For each of the 64 platform-in-log instances at each of four physical
prefixes, take B minus A above and below. Keep ND unchanged for this
comparison. This differs from asking about **the other platform in the
same record**, where both ND bits must be complemented. Measure
G = log(P(target)/P(same-row neighbor)) in each location. Compare
changes in G, not the sign of G itself.

| Upper / lower ΔG, first slot | + / − | − / + | + / + | − / − | Mean above | Mean below |
|---|---:|---:|---:|---:|---:|---:|
| Workspace /256 | 136 | 20 | 52 | 48 | +0.883 | −1.265 |
| Inline /256 | 61 | 73 | 43 | 79 | −0.602 | −0.144 |

In [the paired analysis](MOTION.json), Workspace +/− versus −/+ counts
by ND are 33:7, 36:1, 31:8 and 36:4 (each /64); by ID family 26:13,
32:2, 50:1 and 28:4 (each /64). With four distinct words only: 37:3
of 64. Using F rather than G gives 131:18 of 256 with five ties on at
least one row. If the first-slot change must also exceed the absolute
second-slot change in size **on both rows**, the G counts are 66:7 in
Workspace and 8:21 inline. This is a descriptive split, not a threshold.

Contrast the first slot with the second: Workspace mean ΔG on the second
slot was +0.019 above and +0.072 below. A direction in scores need not
flip a word. Only 4/256 Workspace comparisons actually repaired upper
first and lost lower first together (0 in reverse); in 221/256 neither
first-slot bare correctness bit changed. This is one platform moved
twice, **not** the five within-record trade-offs in the [main results](README.md).

## Where did the probability go?

Separate staying on the two relevant words from choosing between them.
With Pₜ and Pₙ summed over lowercase and title-case variants, the exact
identity is Pₜ = (Pₜ + Pₙ) × sigmoid(G). A better G can coexist with
less target probability. That happened in **356/1,024** Workspace pairs
and 216/1,024 inline. For upper first alone it happened in 98/256
Workspace pairs; all 98 were already bare-correct and remained so.

[Full first-vector decomposition](OUTSIDE.json). Mean probabilities per
first step, out of 1,024 steps per route and layout. “Other row only”
counts both forms of words exclusive to the opposite row; shared words
are never credited there. The named token was identified after examining
the remaining probability, not specified before acquisition.

| First-step quantity | Workspace A→B | Inline A→B |
|---|---:|---:|
| Outside the two requested-row words | 0.003975→0.015026 | 0.002499→0.006061 |
| Token 1183 (`▁The`) | 0.003196→0.013337 | 0.000601→0.000971 |
| Other row only | 0.000033→0.000026 | 0.000052→0.003136 |

Workspace probability outside the pair rose in 1,018/1,024; `▁The`
rose in 1,022/1,024. Its net increase is 91.8% of the net mean increase
outside the pair. It was the greedy first token in **0/4,096** replies.
Do not call this longer generation: Workspace B had no long replies.
Inline outside mass increased in just 524/1,024, and its median fell
from 0.001112 to 0.001095 despite the higher mean. These outputs do not
show a specific attention path, an intention to explain, or a loss of
memory content.

## What changes for the next learner comparison

1. On independently fixed records, compare the same physical slot above
   and below, first at fixed ND, then at the other destination position
   for each N. Keep both ordinals on the **same weights**, the full pair
   transitions and the opposite-row controls. Use the printed assignment
   for link and composed controls; a direct answer is not composition.
2. Keep four columns per observation: two-word mass, within-pair preference
   (G and the best-form F check), unrestricted first token with ties,
   and complete answer with exact spelling, EOS and cap. Retain aliases
   and outside mass. Do not predict which word was read from text alone.
3. Count a protected repair separately from a trade: the requested slot
   improves, its sibling stays right, and the other location is not
   lost. Show each component, both-correct rates, and the weaker signed
   margin; report regressions symmetrically. A change in case or ending
   alone belongs in response form. If both queries now give one word,
   look at ordinal selection before adding more entity supervision.
4. Do not train on these 32 logs, pick a gap, reward the first word,
   suppress `The`, change a loss or promote a branch. Preserve the 128
   joint-reversal pairs, 32 windows per arm, two independent starts,
   exposed/held-out separation and admission rules. For a later admitted
   trial cross original, X2-I and X2-W with both evaluation routes.
   These measures are diagnostics, not a new pass/fail requirement.

Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
