# X2-FT01 · one inline check update, no saved body

**INCOMPLETE_NO_RETRY** · 26 December 2026 JST · engineering evidence only.
[Scientific decision](../../../docs/v27/X2_FT_01.md) · [Qualification](QUALIFICATION.md)
· [Physical audit](STOP_FURNACE.json) · [Verified facts](STOP_VERIFICATION.json)
· [Closed metadata](STOP_RECEIPTS.json.gz) · [Negative replay](stopped.py)

The independent snapshot **host** reserve check rejected the first
engineering save. No checkpoint write started. This is not a GPU
out-of-memory result, a failed restore or a comparison of teaching
routes. Preserve the terminal native update count as **null**:
one step is separately observable from the completed update receipt.
No retrial or continuation belongs to this output directory.

| Stage | Observed |
|---|---|
| CPU and CUDA qualification | 1,392/1,392 each; separate successful receipt |
| Teacher | P: 89 rows, 18,727 targets; D: 1,796 rows, 6,769 targets; all 1,885 context sentinels bitwise, both archive identities matched |
| Inline engineering | First of two windows completed. 69 rows (61 shared, 8 X), C=661 incl. P=602, D=184, X=16. 291 parameter tensors; 123,585,035 native elements changed. |
| Saved checkpoints / restores | 0 / 0. No inline window two, no Workspace engineering, no file replays. |
| Scientific I / W | 0/32 and 0/32. No bodies, no terminal scores, no timing gate. |

The [applicable recipe](../../../configs/v22/FULL_FT_RECOVERY_01.json)
reserves an extra 32 GiB above 24 GiB for a snapshot. The last
recorded host guards show **41.692 GiB before** the update and
**40.719 GiB after**, with **129.310 GiB free disk** after. The
[separate read](../../../scripts/native_snapshot_admission.py) then
failed `forecast independent snapshot host envelope` before its own
write guard. It did not log the exact later value. The gap from the
last guard to 56 GiB was 15.281 GiB. The 104.899 s timing for the
update includes its state checks and excludes row accumulation. No
warm second window exists to use in the frozen forecast.

### Why a guard minimum is not a continuous minimum

The following are **operator observations** transcribed from independent
read-only Furnace status calls; they are not runner receipts. Each uses
the host's epoch seconds and `MemAvailable` from `/proc/meminfo`, rounded
to GiB. All were within the same live PID 2259126, after the guard
`step1:before_update` and before `step1:complete`.

| Epoch (s) | GiB |
|---:|---:|
| 1798231500.086 | 14.570 |
| 1798231503.174 | 14.318 |
| 1798231522.460 | 14.433 |
| 1798231536.025 | 40.387 |
| 1798231555.307 | 40.665 |

The update therefore also went below 24 GiB **between** the recorded
guard boundaries. No continuous safety pass can be claimed. No lower
floor was substituted. [The window](../../../src/latent_workspace/offload.py)
reported 14,496,047,104 bytes each of BF16 CPU staging and accumulated
gradients at handoff (27.001 GiB together). Clearing tensor references
does not measure allocator release. The [owner](../../../src/latent_workspace/native_owner.py)
materializes FP32 master gradients as it consumes those buffers. Pinned
pool retention is a testable explanation, not an observed causal effect:
this attempt recorded no allocator-level live-vs-reserved counters.
See [the recovery calculation and proposed controls](HOST_RECOVERY.md);
the values there are scenarios, not an admission or rerun.

### What is recoverable?

On Furnace the unchanged trial is `latent-v27-x2-ft01-20261226`.
No temporary body was created or removed. The [older three bodies](../../inventory/v27_x2_prior_weights_20261226/README.md)
were separately retired before this attempt; their ledgers, not weights,
survive. The Mac received closed metadata, not model tensors. The
portable archive holds 171 UTF-8 records. The private copy also includes
operator and role logs and the distillation registry. The two teacher
tensor files stayed on Furnace; full raw manifests were physically checked
before recovery. The exact source was `d097fdbb2c50f273e7af6078f3fb6d899b86937f`
(1,056 entries). Reproduce the negative finding without a model or SSH:

```sh
python -I -B provenance/engineering/v27_x2_ft01_20261226/stopped.py
```

This verifies an incomplete receipt only. The positive gate still rejects
it. Old FAIL · winner: none · non_regression: NOT_ESTABLISHED.
