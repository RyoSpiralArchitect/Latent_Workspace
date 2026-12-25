# After the fact-only contrast: what X2 should protect

[Results](README.md) · [literal examples](READING.md) ·
[existing X2 design](../../../docs/v27/X2_ADDRESS_01.md)

**Prefer a position-robust ordinal readout over a stronger preference for
either edge.** This is an interpretation of an original-only diagnostic.
It does not change the X2 curriculum, optimizer, threshold or admission.

## Three different failure modes

1. **The ordinal moves scores without winning.** For direct Workspace,
   58 of 64 platforms showed a positive ordinal contrast at both rows
   by both pooling methods. Of those, 37 still missed at least one of
   the four answers. Six more did not even have a positive contrast in
   both rows. Counting only the sign would conceal most failures.
2. **Fixing one answer can move the error next door.** Among the 22 pilot
   direct losses, 17 recovered both words in the reversed presentation,
   three repeated the newly inner word and two stuck with the same
   word. Count a paired success only if both ordinals remain correct
   across both presentations. Keep the 21 Workspace four-answer successes
   visible (20 shared with inline and one unique), not just the 43 failures.
   A positive F against the neighbor is not a full-vocabulary or EOS win.
3. **A good choice can be followed by an unwanted explanation.** In the
   79 matched train questions, Workspace exceeds inline for first-token
   success across both orders (63 vs 58) but trails it on bare answers
   (55 vs 58). The eight differences are on one exposed layout. Keep
   literal suffixes, EOS and case separate; a stop intervention could
   hide a symptom without improving retrieval. Do not force EOS, mask
   the vocabulary or count first-only answers as successes.

## Smallest remaining order control, if separately approved

Use the [already frozen four presentations](../v27_x2_design01_20261219/STATION_ORDERS.json).
The current [partial audit](ORDERS_PARTIAL.json) has 1,280 of 2,560
keys. The 128 composed fact-order pairs per view observed so far have
71 inline and 63 Workspace bare successes on both sides. **Zero** of
256 train-order pairs per view are observed, not 256 failures.

Only the missing 1,280 responses would be needed, all on the same original:
reverse train lines at each of the two fact orders, leaving everything
else fixed. Per view: 128 link, 256 direct, 256 composed. Reuse previous
responses only with exact prompt, raw body, route and decode parity.
No new call is authorized here.

- At each train order separately, repeat the identical direct inner-minus-
  outer contrast, the four-corner cue check and the two-ordinal literal
  scores. Keep frame, direction, tie and alias splits. For the same train
  and fact, compare train order without moving the fact. Preserve the
  train-to-platform answer as a control.
- If the direct penalty follows the fact at both train orders, keep
  ordinal selection across positions as the first learner target. If
  reversing the train lines strongly shifts even **direct** answers, the
  entire presentation is implicated; isolate that before inferring a
  binding deficit. If direct is stable and only composition breaks, look at
  train-to-platform routing. If explanations cluster at one corner, test
  stopping separately on an independent panel.
- Separately acquired sessions remain a confound. Do not use a difference
  across sessions as proof of mediation. These logs stay exposed.

## Boundaries for an eventual learner

The [X2 position reader](../../../scripts/v27_x2_position_pairs.py)
has 128 input pairs (64 edited, 64 stable) across 32 windows. Both sets
of lines reverse **together**, and teacher-forced EOS is not a generated
suffix. In particular, the original Station contrast is not an effect of
X2. Do not subtract ordinal observations at different updates to manufacture
a fixed-weight pair.

If X2 is later admitted, keep the existing dose and two independent
starts, and measure ordinary first choices, F/G and stable bystanders
at both layouts. Score actual free replies and exact + EOS separately
on an independent, balanced, fixed-weight evaluation. Cross both training
arms with both evaluation routes and the original body. Preserve bystander
damage and already-correct cases. Do not reward inner or outer words,
target a specific Mistral layer or add an auxiliary loss on this evidence.

Still required: an explicit decision on the [calibration hold](../../../docs/v27/FT_BRIDGE_01.md),
independent evaluation, source qualification, CPU/CUDA update and restart
parity, and resources for saved bodies. No weights, FT, new train order,
user-facing release or change of the old FAIL / none / NOT_ESTABLISHED.
