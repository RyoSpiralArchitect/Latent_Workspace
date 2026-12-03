# V26 BoolQ: more gain from cut 8's weaker start, not a higher own-cut endpoint

On all **3,270 identical main BoolQ questions (2,938 passage groups)**, the
cut-8-trained body B gained 114 correct answers at its own read boundary;
cut-4-trained A gained 43 at its own. B nevertheless ended **70 answers
below A** at the respective training boundaries. Holding the *read*
boundary fixed reverses that ordering on right passages: B is 23 ahead at
cut 4 and 115 ahead at cut 8. The own-cut comparison changes both the trained
body and its read boundary; it is not a matched comparison of bodies alone.

| Body / where the passage is read | Right correct | Wrong correct | Empty correct |
| --- | ---: | ---: | ---: |
| Original, cut 4 | 2,715 | 1,936 | 2,177 |
| Original, cut 8 | 2,574 | 2,115 | 2,177 |
| A (trained at 4), read at **4** | 2,758 | 1,652 | 2,182 |
| A, read at 8 | 2,573 | 1,892 | 2,182 |
| B (trained at 8), read at 4 | 2,781 | 1,594 | 2,200 |
| B, read at **8** | 2,688 | 1,754 | 2,200 |

The empty route is the same no-memory prediction for a body, not a second
observation at the other cut. Each nonempty cell above uses the same question
under its specified passage; counts are not independent samples.

## Registered BoolQ contrasts

| Main BoolQ comparison | Percentage-point change [95% passage-cluster interval] |
| --- | ---: |
| Right gain over original, A at 4 | +1.31 [+0.47, +2.13] |
| Right gain over original, B at 8 | +3.49 [+2.38, +4.58] |
| B minus A, right gain over respective original | +2.17 [+0.95, +3.40] |
| B minus A, absolute right endpoint | −2.14 [−3.21, −1.07] |
| Original cut 8 minus cut 4, right endpoint | −4.31 [−5.45, −3.17] |
| B minus A, change in right–wrong gap from respective original | +4.53 [+2.51, +6.54] |
| B minus A, absolute right–wrong gap | −5.26 [−6.79, −3.75] |

The original deficit of 141 questions shrank to 70: −141 + (114 − 43) = −70.
These are the registered *statistics* for one complete task, replayed with
the unchanged [criterion](../../../configs/v26/PHASE_B_CRITERION_01.json)
and [native statistical function](../../../src/latent_workspace/depth_decision.py),
not a new evaluation of any joint gate. Raw percentage points invert the
official frozen-host scaling (G = 594/3,270); full-precision scaled and raw
intervals are in the [result](RESULT.json). The 10,000 paired resamples
use the original seed and passage-group definitions. They quantify variation
across passages, **not** across training seeds. The following class and
crossed-read breakdowns are descriptive, not new registered hypotheses.

## What drives the larger gap?

- At B's own depth, right improved by 114 (216 repaired, 102 lost), wrong
  lost 361 (248 repaired, 609 lost), and empty gained 23. Therefore **361
  of the 475** additional net answers of right–wrong separation (76.0%)
  are attributable arithmetically to *lower wrong-passage accuracy*. The
  extra right advantage over empty was 91 questions (+2.78 pp). Neither
  accounting identity proves how the network arrived there.
- The 2,033 gold-Yes and 1,237 gold-No questions moved differently. With
  the right passage B gained **107 Yes / 7 No** correct; with a wrong passage
  it changed by **−582 Yes / +221 No**. Consequently B said Yes *more* often
  on right passages (1,863→1,963), but *less* often on wrong passages
  (1,696→893). The global-bias explanation is insufficient. In contrast,
  A's own right gain decomposes into −7 Yes / +50 No; its wrong change is
  −448 Yes / +164 No. An unrelated source is not automatically a true No.
- B improves on A at **both fixed read cuts** on right passages, but also
  loses correct answers on wrong passages at both (−58 at 4, −138 at 8).
  The best observed crossed right count (B read at 4) is an exploratory
  route, not a replacement for the prespecified B-at-8 endpoint.

### Where the aggregate right–wrong sign hides a reversal

Within each gold class, subtract the control's number correct from the
right-passage number correct on the very same questions. Counts are
**gold Yes / gold No** (2,033 / 1,237 questions respectively):

| Body and own read cut | Right minus wrong | Right minus empty |
| --- | ---: | ---: |
| Original @4 | +740 / +39 | +402 / +136 |
| Cut-4 FT @4 | +1,181 / **−75** | +386 / +190 |
| Original @8 | +313 / +146 | +240 / +157 |
| Cut-8 FT @8 | +1,002 / **−68** | +297 / +191 |

In both trained bodies the aggregate right–wrong advantage is driven by
gold-Yes questions. For gold-No the other-source passage actually yields
*more* correct No answers than the right passage. Yet the right passage
outperforms **empty for both gold classes**. That is consistent with
irrelevant evidence inducing a No default, not evidence that the right
passage is universally detrimental on No items. This post-hoc algebra uses
the [A](../v26_passage_eval01_20261203/MAIN_BOOLQ_A.json) and
[B](../v26_passage_eval01_20261203/MAIN_BOOLQ_B.json) verified confusion
counts; it does not say that an unrelated passage entails the reference No.

### Were the right-passage repairs also possible with no passage?

Use the *same item* under three conditions: right, empty Workspace and
closed book. For the 216 cut-8 cases repaired on the right, **148** still
had both no-passage answers wrong **before and after** FT. Conversely, 21 of
the 102 right losses had both anchors wrong throughout: previously only
the right route among these three answered correctly, and it lost that
ability on this item. At cut 4 the corresponding counts are **84/113**
right repairs and **29/70** losses. Thus a subset of the right gains cannot
be accounted for by a simultaneous correction of the unconditioned answer.
This does not prove the model bound the right *fact*: the right passage
changes many tokens, and output thresholds can also change. The fixed-question
fact-swap and same-vocabulary lure remain necessary.

The [full three-route table](ANCHOR_TRANSITIONS.json) retains all 3,270
items in disjoint transition cells per trained body. Empty and closed are
two controls on the same question, not extra samples. The summaries are
overlapping slices of these cells; do not add their totals. Reproduce with
`python3 -B provenance/engineering/v26_paired_boolq_20261203/anchor_transitions.py`.

No new generations, checkpoint manipulation, G0 reconstruction, winner,
non-regression claim or reserve use. The registered all-task decision also
requires SQuAD, replication and preservation. The next discriminating
diagnostic is whether the *same question* with answer-changing evidence,
irrelevant evidence and no evidence produces the appropriate answer or
Unknown, without false abstention on answerable cases.

**Replay:** `python3 -B provenance/engineering/v26_paired_boolq_20261203/replay.py`
from the repository root. Requires the hash-pinned Phase A input bundle
alongside the [closed generated-answer evidence](../v26_generation_delta_20261203/README.md).
The [script](replay.py) checks the source hashes, label and native-logit
scoring, all route keys, matched token counts and unique question/passage
denominators. Its `--record` mode is exclusive; the default is a byte-wise
replay against the saved JSON.
