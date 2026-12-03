# V26 main SQuAD: matched change versus absolute endpoint

This report separates **change from the original model at the same read
cut** from **the final score reached**. The same 1,000 questions from
48 articles are used throughout. No new text was generated. This is an
own-cut readout: unlike [BoolQ](../v26_paired_boolq_20261203/README.md),
the trained SQuAD bodies were not both read at both cuts. A comparison
of B read at 8 and A read at 4 changes the read cut as well as the body.

## Cut-4 result

Correct-passage answers improved from **.4075 to .4458 mean token F1** and
from **900 to 914/1,000** containing a whole reference span. The F1 gain
still exceeds the gain on empty memory; the containment gain over empty
does not separate from zero. The larger right–wrong separation is partly
a drop on *wrong* passages: those answers contained the original gold in
69 cases before training, but only 13 after. The wrong route uses a
different article while retaining the original question's references;
a low score there is not itself a quality or answerability judgment.

| A@4 minus original@4; score points [95% paired article interval] | Token F1 × 100 | Contains, percentage points |
| --- | ---: | ---: |
| Right | +3.83 [2.73, 4.86] | +1.40 [0.09, 2.87] |
| Wrong | −2.60 [−3.24, −2.03] | −5.60 [−6.82, −4.39] |
| Empty | +1.43 [0.96, 1.99] | +0.40 [−0.72, 1.47] |
| Right minus wrong, change | +6.43 [5.33, 7.52] | +7.00 [5.24, 8.74] |
| Right minus empty, change | +2.40 [1.08, 3.57] | +1.00 [−0.61, 2.77] |

Right, wrong and empty are paired on question, not three independent
samples. Exact match was 49→70 / 1,000 on the right. See the [generation
analysis](../v26_generation_delta_20261203/README.md) for changes within
questions, answer lengths and gold-assisted boundary diagnostics. Exact
match is descriptive here; containment is the registered format check,
not a replacement for primary token F1.

## Method and custody

- The [unchanged criterion](../../../configs/v26/PHASE_B_CRITERION_01.json)
  and [native statistics](../../../src/latent_workspace/depth_decision.py)
  use one shared set of 10,000 article-cluster draws (seed vector
  `[20261202, 1]`), keeping all questions and all routes in each sampled
  article together. The registered right gain and right–wrong gap gain
  are expressed above in original score points; the file also retains the
  native scaled values (frozen-host G=.344786 for F1 and .715 for contains).
  Wrong gain, empty gain and right–empty statistics are post-hoc, using the
  same article draws. These intervals describe variation across articles,
  not across independent training runs.
- [Offline replay](replay.py) checks original stream and [terminal
  hashes](../../pilots/v26_depth_sweep01_20261201/furnace/raw/FINISHED.json),
  sealed inputs and per-body [transfer receipts](../v26_generation_delta_20261203/),
  complete keys, trained cut/step/checkpoint, decoding settings and matched
  tokenized route lengths. It recomputes each included answer and all three
  scores from decoded text and the original golds. Per trained body, there
  are five continuations per question (5,000 generations, not 5,000
  independent questions). The shared original comparison contributes
  7,000 distinct relevant cells across the two cut positions and three
  common anchors, out of 17,000 original cells across all depths.
- To verify the [cut-4 receipt](RESULT_A.json) from the repository root:
  `python3 -B provenance/engineering/v26_paired_squad_20261203/replay.py --arms A`.
  For the joint projection use `--arms AB` after both closed streams are
  available. Add `--record` only to create a missing result; existing
  receipts are never replaced. A downstream stream opening certifies that
  the relevant main output closed; that does not certify a whole-arm terminal.

Main development questions only. No reserve, new inference, judge pass,
cross-seed estimate, public release, or joint-gate decision. Historical
**FAIL / winner: none / non_regression: NOT_ESTABLISHED** is unchanged.
