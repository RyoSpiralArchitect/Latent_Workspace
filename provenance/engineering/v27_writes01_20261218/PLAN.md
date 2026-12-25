# Last-position writes 01 — prospective intervention contract

Frozen before new Mistral calls. Original Mistral-7B-Instruct-v0.3 only, native
cut 4, BF16 eager, no KV, no model updates. This is a development mechanism
experiment. All parent labels have been exposed. The additional layouts have
not undergone this intervention in the previous pulse; they are **not** a
blind test of generalization or an independent sample of people or colors.
No judge, release reserve, learner inputs or post-hoc replacement of missing rows.

## Sampling and controls

Replay the complete [overlap](../v27_card_overlap01_20261217/PLAN.md) panels
(1,152 per route, with original terminal pins). Reuse the
[return panel](../v27_matched_swap01_20261217/PLAN.md) without filtering on
responses. For owner index i=0..3, variable slot t=0..1, neighbor=(i+t) mod 4,
gold=(i+1+2t) mod 4. Match a second panel with the same four color roles but
owner (i+2) mod 4 and slot 1−t. Never pool their counts as new independent
evidence. For each panel separately, eight layouts × both lines × both routes
× both names × {none,gold,neighbor}. All cells used regardless of ties, short
answers, initial errors or caps. Fixed IDs and order via v27_write_panel.py.

Edges within each panel, in both directions: no-overlap current pass to permit
(name), then no-overlap to repeating the gold or neighbor on the other card
(each name separately). Both the record and question change on name edges.
On each site also transplant the corresponding unrelated-layout vector at
fixed name, line, route, answer, neighbor and overlap, changing the owner and
opposite slot together. This tests disturbance from a different context, not
label corruption or an exactly zero treatment. Neither identity nor this
control is a subtractable estimate of "noise".

## Interventions

At the actual last prompt token, count blocks from one. Record a clean vector
R after 5,8,12,14,16,17,18,19,20,21,22,26,30,31,32. For each of blocks
18,19,20,21,22,31,32 also record the clean attention output A after projection
and MLP output M. Check byte-level native residual composition
R[d] = (R[d−1] + A[d]) + M[d] including both BF16 roundings.
Separate full-prefix recipient run per site. Only this position is ever edited:

| Intervention | Incoming | Attention output | MLP output |
| --- | --- | --- | --- |
| R | — | — | replace the entire post-block residual |
| A | recipient | donor | recompute naturally |
| AC | recipient | donor | clamp to recipient's clean value |
| M | recipient | recipient | donor |
| AM | recipient | donor | donor |

Check pre-write hashes, same recomputed MLP bytes for A/AC/AM, unaltered
recipient MLP input path for M, and native reconstruction for every intervention.
Always use clean same-depth donors. An A swap is **not** a swap of attention
weights. AC, M and AM can be off-manifold. Report A−AC (downstream effect of
letting the local MLP respond), and AM−AC−M+clean (non-additivity of the
clamped writes on the measured endpoint); neither is a linear attribution.
Compare consecutive R pulses through 17–22. No claim that R[d]−R[d−1] is a
direct layer contribution: all later reads in the recipient can still change.
R32 is a final head diagnostic, not a way of teaching the model the answer.
When donor and recipient lengths differ, head GEMM shapes can differ.

The first token is the full native argmax, then all hooks are removed.
Recompute greedy unpatched continuation with EOS 2, cap 24; reuse only within
the same recipient and identical first token. Full-vocabulary hash and answer
must match clean on every self intervention. All clean first decisions and
suffixes must equal the sealed parent. Preserve full text and stop reason;
two accepted cases for a bare correct color, strict lowercase+EOS separately.

32 groups × (12 clean + 43 sites × (12 self + 20 edge + 12 other-layout))
= **60,928** decisions (384 clean, 16,512 self, 27,520 directed edge,
16,512 matched other-layout). One role, no retries. Use the original 60 s
five-sample physical admission (31 GiB GPU, 100 GiB host, 52 GiB disk, no
compute clients, at most 0.5 GiB disk spread) and unchanged diagnostic runtime
and floors. Guard each actual forward. Pre-import source seal, original body
and graph before/after, exclusive paths, closed receipt hash and full replay.

## Primary reading

For each route, panel, line and edge report both directed changes and half of
forward minus reverse, by paired layout. Do not divide by a noisy clean gap.
Read Workspace/current pass/gold and inline/permit/gold on line 1 first; retain
the other name, line 2, neighbor, name and layout controls, including newly
broken initially correct pairs. Family = maximum logit of either correct case
minus maximum of either neighbor case. Compare lowercase B, title-case B,
case-balanced B, correct title minus lower S, balanced S, first token, bare
label, strict answer, caps and ties. Family margin ignores non-pair tokens;
the generated answer, not this margin, is the behavior. Preserve 0 margins.
Describe all sites, not a picked winner.

If effects are already transferable before 18, do not privilege a late
layer penalty. If write contrasts repeat in both panels above background
disturbance, use them to define diagnostic endpoints, not donor access during
training. If changes are common to both routes, a paired routing control
remains essential. If case or stopping dominates, do not call it a binding
gain. No threshold search, new full FT, or release from this run.
**Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.**
