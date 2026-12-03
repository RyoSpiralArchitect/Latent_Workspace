# V26 trained passage readout — staged handoff (not a depth verdict)

The primary evaluation is one sealed Furnace dispatch at
`861c8eac2bb78ef25c626c27afbe2006860ee94b`, after independently verifying
both original step-32 bodies and [publishing the training receipts](../v26_phase_b_training_terminal_20261203/README.md)
to the Mac and Furnace Git records. Half-measured routes do not count as a
completed arm. The historical FAIL, winner none, and non-regression
NOT_ESTABLISHED stand. No V27 training, release-reserve evaluation or judge call.

## First closed trained endpoint — cut 4, main BoolQ

On the **same 3,270 questions**, the correct-passage score improved by 43
net correct answers. The separation from a fixed wrong passage from a different source
increased much more, but **284 of the 327 net additional answers of separation
(86.9%) came from worse accuracy on the wrong-passage control**. This is a
descriptive decomposition, not a fraction of behavior causally explained.

| Presentation | Original Mistral correct | Cut-4 FT correct | Repaired / lost | Change (pp) |
| --- | ---: | ---: | ---: | ---: |
| Right passage in Workspace, cut 4 | 2,715 | 2,758 | 113 / 70 | +1.31 |
| Wrong passage in Workspace, cut 4 | 1,936 | 1,652 | 177 / 461 | −8.69 |
| Empty Workspace | 2,177 | 2,182 | 76 / 71 | +0.15 |
| Closed, no Workspace | 2,186 | 2,203 | 59 / 42 | +0.52 |
| Inline passage | 2,780 | 2,790 | 43 / 33 | +0.31 |

The right–wrong gap went from 779 to 1,106 net correct (+10.00 pp);
the right–empty gap increased by only 38 (+1.16 pp).
Wrong-passage Yes predictions fell from 1,345 to 733: 448 fewer true Yes
and 164 fewer false Yes. Right-passage Yes fell only from 2,046 to 1,989
(7 fewer true Yes and 50 fewer false Yes); empty Yes increased by 13.
Thus the movement toward No is especially large *under the distractor*,
not a model-wide drift of comparable size. On the stricter pattern “right
correct, wrong and empty both incorrect,” 509 became 519 (120 items gained
the pattern; 110 lost it). This does not establish that the model checks
whether a passage is relevant or understands an edited fact.

As a **post-hoc diagnostic** (no fitted threshold), rank the questions by
the recorded Yes-minus-No logit. AUROC is the fraction of gold-Yes/gold-No
pairs in the right order, counting ties as half. On right passages it rose
from .9027 to .9202; on wrong passages it fell from .6823 to .6431; on
empty Workspace it changed from .7280 to .7345. A single uniform shift of
the decision threshold would leave these rankings unchanged. It therefore
does not fully explain the distractor behavior, even though No became much
more frequent. These are descriptive within-panel estimates, not
confidence bounds or new acceptance thresholds. [Raw-logit audit](margin_audit.py)
(`python3 margin_audit.py A`); all 14 route/model rank statistics were also
recomputed independently with a separate implementation.

In the pre-existing length split the absolute right-route improvement was
+36/1,685 for passages of at most 128 tokens and +7/1,585 above that length;
length is not isolated from item difficulty. At the crossed read position
(the **same cut-4-trained body**, read at cut 8), right was −1 and wrong −223
relative to the frozen cut-8 readout. This is **not** the cut-8-trained arm.

[All counts and transitions](MAIN_BOOLQ_A.json) /
[original trained score stream, losslessly compressed](furnace/closed_main_boolq/arm_A.jsonl.gz).
This closed substream has no uncertainty interval or qualification verdict of
its own. SQuAD, the other trained arm, independent replication and ordinary
capability retention cannot be inferred from it.

## Execution and replay

- [Qualification transfer](furnace/qualification/TRANSFER.json): CPU 401/401
  and CUDA 401/401; no skips, errors or failures. CPU isolation passed.
- [Original-host sentinel](furnace/base_sentinel/raw/base_sentinel/SENTINEL.json):
  256/256 BoolQ records and 64/64 SQuAD records reproduced Phase A exactly
  (including full-logit hashes or greedy answer token IDs, as applicable).
  This validates measurement continuity, not either trained checkpoint's quality.
- Main readout per trained arm: the **same 3,270 BoolQ questions** under closed,
  inline, empty, right and wrong passages (right/wrong also crossed at both
  depths), and **1,000 SQuAD questions** under the own-cut conditions. The
  distinct replication panel has 742 BoolQ and 1,000 SQuAD questions. Source
  [plan](../../../configs/v26/PASSAGE_EVAL_01.json). The primary does not
  select the better arm independently of the preservation and completeness gates.
- Conditional next steps: [V27 diagnostic forks](../../../docs/v26/V27_BRANCHES.md),
  [where the gradient-share ratio came from](../v26_world_share_diagnostic_20261203/README.md),
  [separate preservation evaluation](../../../docs/v26/SECONDARY_PRESERVATION_01.md).

Canonical Furnace output:
`/home/ryospiralarchitect/spiralreality/SpiralReality/latent-v26-passage-readout01-20261203`.
Process group: `ltws-v26-passage01-20261203`. Inspect the existing journals;
do not restart, fill in missing cells or change the rule. The [recovery utility](recover_stage.py)
retrieves selected closed files and verifies transferred hashes against terminal
manifest entries. The [complete-BoolQ interim utility](closed_boolq.py) can
report a single closed 22,890-cell trained stream before other tasks close;
it does not bootstrap, choose a winner or authorize a new training branch.

The interim reader checks source identity, exact restore, the start of the
next task, and two matching SHA-256 reads of the complete closed stream
across transport. It archives the unmodified score lines on the Mac as gzip;
after an arm closes in full, its own terminal manifest remains authoritative.
Use `python3 closed_boolq.py --replay A` (or B) in this directory to replay an
archived result without contacting the Furnace. Counts include paired repairs
and losses, predicted yes by gold label, and the pre-existing ≤128 vs >128
own-passage-token split. The same frozen model compared to itself and a mock
always-yes response are controls for the reporting code, not model results.

## Complete cut-4 passage role

The [arm terminal](furnace/arm_A/raw/arm_A/FINISHED.json) closed successfully
with all **7,000** greedy generations, exact native weight identity, and all
four main/replication streams. [Transferred files](furnace/arm_A/TRANSFER.json)
were matched to the on-host digests and the terminal manifest. On the separate
replication panel, right vs wrong was **644/742 vs 365/742** correct for
BoolQ, and **.4121 vs .0161** mean F1 on 1,000 SQuAD questions (containment
872 vs 4, exact 80 vs 0). These are within-checkpoint endpoint contrasts, not
an estimate of FT gain on the replication panel, which lacks corresponding
original-model responses. [Replay](../v26_paired_read_boundary_20261203/replication.py)
or inspect [the main generated-answer pairs](../v26_generation_delta_20261203/README.md).

## Cut 8: both main streams closed, not a whole-run verdict

The [22,890 BoolQ cells](MAIN_BOOLQ_B.json) and [5,000 scored SQuAD
continuations](../v26_generation_delta_20261203/TRANSFER_B.json) are closed
and have been replayed. See the [same-question BoolQ
comparison](../v26_paired_boolq_20261203/README.md), [paired SQuAD
article intervals](../v26_paired_squad_20261203/README.md), and [64 literal
matched answers](../v26_matched_reading_20261203/READING_AB.md).
These substream receipts do not substitute for the cut-8 replication,
primary dispatcher, separate preservation or mechanism diagnostics.
