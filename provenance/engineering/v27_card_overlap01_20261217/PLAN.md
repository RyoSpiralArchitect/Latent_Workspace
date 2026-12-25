# V27 card overlap 01: what if the other card repeats the answer?

Prospective first experiment after the seven outcome-selected crossover pairs.
This is a finite development panel, not a release test or a population estimate.
Old FAIL; winner: none; non_regression: NOT_ESTABLISHED. No training, checkpoint
write, provider call, retry, model substitution or causal patch in this role.

## Paired intervention

Ask for **slot two**. Within each triple hold the instruction, owner, queried
card, target line, question, first (neighbor) and second (gold) colors, and one
anchor on the other card fixed. Change exactly one color on the other card:
a third color (none), the requested color (gold), or its first color (neighbor).
The fourth color is the anchor. Confirm a single substituted token in the
inline input and memory, and identical Workspace query IDs. This manipulates
overlap in a fixed palette, not pure repetition isolated from lexical identity.

Use four new owner strings, the 12 ordered pairs of distinct target colors,
both card names, both target lines, and both mutable slots on the other line.
Choose neutral vs anchor by permutation parity, reversing it across owners.
No replicated no-overlap controls. 384 triples (96 per card × line),
1,152 different questions with context, 2,304 route replies. IDs ordered by a
fixed hash, not outputs. No selection on correctness. Prior 256/7 observations
are motivation only. Repeated templates and shared colors are not independent
draws. Retain capped, non-palette and non-bare outputs separately.

## Readout frozen before observation

Primary stratum: first-line current pass. Primary comparison: gold vs none.
For each matched triple calculate the change in bare gold+EOS correctness under
Workspace minus that under inline (mean paired difference in changes), and the
corresponding difference of lower gold-minus-neighbor logit margins B. A negative
relative effect is not automatically a Workspace loss: report each route's
own gains/losses too. Contrast neighbor vs none and gold vs neighbor, then
the first-line permit and the second-line controls. Report each owner and
other-slot separately, including signs. S is capitalized gold minus lowercase
gold regardless of the emitted word. Include balanced B and S over the four
spellings, strict lowercase gold token + EOS, case-insensitive bare target /
neighbor / other palette word / non-bare, stop and first argmax. Never treat
an invalid or missing observation as an incorrect answer.

If Workspace loses bare targets and both primary effects are negative, plan a
**separate** matched swap study at depths 18–20, 22–26 and 31, scoring color
and case at the final endpoint, with identity controls. If only the neighbor
contrast helps, do not call it a penalty for repeating gold. If endpoints and
logits diverge, audit full-vocabulary competition and EOS first. No depth or
mechanism inference from the present panel.

## Execution boundary

Original Mistral-7B-Instruct-v0.3, pinned revision and body; inline then native
cut-4 Workspace, replay and pin the inline terminal before the second role.
Reuse native BF16 eager full-prefix generation with no cache, seed 47, greedy,
EOS 2, cap 24, no forced answer, first-step observation on that same forward.
One exclusive output directory per role. One reply per ID per route. Check
body and source before/after, terminal manifest, resource and allocator journals,
and all exact tokens on replay. Fresh CPU / tokenizer checks before inference.
Use the existing V27 stable physical window before **each** role (five samples
spanning at least 60 seconds, 52 GiB free physical disk, 100 GiB available host,
31 GiB free GPU, no compute clients, same UUID, ≤0.5 GiB disk spread, then
recent admission), unchanged DIAGNOSTIC_01 runtime and 50 GiB disk floor.
A physical hold means not dispatched. A partial role is not resumable.
