# V27 binding pilot: which route should receive identical supervision?

**Engineering addendum, 2026-12-18:** [Word choice, ordinal controls and the
two X candidates](FT_BRIDGE_01.md) records the subsequent data and owner
work. The original proposal below is historical; no production run follows.

**Draft, not a training manifest.** No cut winner, new authorization, checkpoint
or result follows. This is the binding branch of the [V27 decision note](SHARED_QUERY_AND_FIRST_LEARNER.md).
Choose it only if the closed diagnostics show a reproducible identity-selection
failure through Workspace while the same problem is solvable inline. If inline
also fails, fix the assay first. If only abstention or spelling fails, this is
not the first treatment. Do not start or repeat a run from this document.
The [reviewed calibration and post-FT decision plan](BINDING_CALIBRATION_DECISION.md)
supersedes the old bank-only branching advice below: the 1,536-response panel
still measures exact answers, but its shortcuts make it insufficient as a
binding endpoint. The separate controls and fresh D panel are proposals only.

## Why not train the question encoder alone?

The historical V23 experiment used inference-time state substitutions in the
original and V22 step-32 models at cut 4, **not** independently trainable W/Q/R
modules. W writes memory; Q encodes the question **and fixed answer prefix**;
R is the upper stack, final norm and full-vocabulary head. Token positions below
are zero-based. Margins compare the gold token with its strongest rival.

| Exposed case / identical gold prefix | Starting at all V22 | One component reverted to original |
| --- | --- | --- |
| 0058, changed owner, side 1: position 5, target `ff` | `k`, −1.625 | W: `ff`, +1.125, all 8 gold positions agree. Q: still `k`, −1.0. R: `ff`, +1.0, but EOS now beats the period at position 6. |
| 0023, unchanged owner, side 1: position 1 after `N`, target `er` | `k`, −0.25 | Q: `er`, +1.25, all 8 gold positions agree. W: still `k`, −0.5. R: `er`, +0.5 **if given** `N`, but predicts `Not` instead of `N` at position 0. |
| 0058, unchanged owner, both sides | Returns the other owner's locations | None of the 8 corners fixes the first mismatch on either side. The correct token is second at both first forks in every corner. |

For 0023's *changed*-owner question on the **same side-1 record**, reverting
Q retains the correct `k` after `N` (+5.75 → +6.0). The 0023 repair is not
blanket suppression of `k`. For 0058 the [earlier generation intervention](../../provenance/pilots/v22_memory_causality01_20261021/README.md)
actually emitted the correctly spelled name with the original writer and V22
reader. The [V23 complete factorial](../../provenance/pilots/v23_state_factorial01_20261021/FACTORIAL_PANEL.md)
is a **fixed-prefix** assay: its other hybrid paths are not new free responses.
R's conditional repair at one token can move the first error earlier or later.
Do not turn these two reused items into training targets or loss masks.

## Proposed comparison (one difference)

Hold cut 4 provisionally as a diagnostic reference, not a selected optimum.
Both arms independently start from pinned original Mistral-7B-Instruct-v0.3.
Use V26's seed 47, 32 optimizer steps, BF16 eager native path, CPU FP32-master
Adafactor, learning rate 2e-7, global clip 1.0. Keep every existing C/P/D bank,
row order, coefficient and denominator. **Only the route of the extra gold CE
changes:** inline in control I, separate memory + query through Workspace in
treatment W. Prepare both literal views; backpropagate only the assigned view.
No extra decoding step, teacher, Q-only updates, adapter, auxiliary margin
loss, layer sweep or change to the sampler. Different compute/gradients between
the routes are expected. This contrast does not measure the benefit of adding
examples vs adding none; the archived V26 body is contextual, not a third arm.

**One proposed unit per window.** Two records differ only in one object's
code, two equally structured two-hop queries ask for either object's code,
and two layouts counterbalance the presentation. The edited query's answers
are a→b; the other query's are c→c, with a,b,c distinct. The latter is a
*known* answer, not an abstention. Give only the code, without punctuation;
supervise one complete label token plus EOS. Use the *same* target IDs/mask
for both routes at the actual chat boundary; no padding/truncation as a fix.
The [exposed worked unit](../../provenance/engineering/v27_binding_training_draft_20261204/EXAMPLE.json)
is for testing only, never part of training or prospective evaluation. There
P's code changes red→blue while Q's code stays green; the two layouts reverse
both statement orders together. They demonstrate token parity, not independent
identification of order effects. In the proposed training bank use the two
diagonal layouts for half the groups and the two off-diagonal layouts for the
other half, fixed in advance and balanced across roles. The independent
development panel crosses *all four* layouts **within** each group.
Single-token labels intentionally prevent a suffix-copy repair from masquerading
as selecting the correct object in this training unit. They do not directly
train long-name spelling. Keep that as a separate transfer endpoint.

