# Binding departs at depth 19; the spelling shift waits for the last block

All **28/28** frozen first-step forwards (7 name pairs × permit/current pass ×
inline/Workspace) ran once on the original Mistral-7B-Instruct-v0.3 body. Each
was read through the host's own final RMSNorm and unembedding at depths 0–32.
Every forward reproduced its recorded first decision exactly, and the depth-32
lens matched the native logits byte for byte.

Under the predeclared onset convention, the **Workspace − inline binding margin
D_B has an onset on 14/14 IDs**: median depth **19**, with 12/14 at depths
18–20. The two names move in opposite directions: *permit* toward the gold
color and *current pass* toward the same-card neighbor. The **spelling margin
D_S has no onset on any ID**. Its median stays within about ±1 logit through
depth 31, then jumps in the final block to a median of **+3.75** (permit) and
**+4.50** (current pass) at depth 32. Per-ID tally: `binding_only` **14**,
`binding_first` / `spelling_first` / `same` / `spelling_only` / `neither` **0**.

[Frozen plan](PLAN.md) · [Replayed report](REPORT.json) · [Raw traces](furnace/TRACES.jsonl)
· [Terminal](furnace/FINISHED.json) · [Dispatch command](preflight/DISPATCH_01.sh)
· [The 256-case panel these pairs come from](../v27_card_name_content_workspace01_20261204/README.md).

## Definitions (from the frozen plan)

For gold color g and same-card neighbor n, read at the last question token:

- **B** = logit(lower g) − logit(lower n)
- **S** = logit(Capital g) − logit(lower g)
- **D** = Workspace − inline, for the same ID and depth

Depth d is the residual after d decoder blocks; depth 0 is the embedding.
Workspace blocks 0–3 cannot read memory, so the first packed reader output is
depth 5.

The **onset** is the earliest of three consecutive depths at least 1.0 logit
toward the final direction. It counts only if the final D is at least 1.0 in
magnitude; otherwise it is null, never 32. It is a reading convention, not a
causal switch.

## Per ID (threshold 1.0)

| Pair | Owner | Gold / neighbor | D_B onset, permit / current pass | D_B at 32, permit / current pass | D_S at 32, permit / current pass |
| ---: | --- | --- | ---: | ---: | ---: |
| 1 | Kelvar | blue / green | 20 / 19 | +17.12 / −4.38 | +4.88 / +4.88 |
| 2 | Nerith | green / black | 18 / 19 | +16.22 / −6.69 | +2.44 / +4.75 |
| 3 | Darsen | green / red | 25 / 19 | +7.44 / −8.25 | +2.56 / +1.69 |
| 4 | Nerith | green / red | 26 / 19 | +8.62 / −15.88 | +3.75 / +4.50 |
| 5 | Kelvar | blue / black | 20 / 19 | +9.50 / −5.12 | +3.56 / +4.25 |
| 6 | Darsen | red / blue | 19 / 19 | +7.38 / −11.94 | +4.25 / +4.56 |
| 7 | Selven | black / blue | 20 / 19 | +8.00 / −15.31 | +3.88 / +3.94 |

- Every current-pass onset is at depth 19. The permit onsets are 18, 19, 20,
  20, 20, 25 and 26.
- D_S is positive at depth 32 on 14/14 IDs, from +1.69 to +4.88.
- At depth 31 its largest value is +1.56. On two IDs D_S stays at or beyond
  1.0 for three consecutive depths, but in the opposite direction (depths 21
  and 25), so neither counts as an onset.

## Median curves, Workspace − inline

| Depth | 18 | 19 | 20 | 22 | 24 | 26 | 28 | 30 | 31 | 32 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D_B, permit | 0.18 | 0.75 | 2.41 | 2.94 | 2.66 | 3.19 | 5.28 | 7.03 | 5.97 | 8.62 |
| D_B, current pass | −0.38 | −1.95 | −5.31 | −5.91 | −7.88 | −4.69 | −6.69 | −6.88 | −5.12 | −8.25 |
| D_S, permit | −0.50 | −0.62 | −0.30 | −1.01 | −0.84 | −0.59 | 0.09 | 0.16 | 0.50 | 3.75 |
| D_S, current pass | −0.20 | 0.00 | 0.26 | −0.09 | −0.56 | −0.19 | −0.44 | −0.03 | 1.06 | 4.50 |
| Name interaction, (D_B permit − D_B current pass) / 2 | 0.19 | 1.36 | 3.89 | 4.75 | 5.53 | 5.84 | 6.16 | 7.94 | 6.78 | 10.75 |
| Shared surface, (D_S permit + D_S current pass) / 2 | −0.36 | −0.20 | 0.03 | −0.52 | −0.90 | −0.19 | −0.12 | 0.01 | 0.84 | 3.91 |

The last two rows are medians over the seven pairs, as the plan specifies. All
four per-card medians stay within ±0.75 logit from depth 0 through depth 18.

At the pair level, the interaction curve has an onset on **7/7** pairs (median
depth 19) and the shared-surface curve on none. The balanced contrasts B_bal
and S_bal give the same per-ID tallies at all three thresholds. Threshold
sensitivity for D:

