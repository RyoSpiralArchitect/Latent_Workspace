# V27 development target: distinguish a contradiction from missing evidence

The target is **selective use of evidence**, not a bigger right-minus-wrong
score. When evidence answers the question the reader should track the fact;
when the source is unrelated it should be possible to say *unknown*, rather
than systematically answering No. Deliver the span alone when asked to copy,
without making ordinary explanations and writing shorter indiscriminately.
This is a research target, not a new V26 gate or authority to train.

## What changed on real V26 outputs

| Contrast on identical questions | Observed result | What it rules out / leaves open |
| --- | --- | --- |
| [BoolQ, 3,270 questions](../../provenance/engineering/v26_passage_eval01_20261203/README.md) | Right +43 correct, wrong −284, empty +5. On wrong passages 612 fewer Yes; 448 of those net lost Yes were true Yes. | A broader right–wrong gap does not identify better reading. Right–empty still improves by 38. On the *same* cut-4 body, reading at cut 8 gives −1 right vs its frozen control: boundary choice matters descriptively, but this is not the cut-8-trained model. |
| [Both FT bodies on the same BoolQ items](../../provenance/engineering/v26_paired_boolq_20261203/README.md) | At its own cut, B gained 114 right, lost 361 wrong, and gained 23 empty. On gold-No the trained right passage beats empty by 190 (A) or 191 (B), but loses to wrong by 75 or 68. | Wrong-passage accuracy can increase on No items without new evidence. B gains more from its own baseline but ends 70 right answers behind A at their own cuts. Comparing bodies at a *fixed* read cut instead favors B by 23 at 4 and 115 at 8. Do not promote a depth from the endpoint or the gain alone. |
| [Generated SQuAD, 1,000 questions × five routes](../../provenance/engineering/v26_generation_delta_20261203/README.md) | Right exact 49→70; all 33 gains already contained a gold span; all 12 losses still contained it. Right containment gained 38 and lost 24. There are still 844 embedded-but-not-exact answers. | Better brevity contributes to exact scores; it is not the whole story. Selecting a different line or stripping a leading “Answer:” recovers no further exact answers. Do not infer natural prose quality from span length. |
| Wrong-passage free answer vs wrong-passage forced choice | On SQuAD, explicit missing-information wording rose 553→874, vs 4→5 on right passages. On BoolQ, wrong-passage Yes calls fell 1,345→733. | Compatible with treating insufficient evidence differently after FT; the literal cue is not semantic ground truth. These are different datasets/formats, not evidence that one latent “unknown” caused both. |
| [Does a missing-information response ignore the distractor?](../../provenance/engineering/v26_passage_copy_audit_20261203/README.md) | At cut 4, three of the 874 trained wrong-passage cue hits also quote eight or more tokens specific to the wrong passage. One names the church article while explaining that it does not discuss the court. | A reference miss, a quote and an appropriate-sounding abstention can coexist. Keep literal context; do not use overlap or a refusal phrase as a semantic judgment. |
| [Cut-8 SQuAD vs its frozen cut](../../provenance/engineering/v26_generation_delta_20261203/README.md) | On right passages, 128 gained a reference span, 25 lost one; 12 new exact answers originally had no gold span. However, eight-token wrong-article copying rose 7→130 (4→97 on length-matched prefixes). | Simple trimming cannot explain the newly present reference words. Strengthening literal copying everywhere could also propagate text from the wrong record. Probe factual edits versus same-word wrong-record lures before choosing a copy or evidence-sufficiency change. |
| [Training gradient concentration](../../provenance/engineering/v26_world_share_diagnostic_20261203/README.md) | The cut-8 world-gradient share was 6.84× larger, but its world numerator was slightly smaller. One cut-4 retention row accounts for 90.24% of the denominator. | Do not rebalance the world objective based on this ratio alone. Only inspect CE vs KL gradient alignment/clipping if the preservation run points to a relevant failure. |

