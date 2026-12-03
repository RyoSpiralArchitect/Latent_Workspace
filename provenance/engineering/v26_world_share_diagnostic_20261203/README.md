# Is the V26 world-gradient-share disparity a larger world numerator?

**No, not in the recorded sums.** From the [training terminal](../v26_phase_b_training_terminal_20261203/README.md),
the frozen share ratio B/A is **6.8387**. Each arm saw the same 2,259 rows in
the same 32 windows (636 world, 87 preservation, 1,536 distillation).
The world sum of squared row-gradient norms is **114,741.35 at A**, **110,059.53
at B**. The world share is 1.346% at A but 9.204% at B: a fraction depends on
its denominator. The frozen `WORLD_DOMINANCE` condition is met; this is a flag
for interpretation, not a depth verdict or permission to modify training.

| Inclusive updates | A: world share | B: world share |
| --- | ---: | ---: |
| 1–8 | 20.19% | 15.83% |
| 9–16 | 0.26% | 4.13% |
| 17–24 | 13.89% | 1.57% |
| 25–32 | 1.37% | 1.58% |

The largest row norm in **both** arms occurs at update 11, zero-based row 9,
on the same OASST preservation example. It contributes **90.24% of A's entire
sum** versus **5.68% of B's**. Window preclip norms at that update were
2,773.77 vs 280.39 and recorded clip coefficients 0.000361 vs 0.003566.
As a diagnostic, subtract each aligned row once from the *accounting sums*
in both arms. The world-share ratio still exceeds 2 in **2,258/2,259**
leave-one-out summaries. Leaving out this one pair yields **0.7077**.
All rows were actually trained on; the registered all-row value is unchanged.
This post-hoc influence calculation is not a counterfactual training run.

**Interpretation limit:** sums of squared row norms ignore gradient directions;
they are not the proportion of the optimizer update caused by world, CE or KL.
The preservation row has both CE and KL. Their logged scalar losses do not tell
which component produced its gradient, or which parameters were affected.
The no-memory row following ten diverging updates is not an isolated
intervention on the cut. Neither trajectory shows what a different seed would do.

**V27 consequence:** do not increase/decrease the world loss on this flag alone.
First check the completed passage and retention readouts. If retention or
passage learning breaks selectively, identify concentrated base-correct losses.
If that would change the next spend, preregister a small within-window probe:
one matched state, the named row and ordinary preservation controls, separate
CE/KL gradient norms, alignment and contributions by layer, with clipping
reported separately. Step-11 pre-update weights are not among the two finals;
exact attribution at that point would require an explicitly budgeted matched
replay. A probe on final weights must be called a **final-state** probe.

[RESULT.json](RESULT.json) records every eight-update bin, the paired extrema
and all-row leave-one-out summary. To reproduce from the compact local
terminal bundle, run `python3 -B replay.py --verify` in this directory.
The [script](replay.py) binds all 64 step digests to the pinned original
terminal, checks aligned keys/tokens/objective roles, recomputes the frozen
statistics exactly, then performs the descriptive regroupings. No checkpoint
loads, model calls or training were needed.