| Per arm | Legacy V26 | Extra binding group X (proposed) |
| --- | ---: | ---: |
| Updates | 32 | 0 additional; same optimizer step per window |
| Backward rows | 2,259 | 32 groups × 8 = 256 (2,515 combined) |
| Supervised positions | CE 20,860; P-KL 16,763; D-KL 5,755 | 512 = 256 code tokens + 256 EOS, **if every group passes token preflight** |

Append the group's eight rows in the same precommitted order after that
window's legacy rows. For old CE denominator N_C,w, use
`J_new,w = J_V26,w + sum_X(gold token NLL) / N_C,w`.
An X token has the same nominal coefficient as a C token. X is a distinct
role: do **not** add X to N_C,w, do not give it P/D KL, and never backpropagate
D-row gold NLL. For the 32 old windows N_C,w ranges 513–1,003; 16 new positions
correspond to 1.60–3.12% of the old token count per window (2.45% overall),
not a gradient budget. Clip once after all rows; record native per-role gradient
norms and preclip norm/clip coefficient. Do not tune the dose after seeing outputs.

## Data, endpoints and decisions before compute

- **Data custody.** Author 32 new train groups separately from the worked
  example, 0058/0023 and the exposed beacon/gate fixtures. Split by generator
  and group **before** assigning names, siblings or wordings. Within each
  four-group block rotate the before/after/stable/unused code roles; avoid a
  privileged stable label, first-mentioned object or last fact. Record joint
  counts for edit role × layout × question wording × label; marginal balance
  does not show that the intended intersections exist. Mark a renaming of
  an old schema as such, not an unseen reasoning mechanism.
- **Independent development.** The [frozen input bank and scorer](../../provenance/engineering/v27_binding_dev_bank_20261204/README.md)
  implement two separately authored predicates (numbered revisions and permit/pass
  intersections) × eight primary source groups each. Per group cross two
  record sides, both questions, two orders of the source statements
  and independently two orders of the evidence statements (16 cells).
  This tests source-order and value-order shortcuts without changing the
  underlying facts; the precise order interventions differ by family.
  Keep the two families visible, not 256
  independent questions. Preflight inline solvability on a separate
  calibration set (64 cells; distinct identities); retain all frozen development rows even if hard.
  Use the same body at both read routes, and original at both. With one
  deterministic greedy decode (no sampling, EOS or 24 generated tokens),
  this proposed primary panel would cost 256 replies per body/route,
  **1,536 total** for original/I/W × inline/Workspace; extra missing-evidence, long-name or ordinary
  panels require their own frozen budgets. Do not consume the release reserve.
- **Read the whole answer.** Separately count groups where both edited answers
  are correct, both bystander answers remain correct, and **both** hold.
  Show each layout before the stricter all-four-layout joint count. Tabulate paired gains/losses and wrong-bystander answers that
  exactly name the changed object's value. Retain all strings, cap/EOS and
  unparsed cases. Evaluate missing evidence, long-name identity vs suffix vs
  stopping, ordinary MMLU and same-seed writing/reasoning separately.
  Fixed-prefix token margins explain forks but cannot replace generated answers.
- **Decision.** A replicated native joint gain without new bystander capture
  makes this route worth iterating; a rise confined to the edited query does
  not. Gains on both routes may be general task learning. Compare the two
  train-route differences on each *common* evaluation route, not only the two
  native diagonals. If estimates or ordinary behavior conflict, keep that
  uncertainty and pick a smaller diagnostic. No development count certifies
  general non-regression or release.
- **Not yet implemented/admitted.** The development inputs, token checks and
  offline scoring controls now replay; base and FT have not answered them.
  The real 32-group training bank and exact full training token ledger are not sealed. The
  [old scheduler](../../src/latent_workspace/phase_b_schedule.py) treats non-D
  rows as CE; a separate X role/schema, exact masks, old-denominator parity,
  inactive-route gradient checks, reference gradient/restart tests on CPU/CUDA,
  and fresh time/VRAM/host/disk admission for 2,515 rows are prerequisites
  to a later launch. Do not use the old runner or assume storage is available.
