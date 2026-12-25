# Binding departs at a median depth of 19; in the lens readout, spelling shifts mostly in the last block

All **28/28** frozen first-step forwards (7 name pairs × permit/current pass ×
inline/Workspace) ran once on the original Mistral-7B-Instruct-v0.3 body. Each
was read through the host's own final RMSNorm and unembedding at depths 0–32.
Every forward reproduced its recorded first decision exactly, and the depth-32
lens matched the native logits byte for byte.

Under the predeclared onset convention, the **Workspace − inline binding margin
D_B has an onset on 14/14 IDs**: median depth **19**, with 12/14 at depths
18–20. The two names move in opposite directions: *permit* toward the gold
color and *current pass* toward the same-card neighbor. The **spelling margin
D_S has no onset on any ID**. Its per-card median stays within about ±1 logit
through depth 31, then jumps in the final block to a median of **+3.75**
(permit) and **+4.50** (current pass) at depth 32. Per-ID tally: `binding_only`
**14**, `binding_first` / `spelling_first` / `same` / `spelling_only` /
`neither` **0**.

The individual D_S curves are not flat before the last block: 11/14 IDs reach
|D_S| ≥ 1.0 at some depth before 32 (down to −2.125 on pair 7, permit), and
4/7 current-pass IDs are already +1.06 to +1.56 at depth 31. The last block is
still every ID's largest step. All depth readings here are final-norm lens
readings, and the lens is less faithful just before the end: at depth 31 its
argmax equals the native first token in 18/28 forwards (see Limits).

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
causal switch. Because it needs three consecutive depths, no onset can start
after depth 30: a change that begins at depth 31 or 32 has no onset by
construction. "No D_S onset" means only that no three-depth run meets
the declared threshold toward the final direction. It does not bound
when the spelling shift starts. For example, `nc4.x1y1.n1b1l0s1` has
D_S of +1.5390625, +1.0625 and +0.5 at depths 20–22: the third reading
breaks the run. The `binding_only` tally partly follows from this rule.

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

In this outcome-selected set, and as read through the final-norm lens, the
change in which card's slot wins starts around depth 19, and most of the
change toward the capitalized form comes in the final block. This places the two effects at different depths of one forward.
It does not show that either one causes the other, and it does not localize a
mechanism.

## Dispatch after a hold and a reboot

- **2026-12-04.** The source was frozen at `0220a5f3`. The pre-import check,
  the GPU-hidden CPU tests (44 passed; the receipt records the count, not the
  test selection) and the tokenizer-only check (28 routes) passed. Alongside
  and after these checks (by preserved file times, window 01 overlapped them),
  three physical windows failed on headroom. All three had free disk below the
  52 GiB floor (44.50–50.05 GiB); window 01 also had a foreign GPU client.
  Host memory stayed above its 100 GiB floor in every sample (at least
  115 GiB). Hold records:
  - [HOLD_01](preflight/HOLD_01.json): `NOT_DISPATCHED_PHYSICAL_HEADROOM`,
    0 forwards, thresholds unchanged.
  - A note outside this bundle,
    `~/rw_artifact_backup/ltws-v27-crossover-retirement01-20261204/HOLD.json`
    on Furnace: `HELD_NOT_DISPATCHED_DISK_ONLY`, tied to window 03 by hash.
    Its own hash is not recorded in this repository.
  - Window 02 has no hold record.

  The evidence that no output directory was created on 12-04 is these holds
  and the success of the 12-08 `mkdir(exist_ok=False)`. The latter rules out
  an earlier attempt only if the 12-08 cleanup left the output folder alone;
  that cleanup has no inventory record.
- **2026-12-08, 06:06–06:23 UTC.** A storage cleanup and a reboot, not part of
  this role, restored disk headroom (127.49 GiB free at dispatch). Host memory
  had not been short. The cleanup also removed the default Hugging Face hub
  cache, including snapshot `c170c708…`, which the v16 retirement plans had
  marked `protected_base_snapshot`. **This deletion has no custody or
  inventory record**; only this README and `DISPATCH_01.sh` mention it. One
  consequence: `v27_binding_calibration01`'s `token_inputs.py` reads the
  default cache and can no longer run on Furnace as written.
- **Why a first dispatch was not a retry.** In the code the only attempt marker
  is the output directory (`OUT.mkdir(exist_ok=False)`), and it did not exist.
  The plan excludes retries, not a first dispatch after a pre-launch hold. This
  is the same reading as the "pre-launch resource hold" in
  [binding calibration](../v27_binding_calibration01_20261204/README.md).
- **Model route.** The dispatch set `HF_HUB_CACHE` to
  `worktrees/latent-workspace-ft-v12-calibrated-route/runs/v12/calibrated_route/model_cache`.
  That alias's snapshot `c170c708…` links to
  `SpiralReality/models/mistralai/Mistral-7B-Instruct-v0.3`.
  - Weight identity rests on the run itself: it re-derived body digest
    `9db998af86c8105f0a2d774c10f777e190f86e54473b6b756bb51b225064a189` before
    and after, along with the historical graph contract.
  - Before dispatch, the operator checked the shards and small files against
    the pinned revision read-only. No hash listing of that check is committed,
    so it is an operator statement.
  - A tokenizer-only rehearsal on this route
    ([log](preflight/TOKENIZER_ONLY_02.log)) is byte-identical to the 12-04 log
    (`9ba84d7a…`). It shows the tokenizer path still works; any tokenizer-only
    run at `0220a5f3` would give the same log whichever cache served it, so it
    does not prove the model route. In the code a tokenizer-only run creates no
    output directory (the only attempt marker). That it wrote nothing to the
    cache is not recorded.
  - Interpreter, checkout and thresholds were unchanged.
- **Additional checks, outside the sealed procedure.**
  - A post-reboot CUDA smoke test passed
    ([log](preflight/POSTBOOT_CUDA_SMOKE_01.log); the log records the device and
    `ok`/`finite`, not the operation, which was one 1024×1024 BF16 matmul).
    Afterwards the GPU was back to 32110 MiB free with no clients.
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
- Every depth reading is a final-norm lens projection. It matches the native
  logits byte for byte at depth 32, but at depth 31 its argmax equals the
  native first token in only 18/28 forwards, and the median S is
  −0.625 / +0.219 (inline / Workspace) there against −2.125 / +2.0625 at
  depth 32. "Spelling shifts in the last block" is a statement about this
  readout, not a measured property of the forward pass.
- The onset rule cannot register a change that starts at depth 31 or 32 (see
  Definitions).
- The 18 crossover CPU tests do not pin every tracer guarantee: a broken
  identity or parity guard, depth-5 lens, D sign, pair contrast or 0.5/2.0
  threshold would still pass them. Those properties rest on the run's own
  checks, the depth-32 byte match and the replay.
- No intervention, training, retry or substitute case was used.
- Nothing here establishes a causal mechanism, circuit localization or
  generalization.

Historical gate: **FAIL**; **winner: none**; **non_regression:
NOT_ESTABLISHED**. A causal follow-up would need its own frozen plan, for
example patching between routes at depths 18–20 versus the last block on these
pairs. No such intervention was run.
