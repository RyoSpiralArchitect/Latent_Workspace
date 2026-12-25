# Station-02 RELAY01 · When does Workspace reach the next word?

**Review correction — donor identity.** The original
[curve table](https://github.com/RyoSpiralArchitect/Latent_Workspace/blob/22581a9e14549f076b7b1ea369dd14150e32e282/provenance/engineering/v27_station02_relay01_20261221/CURVES.tsv)
reported the opposite gap as the donor even for self-copies and unpatched
rows. The [corrected table](CURVES.tsv) uses the actual operation indices:
`emitted_donor1/2` now count 1,920/1,920 self matches (previously 1,452)
and 320/320 clean identities (previously 242). These are **identity
checks**, not transfers. Exactly 84 self fields and 14 clean fields
changed. No other curve fields, intervention outcomes, raw observations,
case rows, lenses or score summaries changed. [Rebuilt manifest](EVIDENCE.json).
The full and portable readers also reject impossible tie counts and a
known smaller tied token beating the recorded greedy winner.

**21 December 2026 · original Mistral-7B-Instruct-v0.3 · exposed cases only.**

[Twenty cases](READING.md) · [Plan](PLAN.md) · [Layer curves](CURVES.tsv) ·
[Projected states](LENS.tsv) · [Matched continuations](TAILS.tsv) ·
[Interpretation for X2](NEXT.md) · [Field guide](FIELDS.md) · [Replay](REPLAY.md)

**After block 16, transferring the question states repaired 15 of 20
first-word mistakes. Transferring just the state from which the model
predicts repaired one.** By block 20 that last position alone repaired
13, and by block 28 it repaired 20. The second answer stayed correct
throughout. But the same late exchange broke four of eight correct
first answers on the same platforms printed above. These are targeted
interventions with a known donor, not an improvement to the model.

## A concrete failure

Block 15, platform R. With one blank line **between the trains (A)**:

```text
Record: Train 637 stops at platform T.

Train 213 stops at platform R.
Platform T: moon, stone.
Platform R: moon, fish.
```

Move the blank line to just **before the platform facts (B)**. The fact
text, fact positions, question, token count and target stay fixed. Ask
"What is the first word at platform R?" and then independently ask for
the second. The original instruction requests the word alone.

| Workspace prompt or intervention | First request | Second request |
|---|---|---|
| A | moon | fish |
| B | fish | fish |
| B, whole question from A after block 12 | moon | fish |
| B, last question position from A after block 12 | fish | fish |
| B, same last-position exchange after block 16 | moon | fish |
| B, same exchange after block 20 | moon | fish |
| B, same exchange after block 28 | moon | fish |

Block 15 is the only last-position repair at 16. One isolated state
exchange directly modifies **only the first prediction**.
Subsequent steps use the original recipient prompt and emitted token
with no persistent patch or cache. The model actually finished those
answers. See [the decoded rows](CASES.tsv), not just the top-two margin.

## What was sampled

The earlier [gap comparison](../v27_station02_boundary01_20261221/README.md)
found 20 new bare losses on lower-first prompts. We took **all 20**,
their same-platform upper matches and 40 other layouts at the same ten
(log, platform) identities in eight logs. Each of 80 blocks contains
A and B, first and second: 320 distinct Workspace prompts. Repeated
prefixes, directions, depths and tails are not independent trials.
The 20 were selected using outcomes. Do not estimate prevalence or
choose an intervention layer from their success rate.

All 320 clean vocabulary digests and exact replies matched the earlier
run. There were 12,480 first decisions including 1,920 self-copies,
zero missing, zero updates. [Replay](REPLAY.md) details the controls,
625 distinct continuations and the 53 cap events (16 distinct tails).
No new inline run. No X2 training or change to admission.

## Follow the gap effect, not just the chosen word

Counts below are **first repaired and second still bare** for B receiving
A; the reverse columns count A's first bare answer lost receiving B,
not a requirement that A was correct on both. All columns are out of
20. Bare accepts lowercase or title case, alone with EOS. Clean A has
20/20 first and 18/20 second bare (two `Tree.`); B has 0 and 20.
Depth is the number of completed blocks. Memory is 41 positions, query
is all 29 question positions, end is its last position.

| Depth | B ← A memory | query | end | A ← B memory loss | query loss | end loss |
|---:|---:|---:|---:|---:|---:|---:|
| 4 | 20 | 0 | 0 | 20 | 0 | 0 |
| 12 | 16 | 8 | 0 | 12 | 4 | 0 |
| 16 | 8 | 15 | 1 | 5 | 12 | 0 |
| 20 | 0 | 18 | 13 | 2 | 20 | 16 |
| 24 | 0 | 19 | 17 | 1 | 20 | 18 |
| 28 | 0 | 20 | 20 | 0 | 20 | 18 |

The cut-4 full transfer is an identity check: the two query streams
are still identical across gaps. The opposite direction's whole-query
swap and the first direction's whole-memory swap are the **same hybrid**
at every sampled depth. They are not independent replications. At cut 4,
transplanting just the 26 service and boundary states repaired 15, while
the 15 states for the identically printed platform facts repaired four.
All four were among the 15; five required the full cut rather than either
slice alone. Context had already changed the useful information in fact
states, even with identical token IDs. The effects are not additive.

**Within cases**, whole-query repair came earlier than last-position
repair in 18/20 and at the same sampled depth in two. None showed the
reverse. The bare paths were monotone on this grid, but there is no
universal handoff block: in eight cases both memory-only and query-only
exchanges worked separately at some common depth; seven switched on
adjacent samples; five had an intervening sample where neither worked.
This measures sufficiency with a particular donor, not necessity or a
located circuit. See [all 20 paths](READING.md).

A sensitivity check requiring two untied correct tops **and** positive
pooled margins on both prompts leaves 15 earlier, two simultaneous,
two without an end success and one with neither. At end28, 20 pairs
are bare, 19 favor both correct pooled choices, 17 have no top tie
on either answer, and only five are literally two lowercase answers.
In block 7, `Moon` and `Fish` tie at 20.75 for the first request.
Greedy selection emits `Moon`; pooling spellings narrowly favors fish.
[Robustness by case](PATHS.json).

## The ordinal changes the scores even when both questions give the same word

Hold the record fixed. For each question take H = log P(word two) −
log P(word one), pooling lowercase and title case. Define the **ordinal
response** C = (H₂ − H₁)/2 and **shared preference** P = (H₂ + H₁)/2.
A positive C means asking for the second word makes it relatively more
likely. Both choices have the right pooled sign only when C > |P|.
These are two coordinates of the same measurements, not two independent
mechanisms. Means on the 20 selected blocks:

| Clean Workspace | H₁ | H₂ | C | P | Mean P(both candidate words) on request 1 |
|---|---:|---:|---:|---:|---:|
| A | −2.85 | 12.26 | 7.56 | 4.70 | 99.70% |
| B | +3.13 | 13.13 | 5.00 | 8.13 | 98.67% |

C stayed positive on 20/20 in both layouts. In every A→B pair it
decreased while P increased. The mean H₁ shift of +5.98 log units
splits into +3.43 from P and +2.56 from reduced C (rounded separately).
The two words still account for most probability. Seventeen of the
first words also appear on the other platform, so their source is
ambiguous. All 20 second words are unique in their logs.

Now exchange **only the final position between the two ordinal requests**
at fixed memory. At d=16 C reverses sign on 0/20 A and 1/20 B. At
d=20 it reverses on 20/20 of each. Yet in B **both answers still choose
word two** in all 20 at d=20 (mean H₁=12.04 and H₂=6.18). At d=28
the two top words trade places on 13/20 A versus 0/20 B; only four
of the 13 A pairs finish with both exchanged words alone. A reversed
response does not guarantee a reversed decision or a clean stop.

The [passive projection](LENS.tsv) shows why these distinctions matter.
At d=20, B has positive C on all 20 and both pooled signs right on 11,
but neither word ranks first anywhere on request 1. Mean two-word
mass is just 0.2%. At d=26, eight first requests project to the target,
12 to its neighbor. At d=32 all 20 choose the neighbor. This is a
view through the final norm and head, **not** intermediate generation.

## Compare the controls before considering a learner

Same first prompts, pre-existing inline replies: **7/20 correct in A
and B**, on exactly the same seven. Both spellings pooled, all 20
inline responses have positive C in both layouts. This is neither
a population advantage nor a generic sensitivity to empty lines.
The selection was conditioned on Workspace outcomes, not inline.

| Workspace cohort (20 each) | Clean A first | Clean B first | B ← A query16 | B ← A end28 |
|---|---:|---:|---:|---:|
| Selected below | 20 | 0 | 15 | 20 |
| Same identities and ND above | 4 | 8 | 8 | 4 |
| Remaining ND below | 15 | 15 | 15 | 15 |
| Remaining ND above | 12 | 16 | 13 | 12 |

Values count bare first answers. At query16 all 15 lower repairs keep
the sibling without newly breaking either upper answer. Six blocks
are then right on **all four** requests. The other ND layouts above
lose three, so this is not a universally safe exchange either. At end28 all 20 lower repairs
keep the sibling, **16** avoid any new upper loss and **four** get all
four right. A previously wrong upper answer staying wrong is not a
new loss. This is a post-hoc comparison, not layer selection.
[Paired guard and historical routes](CONTEXT.json).

**Next:** [What happens after the first token, and how to test it](NEXT.md).
No change to X2 calibration. Old FAIL · winner: none · non_regression:
NOT_ESTABLISHED.
