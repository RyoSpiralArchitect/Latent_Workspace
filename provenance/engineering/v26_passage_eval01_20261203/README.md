# V26 trained passage readout — staged handoff (not a depth verdict)

The primary evaluation is one sealed Furnace dispatch at
`861c8eac2bb78ef25c626c27afbe2006860ee94b`, after independently verifying
both original step-32 bodies and [publishing the training receipts](../v26_phase_b_training_terminal_20261203/README.md)
to the Mac and Furnace Git records. Half-measured routes do not count as a
completed arm. The historical FAIL, winner none, and non-regression
NOT_ESTABLISHED stand. No V27 training, release-reserve evaluation or judge call.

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
