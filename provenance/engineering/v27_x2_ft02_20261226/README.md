# V27 X2-FT02 · stopped at inline host admission

**INCOMPLETE_NO_RETRY** · 26 December 2026 JST · old expression gate FAIL · winner: none · non_regression: NOT_ESTABLISHED.

This is a new attempt, not a continuation of [FT01](../v27_x2_ft01_20261226/README.md).
[Source and qualification](QUALIFICATION.md) · [protocol](../../../docs/v27/X2_FT_02.md) ·
[negative replay](STOP_VERIFICATION.json) · [physical verification](STOP_FURNACE.json) ·
[27 portable records](STOP_RECEIPTS.json.gz).

## Where it stopped

Both tiny suites on Furnace passed all 1,411 cases. The updated CUDA
fixture returned the two idle host banks without changing the tiny update.
The original 7B teacher completed (zero updates). All 89 P rows / 18,727
positions and 1,796 D rows / 6,769 positions passed same-weight bitwise
checks and the archived bank comparison. These are not model scores.

| Sample | FT01 available GiB | FT02 available GiB |
|---|---:|---:|
| Checks launcher | 101.71894 | 101.65698 |
| Teacher admission | 100.75956 | 100.64096 |
| Inline canary admission | 100.16024 | **99.90117** |

Sources: `operator/checks_LEASE.json` and the first `HOST_RESOURCES.jsonl`
row under `raw/{teacher,canary_I}` in the two stop archives
([FT01](../v27_x2_ft01_20261226/STOP_RECEIPTS.json.gz), [FT02](STOP_RECEIPTS.json.gz)).
The launcher lease does not guarantee later role admission.
The sole inline guard observed **107,268,067,328 bytes** against the fixed
107,374,182,400-byte floor (short by 106,115,072 bytes, 101.199 MiB).
GPU free 31.357 GiB, no GPU clients; SSD free 126.057 GiB before a
69 GiB forecast, above the 50 GiB residual floor. This was not an OOM.

The [legacy guard](../../../scripts/run_v15_native_learner.py) rejected
admission during [prepare](../../../scripts/run_v26_phase_b.py) before
loading the learner. The terminal update field remains `null`.
No learner update is observed, no 7B return callback, save, replay, W run,
scientific update, deletion, generation or judge. The *56 GiB* save check
that stopped FT01 was **not reached**. Neither 7B numerical equivalence
nor net RAM savings is established. The raw teacher tensors remain on
Furnace; logs and registry stay outside the portable archive.

## Diagnostic lead, not a retry

A separate [masked import-only probe](profile_parent.py) of the validated
entry on Furnace measured [295,880 KiB anonymous PSS](PARENT_BASELINE.json).
The first torch import came via `latent_workspace.composition` on package
initialization. This is a fresh process, **not** attribution of the
machine-wide shortfall. File-backed PSS is not counted as reclaimable
headroom. No job, model or CUDA initialization in the probe.

Offline checks from a matching tree:

```sh
CUDA_VISIBLE_DEVICES="" python -I -B provenance/engineering/v27_x2_ft02_20261226/verify_local.py qualify
CUDA_VISIBLE_DEVICES="" python -I -B provenance/engineering/v27_x2_ft02_20261226/stopped.py
```

The positive checks verifier cannot accept the incomplete run. Do not
reissue the dispatch. A future attempt needs separate authorization, a
new seal and directories, fresh admission, both exact recoveries and the
same original numerical, time, disk and memory conditions.
