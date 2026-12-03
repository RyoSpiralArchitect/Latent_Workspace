# V26 main SQuAD: matched change versus absolute endpoint

**Cut 8 gained more from its weaker start, but ended within 0.002 mean
token F1 of cut 4 and contained the correct span on 14 fewer questions.**
The same 1,000 questions from 48 articles are used throughout. No new
text was generated for this analysis. This is an
own-cut readout: unlike [BoolQ](../v26_paired_boolq_20261203/README.md),
the trained SQuAD bodies were not both read at both cuts. A comparison
of B read at 8 and A read at 4 changes the read cut as well as the body.

## Both arms: relative gain is not the endpoint

| Body and read cut | Right F1 | Wrong F1 | Empty F1 | Contains: right / wrong / empty, each of 1,000 | Right exact, of 1,000 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original @4 | .4075 | .0593 | .1259 | 900 / 69 / 200 | 49 |
| A (cut-4 FT) @4 | .4458 | .0333 | .1402 | 914 / 13 / 204 | 70 |
| Original @8 | .3588 | .1024 | .1259 | 797 / 149 / 200 | 25 |
| B (cut-8 FT) @8 | .4477 | .0443 | .1386 | 900 / 30 / 201 | 82 |

| Own-cut comparison; same questions, [95% paired article interval] | F1 points (× 100) | Contains (percentage points) |
| --- | ---: | ---: |
| A right gain from original @4 | +3.83 [2.73, 4.86] | +1.40 [0.09, 2.87] |
| B right gain from original @8 | +8.89 [7.45, 10.23] | +10.30 [7.67, 13.10] |
| Right gain: B minus A | +5.06 [3.71, 6.42] | +8.90 [6.08, 11.71] |
| Frozen right endpoint: original @8 minus original @4 | −4.87 [−6.12, −3.57] | −10.30 [−12.95, −7.81] |
| Final right endpoint: B minus A | +0.19 [−0.64, 1.13] | −1.40 [−2.39, −0.40] |
| Gain in right–wrong separation: B minus A | +8.28 [6.58, 9.91] | +15.20 [11.50, 18.89] |
| Final right–wrong separation: B minus A | −0.90 [−1.91, 0.18] | −3.10 [−4.20, −1.98] |

At cut 8, averaging token overlap gives a final score close to A's; the
interval spanning zero does **not** establish equivalence. Containment is
lower despite 12 *more* exact matches than A. These metrics describe
different properties: F1 rewards partial overlap, containment requires
a whole reference inside the answer, and exact requires the normalized
answer to match in full.

The gain on B's right passage is not simply a side effect of lower
wrong-passage scores. Relative to original @8, **wrong** fell 5.82 F1
points [−6.74, −4.94] / 11.90 containment points [−14.38, −9.51];
**empty** rose 1.27 [0.63, 1.93] / 0.10 [−1.47, 1.53]. The **right–empty
gap grew** by 7.62 [5.96, 9.12] / 10.20 [7.16, 13.50]. Thus 102 out of
B's net 103 additional right-passage containment successes remain after
subtracting the empty-route change. This is a difference of paired
net counts, not a count of 102 individually identified success stories.
The full [paired receipt](RESULT_AB.json) includes the corresponding
right–empty contrast and intervals for all four model/metric comparisons.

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
  For the [joint projection](RESULT_AB.json) use `--arms AB` with both
  [A](../v26_generation_delta_20261203/TRANSFER_A.json) and
  [B](../v26_generation_delta_20261203/TRANSFER_B.json) closed streams.
  Add `--record` only to create a missing result; existing
  receipts are never replaced. A downstream stream opening certifies that
  the relevant main output closed; that does not certify a whole-arm terminal.

Main development questions only. No reserve, new inference, judge pass,
cross-seed estimate, public release, or joint-gate decision. Historical
**FAIL / winner: none / non_regression: NOT_ESTABLISHED** is unchanged.
