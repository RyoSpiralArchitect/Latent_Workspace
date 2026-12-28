# Secondary check · preference before the reply

This check was specified during W collection and before reading trained
outputs. It uses only the first-step scores already collected. It is not
a change to the [frozen comparison](PLAN.md) or an additional trial.

A reply can remain wrong even when its requested word becomes more
likely. Conversely, making a reply shorter can change bare accuracy without
changing the probability of either word. Inspect the first **unforced**
step of each direct and composed question, all layouts, both ordinals and
both teaching contrasts against O. Keep all losses. No later tokens,
threshold, normalization change, tuning or conditioning on success.

Let A and B be the requested and adjacent words of the addressed booth.
Each event includes its lowercase and title-case IDs. Let a be the
requested spelling. From the same 32,768-way first vector:

1. **Row cost** = −log P(A or B). This includes competition from the
   other booth, names, labels and all other IDs. It measures first-token
   concentration, not whether an internal retrieval operation succeeded.
2. **Slot cost** = −log P(A | A or B). This depends only on the two
   words and their two cases. A gain in one slot can mask a loss in
   the other, so compare paired ordinals as well as their means.
3. **Case cost** = −log P(a | A). Compute it in the printed direction,
   which is not always lowercase. The first two terms sum to the loss
   for either correct spelling. All three sum to the printed-ID loss.

Use the archived full-vocabulary `pair_mass` and the signed logit gaps.
This is the chain rule, not a causal decomposition. Report nats per
question, matched mean changes and counts moving in either direction.
Also keep the subset where the actual first ID did not change as a
descriptive probe, **not** an alternate evaluation cohort. Use no other
baseline to pick an answer. Tiny floating-point differences in softmax
sums are documented in the [independent audit](CROSSCHECK.json).

[Computation](preference.py) · [Results](PREFERENCE.json)
