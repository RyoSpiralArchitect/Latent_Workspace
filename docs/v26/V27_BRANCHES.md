# From V26 readout to one V27 experiment

**Question.** After the paired 32-update runs, can the *contents* of the
workspace help the model answer the same question correctly? Matching a
teacher's token distribution is not this endpoint. A trained model can also
improve by answering better without reading a passage. Keep the actual
[V26 adjudication](PHASE_B.md#readout-and-the-frozen-rule) and its flags
separate from the choice of a *next experiment*. Do not change its thresholds.

## What the host already did before FT

The [offline cell reader](../../scripts/v26_readout_decision.py) rehashes the
published Phase A terminal and each decompressed source stream. The following
are direct means on its **frozen original** Mistral, not results of V26 FT:

| Task / fixed validation items | Closed | Empty | Inline | Right / wrong at cut 4 | Right / wrong at cut 8 |
| --- | ---: | ---: | ---: | ---: | ---: |
| BoolQ accuracy, 3,270 questions / 2,938 passages | .669 | .666 | .850 | .830 / .592 | .787 / .647 |
| SQuAD F1, 1,000 questions / 48 articles | .161 | .126 | .506 | .407 / .059 | .359 / .102 |

On BoolQ at cut 4, 944 questions were correct only with the right passage
and 165 only with the wrong one; at cut 8 those counts were 590 and 131.
Thus a positive trained right-minus-wrong contrast **alone** cannot establish
that FT taught the reader anything. Wrong passages can actively mislead:
compare the right route independently with empty and closed, and track all
five absolute route scores, not just the gap.

## Gates before attributing a gain

1. Bind the two final files to their save receipts, require matched training
   exposures and fresh-process replay; use the frozen validation items,
   partner assignments and ordinary Phase A scoring. Re-score the 256 BoolQ
   and 64 SQuAD frozen base sentinel cells; report disagreements, not retries.
2. For each arm at its own cut report **absolute trained right**, **trained
   minus frozen right**, and decompose content gain as
   `(right_trained − right_frozen) − (wrong_trained − wrong_frozen)`.
   Report the corresponding empty-anchor change. Count paired improvements
   **and losses**. For BoolQ report the predicted-yes counts across
   conditions. For SQuAD keep F1, exact, containment and answer length on the
   same items. Arithmetic changes on a single trajectory are descriptive;
   apply the unchanged passage/article-cluster interval for the formal rule.
3. Keep main and replication separate. The panel comprises 742 BoolQ items
   in 667 components and 1,000 SQuAD items in 37 components. It measures a
   trained endpoint/contrast, **not** replication of a learned gain: it lacks
   frozen-host records on those items. Unscored preservation, replication,
   or other G0 inputs mean *not decided*; do not fill gaps with dev NLL or
   declare the other arm the winner. A measured preservation flag does not
   overturn the frozen development verdict; it still matters for spending.

## Prospective routing; do not open the v1.0 reserve

The [V27 diagnostic packet](../v27/BOTTLENECKS.md) connects the actual
cut-4 right/wrong generation pairs to the new matched free-answer and
residual-interchange panels. It does not alter the rule below.

The [fact-flip pilot sketch](V27_FACT_FLIP_PILOT.md) gives a concrete crossed
example: change the fact vs paraphrase it at fixed question and vocabulary,
and score both directions of the answer change. It is an option for diagnosis,
not a new gate or a dispatched experiment.

**First V26 observation informing that choice:** on the complete [cut-4
main BoolQ stream](../../provenance/engineering/v26_passage_eval01_20261203/README.md#first-closed-trained-endpoint--cut-4-main-boolq),
the correct passage gained 43 net answers, versus 284 lost on the fixed
distractor, out of 3,270. The distractor produced 612 fewer Yes predictions
(448 fewer true Yes); empty produced 13 more. A useful first distinction for
V27 is “not supported here” vs “the passage says No”: an *unrelated* passage
and an *explicitly contradicting* passage should not be treated as equivalent
evidence. The frozen V26 distractor is from another group, not a curated
contradiction. If the remaining passage and preservation results are
compatible, use the proposed matched probe before changing loss weights or
training longer. The cut-8-trained endpoint cannot be inferred from cut 4.

**Now measured directly for both trained bodies:** the [paired main BoolQ
report](../../provenance/engineering/v26_paired_boolq_20261203/README.md)
confirms that B gains more on the right passage (+114 vs +43), yet has a
lower absolute own-cut endpoint (2,688 vs 2,758). With the *read boundary
held fixed*, B instead has more right answers than A at both cuts. On
gold-No questions, right beats empty for both bodies, while wrong beats right.
This narrows the next probe to selective answering and fact binding;
it does not decide G0 or establish that either body retains broad ability.

**One fork already narrowed offline:** the frozen training-only
`WORLD_DOMINANCE` condition is met (B/A world share = 6.84), but the
[matched gradient accounting](../../provenance/engineering/v26_world_share_diagnostic_20261203/README.md)
shows the absolute sum of world-row squared norms is slightly *smaller* at B.
A single paired preservation row at step 11 accounts for 90.24% of the A
denominator. With just that pair left out of the *arithmetic*, B/A is 0.71;
no row was left out of training or of the official flag. Do not use this as
evidence that B needs less world training. If readout or preservation fails,
the more informative diagnostic is whether the CE or KL component, alignment
and clipping concentrate on a few preservation examples (see the linked
state-matching caveat). This remains separate from the passage tests below.

| What the completed readout might show | Confound worth isolating | Smallest next comparison |
| --- | --- | --- |
| Absolute right score rises vs the same frozen cut, and right separates from both wrong and empty. | Useful reading vs memorized question priors. | On fresh **development** groups, hold the question fixed and change one answer-bearing fact; include right, wrong, empty and inline; compare trained against frozen at the same cut. Inspect counterfactual answer flips, not just a lower wrong score. |
| Right-minus-wrong rises, but right stays flat or wrong alone drops. | A more distractible model vs a better reader. | Reuse paired right-only/wrong-only/empty-correct cases. Match question-only, irrelevant and conflicting passages; record both repairs and harms. Do not buy more FT on this gap alone. |
| Empty, closed and right improve together; or one BoolQ label dominates. | Prior/label or formatting shift vs dependence on evidence. | Check yes/no balance and paired label flips conditioned on gold; on fresh pairs flip the passage's answer while holding the question and lexical cues constant. |
| Inline succeeds; latent F1 or exact fails despite high containment. | Span formatting vs lost identity/binding. | Audit literal answers, span length and first wrong entity on the same IDs. If identity is wrong, test one binding/copy change; if identity is present but buried, test formatting without changing the reader. If inline also fails, fix the assay before attributing failure to transport. |
| B gains more than A from a weaker start yet ends lower, or signs vary by dataset. | Depth effect on learning vs the inherited endpoint. | Compare same-cut gains and absolute right; use the already-planned crossed BoolQ cuts (one trained weight set at both read boundaries). A draw at a different boundary is a diagnostic, not a replacement for the registered own-cut result. |
| Content improves but ordinary tasks or matched generations regress. | General drift vs a localized tradeoff. | Report base-correct losses and repaired cases separately. At fixed depth and exposure, compare one preservation change on fresh development examples before scaling. |
| Sentinel disagrees, a role is missing, or conclusions change by answer format or replication group. | Measurement/coverage, not a learner failure. | Identify the failing cell/gate. Keep missingness and the historical FAIL; use an explicitly new measurement only if it can reverse the next spending decision. |

Budget one discriminating factor at a time: comparison against a fresh
frozen host is generally cheaper than another 7B FT. Attribution to the D
objective itself requires a matched D-on/D-off training contrast; neither KL,
the route intervention, nor a depth choice identifies that cause. Only after
credible learned gain, retained ordinary behavior and explicit review of flags
should a longer V27 run be considered. **This document authorizes no run or
release.** The held reserve and old FAIL / winner none / non-regression
NOT_ESTABLISHED are unchanged.

### Offline handoff after both runs

Use [the file-based assembler](../../scripts/assemble_v26_readout.py) with
the two *raw* directories (`--passage-raw`, `--preservation`), their separately
verified `FINISHED.json` SHA-256 values (`--passage-terminal-sha256`,
`--preservation-terminal-sha256`), and the original input bundles
(`--phase-a-inputs` and `--phase-b-inputs`). These are the hash-bound
Phase A validation bundle and the Phase B bundle's prepared replication panel;
do **not** fetch confirmation-reserve examples. With no arguments the assembler
reports missing inputs and no winner. Use the descriptive passage reader when
only a primary role is complete; do not manufacture a partial G0.

The assembler joins the base sentinel + two passage roles to six native
preservation roles, checks the primary-terminal identity in the secondary
chain, replays the paired base/arm scores and P-bank flag inputs, and verifies
that final D-dev diagnostics belong to the original same checkpoint. Only
then does it supply both arms to the [unchanged decision function](../../src/latent_workspace/depth_decision.py).