| Threshold | binding_only | binding_first | neither | Median D_B onset |
| ---: | ---: | ---: | ---: | ---: |
| 0.5 | 13 | 1 | 0 | 19 |
| 1.0 | 14 | 0 | 0 | 19 |
| 2.0 | 13 | 0 | 1 | 20 |

At 0.5, one ID also has a D_S onset (depth 20, one depth after its D_B onset).

In this outcome-selected set, the change in which card's slot wins starts
around depth 19, and the change toward the capitalized form is made by the
final block. This places the two effects at different depths of one forward.
It does not show that either one causes the other, and it does not localize a
mechanism.

## Dispatch after a hold and a reboot

- **2026-12-04.** The source was frozen at `0220a5f3`. The pre-import check,
  the GPU-hidden CPU tests (44 passed) and the tokenizer-only check (28 routes)
  passed. Three physical windows then failed on headroom: one with a foreign GPU
  client, two on free disk alone. Two hold records exist:
  - [HOLD_01](preflight/HOLD_01.json): `NOT_DISPATCHED_PHYSICAL_HEADROOM`,
    0 forwards, thresholds unchanged.
  - A note outside this bundle,
    `~/rw_artifact_backup/ltws-v27-crossover-retirement01-20261204/HOLD.json`
    on Furnace: `HELD_NOT_DISPATCHED_DISK_ONLY`, tied to window 03 by hash.

  No output directory was created.
- **2026-12-08, 06:06–06:23 UTC.** A storage cleanup and a reboot, not part of
  this role, restored disk and host-memory headroom. The cleanup also removed the
  default Hugging Face hub cache.
- **Why a first dispatch was not a retry.** In the code the only attempt marker
  is the output directory (`OUT.mkdir(exist_ok=False)`), and it did not exist.
  The plan excludes retries, not a first dispatch after a pre-launch hold. This
  is the same reading as the "pre-launch resource hold" in
  [binding calibration](../v27_binding_calibration01_20261204/README.md).
- **Model route.** The dispatch set `HF_HUB_CACHE` to
  `worktrees/latent-workspace-ft-v12-calibrated-route/runs/v12/calibrated_route/model_cache`.
  That alias's snapshot `c170c708…` links to
  `SpiralReality/models/mistralai/Mistral-7B-Instruct-v0.3`.
  - Before dispatch, read-only checks found the shards and small files
    hash-identical to the pinned revision.
  - A tokenizer-only rehearsal on this route
    ([log](preflight/TOKENIZER_ONLY_02.log)) is byte-identical to the 12-04 log
    (`9ba84d7a…`). It took no lease and wrote nothing to the cache.
  - The run itself re-derived body digest
    `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189` before
    and after, along with the historical graph contract.
  - Interpreter, checkout and thresholds were unchanged.
- **Additional checks, outside the sealed procedure.**
  - A post-reboot CUDA smoke test ran one 1024×1024 BF16 matmul
    ([log](preflight/POSTBOOT_CUDA_SMOKE_01.log)). Afterwards the GPU was back to
    32110 MiB free with no clients.
  - CPU tests were not repeated after the reboot.
- **The single acquisition.**
  - Window: 60.17 s with five passing samples (127.49 GiB free disk, 32110 MiB
    free GPU, at least 119.68 GiB host available, zero disk spread). Admit
    followed 0.08 s later.
  - Run: 34.5 s from the lease to the last guard, 143 guard samples.
  - Minimum sampled free disk / GPU / available host: 127.49 / 17.04 / 117.81 GiB.
  - The only GPU client was the run itself.
- **Terminal.** [FINISHED.json](furnace/FINISHED.json) SHA-256 is
  `100635bed466f9f430c0cb88929d070dc8e2b7f832d15ff76dd44fbb82567ae0`
  (status `V27_CROSSOVER_LAYERS_28_FIRST_FORWARDS_COMPLETE`, 28 forwards,
  924 observations, 0 updates, 0 continuations). The raw files and the operator
  receipts were verified against [RAW_SHA256SUMS](preflight/RAW_SHA256SUMS) and
  [OPERATOR_SHA256SUMS](preflight/OPERATOR_SHA256SUMS) after transfer.
- **Off-host replay.** The replay ran on a second Mac: Apple M4, CPython 3.12.6
  with `-I -S -B`. Its clone was GitHub `main` (`8c158867`) plus a bundle of
  `refs/ltws/source/v27-card-crossover-layers01-20261204`.
  - `read_v27_crossover_layers.py --write` passed every audit and wrote
    [REPORT.json](REPORT.json).
  - A second replay without `--write` reproduced it byte for byte.
  - Off-host CPU tests were not run.

## Limits

- These are the seven name pairs that crossed in actual replies, chosen by
  outcome on **four owner templates**; they are not an independent sample.
- The comparison includes record placement and the native encoding path.
- No intervention, training, retry or substitute case was used.
- Nothing here establishes a causal mechanism, circuit localization or
  generalization.

Historical gate: **FAIL**; **winner: none**; **non_regression:
NOT_ESTABLISHED**. A causal follow-up would need its own frozen plan, for
example patching between routes at depths 18–20 versus the last block on these
pairs. No such intervention was run.
