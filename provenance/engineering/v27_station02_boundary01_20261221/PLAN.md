# Station-02 BOUNDARY01 · comparison fixed before acquisition

**21 December 2026.** Exposed development material only. Follow the
[frozen proposal](BOUNDARY_SPLIT.json) from PREFIX01, including both
gap placements for every physical prefix, question, route and fact order.
Neither the prior no-gap responses nor their outcomes are part of this
contrast. No key from earlier sessions is to be dispatched.

## Data and execution

Original Mistral-7B-Instruct-v0.3 only, native cut 4, BF16 eager without
cache, same graph and resource limits. Compare inline to Workspace,
greedy seed 47, cap 24, EOS 2. No labels in acquired prompts, no masked
decoding, training, saving parameters, retries, continuation or judge.
Stop on failure; preserve incomplete data as such. Capture unmodified
first-step logits and the complete native answer for every key. Validate
the original body, rendered inputs, source, admission and exit first.

128 direct questions × two fact placements × two routes × four ND
prefixes × two gaps = 4,096 new replies. One session. One pair has
identical line content, fixed facts and question positions, one extra LF
(token 781) relative to the parent. Move this LF from **between trains (A)**
to **immediately before facts (B)**. Letters A/B here are gap names,
not the historical pilot/fact presentation names.

N is the printed position of the number originally serving the queried
platform, D that of its destination letter: 0 first, 1 second, even
after reassignment. Separately, site 00/01/10/11 means upper first,
upper second, lower first, lower second. Use physical positions, not the
pilot-relative flips. The first train's letter distance to the queried
fact is invariant (17 above, 25 below); the second train's moves 4→5
above and 12→13 below. Both the spacing between trains and the grouping
of text change as well.

## Decision readout

For 64 platform-in-log instances per site, ND and route, retain A and B,
paired gains/losses and signed changes. Primary: **upper first** in
Workspace. At both fixed values of N report Δgap(D) = B − A and
Δgap(1) − Δgap(0); also compare inline and Workspace minus inline on
identical items. Preserve both D levels, both fixed N contrasts and their
equal-weight mean. Use first-token and bare correctness, literal lowercase
plus EOS, first-step full-vocabulary target and neighbor mass, best-case F
and pooled G target-minus-neighbor gaps. Keep ties, aliases, caps, extra
text and all changes in case. Inspect four distinct words, ID families,
and jointly untied cases secondarily, not as replacement denominators.

Pair both ordinals on the same platform. For target margins h1 and h2
record cue = (h1+h2)/2, preference for word two = (h2−h1)/2 and their
weaker margin min(h1,h2). Also check how often the same word wins twice,
how many first-word repairs keep the other word correct, and vice versa.
Keep both inner sites, lower-second persistent misses, stable bystanders
and before/after edits visible. Count each intersection with its components.

A selective improvement at D second with the first level and siblings
preserved would prioritize the nearby repeated-letter context. A similar
shift at both D levels suggests a wider layout effect. Keep harm, mixed
effects or persistence explicit. No attribution to pure distance, hidden
mediation, long-range behavior or generalization: 32 overlapping logs,
four ID families and 16 edits. Do not tune a prompt or loss, change
thresholds or start X2 based on these exposed data. Old FAIL · winner
none · non_regression NOT_ESTABLISHED.
