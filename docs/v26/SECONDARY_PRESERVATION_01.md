# V26 secondary preservation stage (prepared, not dispatched)

[Plan](../../configs/v26/PRESERVATION_EVAL_01.json) /
[runner](../../scripts/run_v26_preservation_stage.py) /
[panel adapters](../../scripts/v26_preservation_readout.py) /
[one-shot entry](../../scripts/launch_v26_preservation_stage.sh).
There is **no 7B result** from this stage until its own terminal receipt.

The entry first verifies the canonical, already completed primary passage
readout at exact source `861c8eac2bb78ef25c626c27afbe2006860ee94b`,
its source seal, immutable plan, complete role and file manifests, and
the two original training terminals. An unsuccessful/missing primary is a
stop, not a reason to dispatch it again. Preserved resource floors include
50 GiB free disk, 31 GiB free GPU and 100 GiB available host RAM before
launch. No chosen depth or gain is inferred from KL alone.

| Roles, in fresh processes | Exact coverage per arm | Questions answered |
| --- | --- | --- |
| comparison_A, comparison_B | MMLU-570; 96 world items × latent/inline; 12 free prompts × 2 seeds | Did direct answers, world outputs or free-generation completion change relative to the original model on the same previously exposed items? |
| mmlu_pro_A, mmlu_pro_B | 280 direct scores plus the same 28 capped explanations | Did the direct answer and reasoning response change differently? Truncation and parse failures are retained, not replaced. |
| audit_A, audit_B | Entire 89-row/18,727-position matched P bank; all 35 native groups (32 blocks, embedding, final norm, LM head); exact same-final-weight D-dev record | How far did the ordinary host and native parameters move? The D-dev record is an explicitly attributed copy of the training diagnostic, not fresh independent evidence. |

The six roles each verify their restored step-32 native identity at their own
cut, the original V26 owner and both P/D cursors. No training, new weights,
provider judge or reserve use. Comparison uses the historical V22/V23
generation and scoring body verbatim. MMLU-Pro uses the same selected IDs,
tokenized inputs, direct logits, parser, deterministic decoding and
recovery-02 release of *inactive* CUDA reservations. Model movement compares
BF16 values, using bounded CPU FP64 chunks, not optimizer masters.
There are **488** permitted new sequences in total.

Both historical base terminal hashes and the original base panel manifests
are pinned: the original model is not rerun as a new comparator. The
`preservation` field of a successful secondary terminal records paired
numbers for each arm, including direct gains/losses and free EOS counts.
Read it together with the independently closed primary via
`primary_terminal_sha256`; never impute missing components or award a depth
from this terminal by itself.

Local numerical/contract tests: 14 targeted adapter/guard cases and 328
passing tests in the selected CPU suite (Mac). This does not substitute for
the launcher's **separate** sealed CPU → CUDA qualification on Furnace. The
canonical isolated secondary worktree/output and no-retry contract are
specified in the one-shot entry. Running it is a separate operator action.