## Discriminating tests before changing the learner

The [shared-question design and first-learner decision](SHARED_QUERY_AND_FIRST_LEARNER.md)
separates repairs where the original already mentioned the target from those
where it did not. It works through how to test one record edit on three different
questions, with a fixed cut and a separate check on when to abstain. The new
gate-log example is a tokenizer-tested design, not a queued run or a result.

The [closed world-bank pair analysis](../../provenance/engineering/v26_preservation_outcomes_20261203/WORLD_GROUPS.md)
puts a number on the first distinction: the original, cut 4 and cut 8 got
**both** answers on edited facts exactly right in 4, 11 and 6 of 16 groups
on the latent route (13, 14 and 14 inline). The original's latent replies were
read at cut 4 only, so the comparison with cut 8 also changes read depth. An abstention becoming the correct
entity and an already-correct entity losing its prefix can both repair exact
match. Inspect these separately in the new diagnostic; do not infer a reader
boundary or general ability from this count. An [offline role reader](../../provenance/engineering/v27_diagnostic_closed_20261204/README.md)
can replay the free answers and patch controls after a V27 role closes; the reader's
synthetic tests are not diagnostic results.

1. [Free answers under matched inputs and random seeds](FREE_GENERATION.md):
   both word orders/paraphrases must track a changed fact in the correct
   direction, and unrelated/empty evidence permits Unknown. Separate short
   QA performance from literal outputs on open-domain writing, explanation,
   instruction following, and numerical reasoning. Report both repairs and
   regressions, cap/EOS, and unparsed responses, not just length or preference.
   In the current authored probes a swapped assignment supplies the intended
   No, but does not always explicitly rule out the queried assignment.
   [Report literal Unknowns and false abstentions](../../provenance/engineering/v27_answerability_posthoc_20261203/README.md);
   the [worked explicit-negation control](EXPLICIT_NEGATION_FOLLOWUP.md)
   is a proposed new test, not a relabeling or a queued run.
2. [Mechanistic readout](MECHANISM.md): monitor the final question token, with
   the query identical until the reader join. Compare the **unpatched**
   answer margins on both assignments within the right and wrong records.
   The sealed patches test two different edits: reversing the assignment
   **within the right record**, and switching right ↔ wrong record **at
   fixed assignment**. They do not reverse the assignment **within the wrong
   record**. Self and terminal donor swaps validate the instrument; neither
   they nor the largest intermediate shift identifies a fact-selective layer.
3. Check the full [preregistered V26 paired readout](../v26/V27_BRANCHES.md):
   both trained arms, main/replication separated, paired ordinary capability
   and a matched direct-vs-reasoning comparison. The v1.0 reserve stays closed.

| If the **completed** development panels show … | Single next V27 factor to test |
| --- | --- |
| Inline follows edited facts while native right does not. | Inspect the measured right-record assignment patches and fixed-assignment record switches separately. If choosing a reader boundary depends on fact-versus-lure transfer, first test the missing wrong-record assignment swaps on new development families; do not select that boundary from this run. |
| Right tracks fact and paraphrase, but irrelevant records induce No rather than Unknown, with ordinary behavior retained. | Compare explicit evidence-sufficiency supervision on/off at the **same depth and exposures**. Keep factual Yes and factual No balanced. Inspect false abstentions on answerable questions. |
| The right span is already present but the requested boundary is missed, while copying instructions fail relative to prose instructions. | Add one **instruction-conditional** span-copy factor. Test extract-only vs explanation on the same content; do not globally penalize length. |
| Ordinary explanations, MMLU reasoning, or writing decline, though short answers look better. | Hold the reader fixed. Locate base-correct losses and test a preservation/length factor before scaling. If effects are inconclusive, add fresh probe families, not an automatic longer FT. |

All intervals and historical status stay as registered. This packet does not
declare a depth winner, demonstrate non-regression, or release weights.
